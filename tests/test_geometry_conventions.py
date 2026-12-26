import numpy as np
import pytest
from array_type import BoolArray, UInt8Array
from color.container import Hex
from conftest import blank

from image_drawing import (
    BoxStyle,
    Canvas,
    ChannelOrder,
    Drawer,
    LineStyle,
    MaskStyle,
    OpenCVDrawer,
    PillowDrawer,
    PointStyle,
    PolygonStyle,
    StrokeAlignment,
)

NAN = float("nan")
WHITE = Hex(value="#ffffff")


def _coverage(image: UInt8Array) -> float:
    """Drawn area in pixels of a white drawing on black."""
    return float(image[:, :, 0].sum()) / 255.0


def _canvas(drawer: Drawer, height: int = 61, width: int = 61) -> Canvas[UInt8Array]:
    return Canvas.open(blank(height, width), channel_order=ChannelOrder.RGB, drawer=drawer)


@pytest.mark.parametrize(
    ("alignment", "thickness", "expected_outer", "expected_inner"),
    [
        (StrokeAlignment.CENTER, 1, (10, 20, 30, 40), (11, 21, 29, 39)),
        (StrokeAlignment.CENTER, 2, (9, 19, 31, 41), (11, 21, 29, 39)),
        (StrokeAlignment.CENTER, 3, (9, 19, 31, 41), (12, 22, 28, 38)),
        (StrokeAlignment.INSIDE, 3, (10, 20, 30, 40), (13, 23, 27, 37)),
        (StrokeAlignment.OUTSIDE, 3, (7, 17, 33, 43), (10, 20, 30, 40)),
    ],
)
def test_box_outline_pixels(
    drawer: Drawer,
    alignment: StrokeAlignment,
    thickness: int,
    expected_outer: tuple[int, int, int, int],
    expected_inner: tuple[int, int, int, int],
) -> None:
    rendered = (
        _canvas(drawer)
        .draw_boxes([[10, 20, 30, 40]], BoxStyle(color=WHITE, thickness=thickness, alignment=alignment))
        .render()
    )
    is_drawn: BoolArray = rendered[:, :, 0] == 255
    expected: BoolArray = np.zeros_like(is_drawn)
    x0, y0, x1, y1 = expected_outer
    expected[y0 : y1 + 1, x0 : x1 + 1] = True
    ix0, iy0, ix1, iy1 = expected_inner
    expected[iy0 : iy1 + 1, ix0 : ix1 + 1] = False
    np.testing.assert_array_equal(is_drawn, expected)
    assert set(np.unique(rendered).tolist()) <= {0, 255}


def test_box_edges_round_half_up_and_are_inclusive(drawer: Drawer) -> None:
    rendered = (
        _canvas(drawer)
        .draw_boxes([[2.5, 3.4, 5.49, 7.5]], BoxStyle(color=WHITE, thickness=1, fill_opacity=1.0))
        .render()
    )
    rows, columns = np.nonzero(rendered[:, :, 0])
    assert [int(columns.min()), int(columns.max()), int(rows.min()), int(rows.max())] == [3, 5, 3, 8]


def test_thick_outline_of_small_box_fills_it(drawer: Drawer) -> None:
    rendered = _canvas(drawer).draw_boxes([[10, 10, 11, 11]], BoxStyle(color=WHITE, thickness=2)).render()
    assert int((rendered[:, :, 0] == 255).sum()) == 4 * 4
    holed = _canvas(drawer).draw_boxes([[10, 10, 12, 12]], BoxStyle(color=WHITE, thickness=2)).render()
    assert int((holed[:, :, 0] == 255).sum()) == 5 * 5 - 1
    assert holed[11, 11, 0] == 0


def test_box_fill_uses_item_color_and_fill_opacity(drawer: Drawer) -> None:
    rendered = (
        _canvas(drawer)
        .draw_boxes(
            [[10, 10, 20, 20]],
            BoxStyle(thickness=0, fill_opacity=0.5),
            colors=np.array([[200, 100, 50]], dtype=np.uint8),
        )
        .render()
    )
    np.testing.assert_array_equal(rendered[15, 15], [100, 50, 25])
    np.testing.assert_array_equal(rendered[9, 9], [0, 0, 0])


def test_box_with_minimum_above_maximum_is_rejected(drawer: Drawer) -> None:
    with pytest.raises(ValueError, match="x_min <= x_max"):
        _canvas(drawer).draw_boxes([[10, 10, 5, 20]])


@pytest.mark.parametrize("thickness", [1, 2, 3, 4, 6])
def test_segment_width_matches_thickness(drawer: Drawer, thickness: int) -> None:
    rendered = (
        _canvas(drawer).draw_segments([[10, 30]], [[50, 30]], LineStyle(color=WHITE, thickness=thickness)).render()
    )
    width: float = float(rendered[:, 30, 0].sum()) / 255.0
    tolerance: float = 0.4 if isinstance(drawer, OpenCVDrawer) else 0.05
    assert width == pytest.approx(thickness, abs=tolerance)
    profile = rendered[:, 30, 0].astype(np.float64)
    center: float = float((profile * np.arange(61)).sum() / profile.sum())
    assert center == pytest.approx(30.0, abs=0.51)


