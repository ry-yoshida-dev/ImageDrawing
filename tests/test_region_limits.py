from collections.abc import Callable

import numpy as np
import pytest
from array_type import BoolArray, Int64Array, UInt8Array
from color.container import Hex

from image_drawing import (
    BoxStyle,
    Canvas,
    ChannelOrder,
    Drawer,
    LabelPlateStyle,
    LabelStyle,
    LabelTextStyle,
    LineStyle,
    MaskStyle,
    OpenCVDrawer,
    PillowDrawer,
    PointStyle,
    PolygonStyle,
)
from image_drawing.primitives import (
    DiscPrimitive,
    PolygonPrimitive,
    PolylinePrimitive,
    Primitive,
    RectanglePrimitive,
    RingPrimitive,
    SegmentPrimitive,
)
from image_drawing.raster import AlphaCompositor, LayerBuffer, TileGrid

type Scene = Callable[[Canvas[UInt8Array]], None]


def _scene(seed: int, height: int, width: int) -> Scene:
    """Return a random mix of every kind of drawing, sparse and partly outside the image."""
    rng = np.random.default_rng(seed)
    points = rng.uniform(-15, [width + 15, height + 15], (12, 2))
    points[rng.random(12) < 0.15] = np.nan
    ends = rng.uniform(-15, [width + 15, height + 15], (12, 2))
    corners = np.sort(rng.uniform(-10, [width + 10, height + 10], (4, 2, 2)), axis=1)
    boxes = corners.transpose(0, 2, 1).reshape(4, 4)[:, [0, 2, 1, 3]]
    masks: BoolArray = np.zeros((2, height, width), dtype=np.bool_)
    masks[0, : height // 3, : width // 4] = True
    masks[1, height // 2 :, width // 2 : width // 2 + 5] = True
    overlay: UInt8Array = rng.integers(0, 256, (height, width, 3), dtype=np.uint8)
    white = Hex(value="#ffffff")
    thicknesses: Int64Array = rng.integers(1, 9, 12)
    radii = rng.uniform(0, 9, 12)

    def draw(canvas: Canvas[UInt8Array]) -> None:
        canvas.draw_segments(points, ends, LineStyle(thickness=4, opacity=0.6), thicknesses=thicknesses)
        canvas.draw_points(points, PointStyle(radius=6, border_color=white, border_thickness=1), radii=radii)
        canvas.draw_points(points[:4], PointStyle(radius=3, is_filled=False, thickness=2, opacity=0.5))
        canvas.draw_polylines([points[:5], ends[:3]], LineStyle(thickness=3), is_closed=True)
        canvas.draw_polygons([points[5:9]], PolygonStyle(fill_opacity=0.4))
        canvas.draw_boxes(boxes, BoxStyle(thickness=3, fill_opacity=0.2))
        canvas.draw_masks(masks, MaskStyle(opacity=0.5, outline_thickness=1))
        canvas.draw_labels(
            ["a 0.9", "label", ""],
            points[:3],
            LabelStyle(plate=LabelPlateStyle(opacity=0.7), text=LabelTextStyle(outline_width=1)),
        )
        canvas.draw_box_labels(["box", "other"], boxes[:2], LabelStyle())
        canvas.blend_image(overlay, channel_order=ChannelOrder.RGB, opacity=0.3, mask=masks[1])

    return draw


def _full_copy_layer(target: UInt8Array, drawer: Drawer, scene: Scene, opacity: float) -> None:
    """Mix a layer the way a whole-image copy does: draw on a full copy, then blend every pixel."""
    copy: UInt8Array = target.copy()
    scene(Canvas.open(copy, channel_order=ChannelOrder.RGB, drawer=drawer, is_in_place=True))
    AlphaCompositor.blend(target, copy, opacity)


@pytest.mark.parametrize("seed", range(6))
@pytest.mark.parametrize("tile_size", [1, 7, 64, 4096])
def test_layer_matches_a_whole_image_copy(drawer: Drawer, seed: int, tile_size: int) -> None:
    image: UInt8Array = np.random.default_rng(seed).integers(0, 256, (61, 83, 3), dtype=np.uint8)
    scene: Scene = _scene(seed, 61, 83)
    canvas = Canvas.open(image, channel_order=ChannelOrder.RGB, drawer=drawer)
    with canvas.layer(0.55, tile_size=tile_size) as layer:
        scene(layer)
    reference: UInt8Array = image.copy()
    _full_copy_layer(reference, drawer, scene, 0.55)
    np.testing.assert_array_equal(canvas.render(), reference)


def test_nested_layers_and_layer_render_match_whole_image_copies(drawer: Drawer) -> None:
    image: UInt8Array = np.random.default_rng(9).integers(0, 256, (50, 70, 3), dtype=np.uint8)
    inner: Scene = _scene(1, 50, 70)

    def outer(canvas: Canvas[UInt8Array]) -> None:
        canvas.draw_segments([[3, 4]], [[40, 30]], LineStyle(thickness=5))

    canvas = Canvas.open(image, channel_order=ChannelOrder.RGB, drawer=drawer)
    with canvas.layer(0.7, tile_size=8) as layer:
        outer(layer)
        with layer.layer(0.4, tile_size=8) as nested:
            inner(nested)
        whole: UInt8Array = layer.render()

    def outer_reference(layer_canvas: Canvas[UInt8Array]) -> None:
        outer(layer_canvas)
        nested_target: UInt8Array = layer_canvas.render()
        _full_copy_layer(nested_target, drawer, inner, 0.4)
        layer_canvas.blend_image(nested_target, channel_order=ChannelOrder.RGB, opacity=1.0)
        np.testing.assert_array_equal(whole, nested_target)

    reference: UInt8Array = image.copy()
    _full_copy_layer(reference, drawer, outer_reference, 0.7)
    np.testing.assert_array_equal(canvas.render(), reference)


def test_layer_leaves_untouched_tiles_alone(drawer: Drawer) -> None:
    image: UInt8Array = np.full((300, 300, 3), 90, dtype=np.uint8)
    canvas = Canvas.open(image, channel_order=ChannelOrder.RGB, drawer=drawer, is_in_place=True)
    with canvas.layer(0.5, tile_size=32) as layer:
        layer.draw_points([[10, 10]], PointStyle(radius=3))
        image[200:, 200:] = 0  # tiles the layer does not touch are neither copied nor mixed back
    assert int(image[200:, 200:].sum()) == 0
    np.testing.assert_array_equal(image[100:200, 100:200], np.full((100, 100, 3), 90))
    assert int(image[10, 10, 0]) != 90


@pytest.mark.parametrize("block_size", [1, 5, 64, 100000])
def test_block_size_never_changes_the_result(block_size: int) -> None:
    scene: Scene = _scene(3, 90, 140)
    image: UInt8Array = np.random.default_rng(3).integers(0, 256, (90, 140, 3), dtype=np.uint8)
    for default, configured in (
        (PillowDrawer(), PillowDrawer(block_size=block_size)),
        (PillowDrawer(tile_size=16), PillowDrawer(tile_size=16, block_size=block_size)),
        (OpenCVDrawer(), OpenCVDrawer(block_size=block_size)),
    ):
        expected = Canvas.open(image, channel_order=ChannelOrder.RGB, drawer=default)
        actual = Canvas.open(image, channel_order=ChannelOrder.RGB, drawer=configured)
        scene(expected)
        scene(actual)
        np.testing.assert_array_equal(actual.render(), expected.render())


def _primitives(rng: np.random.Generator) -> list[Primitive]:
    starts = rng.uniform(-20, 120, (6, 2))
    ends = rng.uniform(-20, 120, (6, 2))
    thicknesses: Int64Array = rng.integers(1, 10, 6)
    radii = rng.uniform(0, 12, 6)
    colors: UInt8Array = np.full((6, 3), 255, dtype=np.uint8)
    corners: Int64Array = np.sort(rng.integers(-20, 120, (3, 2, 2)), axis=1).transpose(0, 2, 1).reshape(3, 4)
    return [
        SegmentPrimitive(starts=starts, ends=ends, thicknesses=thicknesses, colors=colors),
        DiscPrimitive(centers=starts, radii=radii, colors=colors),
        RingPrimitive(centers=ends, radii=radii, thicknesses=thicknesses, colors=colors),
        PolylinePrimitive(vertices=(starts, ends[:1]), thicknesses=thicknesses[:2], colors=colors[:2], is_closed=True),
        PolygonPrimitive(vertices=(starts[:4],), colors=colors[:1]),
        RectanglePrimitive(rectangles=corners[:, [0, 2, 1, 3]], colors=colors[:3]),
    ]


@pytest.mark.parametrize("seed", range(20))
def test_shapes_stay_inside_their_item_regions(drawer: Drawer, seed: int) -> None:
    # Layers and translucent calls only copy and mix the blocks these regions reach, so this is what keeps them exact.
    for primitive in _primitives(np.random.default_rng(seed)):
        target: UInt8Array = np.zeros((100, 100, 3), dtype=np.uint8)
        drawer.draw(target, [primitive], 1.0)
        is_allowed: BoolArray = np.zeros((100, 100), dtype=np.bool_)
        for x_start, y_start, x_stop, y_stop in np.clip(primitive.item_regions(), 0, 100).tolist():
            is_allowed[y_start:y_stop, x_start:x_stop] = True
        assert not bool((target.any(axis=2) & ~is_allowed).any()), type(primitive).__name__


def test_translucent_call_across_the_full_width_stays_translucent() -> None:
    # A call touching every column once drew opaquely with OpenCV, because the copy of its rows was the image itself.
    for drawer in (OpenCVDrawer(), PillowDrawer()):
        rendered = (
            Canvas.open(np.zeros((20, 30, 3), dtype=np.uint8), channel_order=ChannelOrder.RGB, drawer=drawer)
            .draw_boxes([[-5, 5, 40, 10]], BoxStyle(color=Hex(value="#c8c8c8"), thickness=0, fill_opacity=0.5))
            .render()
        )
        np.testing.assert_array_equal(rendered[7, 15], [100, 100, 100])


def test_rectangles_outside_the_image_draw_nothing(drawer: Drawer) -> None:
    # Rectangles ending more than a pixel before the image once wrapped around to the far edge with OpenCV.
    target: UInt8Array = np.zeros((20, 30, 3), dtype=np.uint8)
    rectangles: Int64Array = np.array([[-8, 2, -3, 9], [4, -9, 12, -2]], dtype=np.int64)
    drawer.draw(target, [RectanglePrimitive(rectangles=rectangles, colors=np.full((2, 3), 255, dtype=np.uint8))])
    assert int(target.sum()) == 0
    rendered = (
        Canvas.open(np.zeros((20, 30, 3), dtype=np.uint8), channel_order=ChannelOrder.RGB, drawer=drawer)
        .draw_boxes([[5, -1, 20, 10]], BoxStyle(thickness=3))
        .render()
    )
    assert int(rendered[12:].sum()) == 0


def test_tile_grid_selects_overlapped_tiles_and_covers_them_exactly() -> None:
    grid = TileGrid(width=50, height=30, tile_size=10)
    tiles: BoolArray = grid.tiles_of_regions(np.array([[-5, -5, 1, 1], [25, 12, 41, 13], [60, 0, 70, 5]]))
    expected: BoolArray = np.zeros((3, 5), dtype=np.bool_)
    expected[0, 0] = True
    expected[1, 2:5] = True
    np.testing.assert_array_equal(tiles, expected)
    mask: BoolArray = np.zeros((30, 50), dtype=np.bool_)
    mask[29, 49] = True
    np.testing.assert_array_equal(np.flatnonzero(grid.tiles_of_mask(mask)), [14])
    selection: BoolArray = np.random.default_rng(0).random((3, 5)) < 0.5
    covered: Int64Array = np.zeros((30, 50), dtype=np.int64)
    for region in grid.regions(selection):
        covered[region.slices] += 1
    np.testing.assert_array_equal(covered, np.kron(selection, np.ones((10, 10)))[:30, :50])
    assert len(grid.regions(np.ones((3, 5), dtype=np.bool_))) == 1


def test_layer_buffer_copies_and_mixes_only_prepared_tiles() -> None:
    source: UInt8Array = np.full((20, 20, 3), 100, dtype=np.uint8)
    layer = LayerBuffer(source, tile_size=10)
    layer.prepare_regions(np.array([[0, 0, 3, 3]]))
    np.testing.assert_array_equal(layer.buffer[:10, :10], source[:10, :10])
    layer.buffer[:10, :10] = 200
    layer.buffer[10:, 10:] = 0  # never prepared, so never mixed back
    layer.composite(0.5)
    np.testing.assert_array_equal(source[0, 0], [150, 150, 150])
    np.testing.assert_array_equal(source[15, 15], [100, 100, 100])
    with pytest.raises(ValueError, match="parent"):
        LayerBuffer(source, tile_size=10, parent=layer)