def test_segments_have_round_caps(drawer: Drawer) -> None:
    rendered = _canvas(drawer).draw_segments([[20, 30]], [[40, 30]], LineStyle(color=WHITE, thickness=6)).render()
    assert rendered[30, 22, 0] == 255
    assert rendered[30, 17, 0] >= 100
    assert rendered[30, 15, 0] < 64
    assert rendered[26, 17, 0] < 128


@pytest.mark.parametrize("thickness", [1, 2, 4, 6])
def test_ring_width_matches_thickness(drawer: Drawer, thickness: int) -> None:
    rendered = (
        _canvas(drawer)
        .draw_points([[30, 30]], PointStyle(color=WHITE, radius=15, is_filled=False, thickness=thickness))
        .render()
    )
    width: float = float(rendered[30, :30, 0].sum()) / 255.0
    assert width == pytest.approx(thickness, abs=0.4)


@pytest.mark.parametrize("radius", [0.0, 1.0, 2.5, 5.0, 10.0])
def test_disc_covers_pixel_centers_within_radius(drawer: Drawer, radius: float) -> None:
    rendered = _canvas(drawer).draw_points([[30.3, 29.8]], PointStyle(color=WHITE, radius=radius)).render()
    expected_area: float = float(np.pi * (radius + 0.5) ** 2)
    assert _coverage(rendered) == pytest.approx(expected_area, rel=0.1, abs=0.3)
    weights = rendered[:, :, 0].astype(np.float64)
    rows, columns = np.indices(weights.shape)
    assert float((columns * weights).sum() / weights.sum()) == pytest.approx(30.3, abs=0.35)
    assert float((rows * weights).sum() / weights.sum()) == pytest.approx(29.8, abs=0.35)


def test_radius_zero_is_one_pixel() -> None:
    hard = _canvas(PillowDrawer(supersampling=1)).draw_points([[30, 30]], PointStyle(color=WHITE, radius=0)).render()
    assert np.argwhere(hard[:, :, 0] == 255).tolist() == [[30, 30]]
    assert _coverage(hard) == 1.0
    # OpenCV's anti-aliasing spreads the pixel's coverage, but only the pixel itself holds a main share of it.
    smooth = _canvas(OpenCVDrawer()).draw_points([[30, 30]], PointStyle(color=WHITE, radius=0)).render()
    assert np.argwhere(smooth[:, :, 0] >= smooth.max() / 2).tolist() == [[30, 30]]
    assert _coverage(smooth) == pytest.approx(1.0, abs=0.3)


def test_backends_cover_the_same_disc_pixels() -> None:
    hard, smooth = (
        _canvas(drawer).draw_points([[30, 30]], PointStyle(color=WHITE, radius=7)).render()[:, :, 0]
        for drawer in (PillowDrawer(supersampling=1), OpenCVDrawer())
    )
    # A disc's edge lies where the coverage crosses one half, so thresholding there gives its hard-edged pixels.
    is_covered: BoolArray = smooth >= 128
    # Pixels whose centers lie almost exactly on the circle may fall either way, depending on each rasterizer.
    assert int(((hard == 255) != is_covered).sum()) <= 0.06 * np.pi * 7.5**2
    for area in (int((hard == 255).sum()), int(is_covered.sum())):
        assert area == pytest.approx(float(np.pi * 7.5**2), rel=0.05)


def test_polygon_covers_boundary_pixels(drawer: Drawer) -> None:
    square = [[10, 10], [40, 10], [40, 30], [10, 30]]
    rendered = (
        _canvas(drawer).draw_polygons([square], PolygonStyle(color=WHITE, thickness=0, fill_opacity=1.0)).render()
    )
    assert _coverage(rendered) == pytest.approx(31 * 21, rel=0.04)
    assert rendered[10, 10, 0] > 128
    assert rendered[30, 40, 0] > 128


def test_polygon_with_fewer_than_three_vertices_is_skipped(drawer: Drawer) -> None:
    rendered = (
        _canvas(drawer).draw_polygons([[[10.0, 10.0], [20.0, 20.0], [NAN, 5.0]]], PolygonStyle(color=WHITE)).render()
    )
    assert int(rendered.sum()) == 0


def test_masks_are_identical_across_backends_and_last_mask_wins() -> None:
    masks: BoolArray = np.zeros((2, 20, 20), dtype=np.bool_)
    masks[0, 2:12, 2:12] = True
    masks[1, 8:18, 8:18] = True
    colors = np.array([[255, 0, 0], [0, 0, 255]], dtype=np.uint8)
    images: list[UInt8Array] = [
        Canvas.open(blank(20, 20), channel_order=ChannelOrder.RGB, drawer=drawer)
        .draw_masks(masks, MaskStyle(opacity=0.5), colors=colors)
        .render()
        for drawer in (PillowDrawer(), OpenCVDrawer())
    ]
    np.testing.assert_array_equal(images[0], images[1])
    np.testing.assert_array_equal(images[0][10, 10], [0, 0, 128])
    np.testing.assert_array_equal(images[0][4, 4], [128, 0, 0])
    np.testing.assert_array_equal(images[0][0, 0], [0, 0, 0])


def test_overlapping_masks_blend_in_order_when_asked(drawer: Drawer) -> None:
    masks: BoolArray = np.zeros((3, 20, 20), dtype=np.bool_)
    masks[0, 2:12, 2:12] = True
    masks[1, 8:18, 8:18] = True
    masks[2, 10:12, 10:12] = True
    colors = np.array([[255, 0, 0], [0, 0, 255], [0, 201, 0]], dtype=np.uint8)
    image: UInt8Array = np.random.default_rng(0).integers(0, 256, (20, 20, 3), dtype=np.uint8)
    expected = image.astype(np.float64)
    for mask, color in zip(masks, colors, strict=True):
        expected[mask] = 0.6 * expected[mask] + 0.4 * color
    rendered = (
        Canvas.open(image, channel_order=ChannelOrder.RGB, drawer=drawer)
        .draw_masks(masks, MaskStyle(opacity=0.4, is_overlap_blended=True), colors=colors)
        .render()
    )
    np.testing.assert_array_equal(rendered, np.rint(expected))
    # A single mask has nothing to overlap, so both ways agree.
    single, blended = (
        Canvas.open(image, channel_order=ChannelOrder.RGB, drawer=drawer)
        .draw_masks(masks[0], MaskStyle(opacity=0.4, is_overlap_blended=is_blended))
        .render()
        for is_blended in (False, True)
    )
    np.testing.assert_array_equal(single, blended)


def test_mask_outline_follows_boundary(drawer: Drawer) -> None:
    mask: BoolArray = np.zeros((30, 30), dtype=np.bool_)
    mask[10:20, 10:20] = True
    rendered = (
        Canvas.open(blank(30, 30), channel_order=ChannelOrder.RGB, drawer=drawer)
        .draw_masks(mask, MaskStyle(color=WHITE, opacity=0.0, outline_thickness=1))
        .render()
    )
    assert rendered[10, 15, 0] > 200
    assert rendered[19, 15, 0] > 200
    assert rendered[15, 15, 0] == 0


def test_masks_must_match_image_and_be_boolean(drawer: Drawer) -> None:
    canvas = _canvas(drawer, 20, 20)
    with pytest.raises(ValueError, match="masks must have shape"):
        canvas.draw_masks(np.zeros((1, 10, 20), dtype=np.bool_))
    with pytest.raises(TypeError, match="boolean"):
        canvas.draw_masks(np.zeros((20, 20), dtype=np.uint8))


def test_backends_agree_on_a_mixed_scene() -> None:
    def scene(drawer: Drawer) -> UInt8Array:
        canvas = Canvas.open(np.full((120, 160, 3), 60, dtype=np.uint8), channel_order=ChannelOrder.RGB, drawer=drawer)
        keypoints = np.array([[40.2, 20.7], [30.5, 60.1], [50.0, 60.0], [20.3, 100.4], [60.8, 99.6]])
        canvas.draw_segments(keypoints[[0, 0, 1, 2]], keypoints[[1, 2, 3, 4]], LineStyle(thickness=3))
        canvas.draw_points(keypoints, PointStyle(radius=4, border_color=WHITE, border_thickness=1))
        canvas.draw_polygons([[[100, 10], [150, 30], [130, 80], [95, 60]]], PolygonStyle())
        canvas.draw_polylines([np.stack([np.linspace(5, 155, 40), 110 + 6 * np.sin(np.linspace(0, 9, 40))], 1)])
        canvas.draw_boxes([[10, 10, 70, 105]], BoxStyle(fill_opacity=0.2))
        return canvas.render()

    pillow, opencv = scene(PillowDrawer()), scene(OpenCVDrawer())
    difference = np.abs(pillow.astype(np.int64) - opencv.astype(np.int64))
    assert float(difference.mean()) < 1.5
    assert float((difference.max(axis=2) > 96).mean()) < 0.01


def test_pillow_tiles_match_a_single_layer(monkeypatch: pytest.MonkeyPatch) -> None:
    def scene(drawer: Drawer) -> UInt8Array:
        canvas = Canvas.open(np.full((50, 70, 3), 30, dtype=np.uint8), channel_order=ChannelOrder.RGB, drawer=drawer)
        canvas.draw_segments([[3, 4], [60, 2]], [[66, 45], [5, 47]], LineStyle(thickness=3, opacity=0.6))
        canvas.draw_points([[7, 7], [33, 25], [64, 44]], PointStyle(radius=5))
        return canvas.render()

    single_layer: UInt8Array = scene(PillowDrawer())
    monkeypatch.setattr("image_drawing.backends.drawers.pillow._TILE_SIZE", 7)
    np.testing.assert_array_equal(scene(PillowDrawer()), single_layer)
