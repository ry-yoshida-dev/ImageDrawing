import numpy as np
import pytest
from color.container import Hex
from conftest import blank

from image_drawing import (
    BoxStyle,
    Canvas,
    ChannelOrder,
    Drawer,
    FreeTypeTextRasterizer,
    HersheyTextRasterizer,
    LabelPlacement,
    LabelPlateStyle,
    LabelTextStyle,
    LineStyle,
    MaskStyle,
    PillowDrawer,
    PointStyle,
    PolygonStyle,
)
from image_drawing.primitives import DiscPrimitive, RectanglePrimitive

NAN = float("nan")
WHITE = Hex(value="#ffffff")


@pytest.mark.parametrize(
    "build",
    [
        lambda: PointStyle(radius=-1.0),
        lambda: PointStyle(thickness=0),
        lambda: PointStyle(border_thickness=-1),
        lambda: PointStyle(opacity=1.5),
        lambda: LineStyle(thickness=0),
        lambda: LineStyle(opacity=-0.1),
        lambda: BoxStyle(thickness=-1),
        lambda: BoxStyle(fill_opacity=2.0),
        lambda: PolygonStyle(thickness=-1),
        lambda: PolygonStyle(opacity=2.0),
        lambda: MaskStyle(opacity=2.0),
        lambda: MaskStyle(outline_thickness=-1),
        lambda: LabelPlateStyle(horizontal_padding=-1),
        lambda: LabelTextStyle(outline_width=-1),
        lambda: LabelPlateStyle(opacity=1.5),
        lambda: LabelPlacement(margin=-1),
        lambda: FreeTypeTextRasterizer(size=0),
        lambda: FreeTypeTextRasterizer(font_index=-1),
        lambda: HersheyTextRasterizer(height=0),
        lambda: HersheyTextRasterizer(thickness=0),
        lambda: PillowDrawer(supersampling=0),
        lambda: PillowDrawer(supersampling=17),
        lambda: PillowDrawer(tile_size=0),
    ],
)
def test_invalid_settings_are_rejected(build: object) -> None:
    assert callable(build)
    with pytest.raises(ValueError):
        build()


def test_infinite_coordinates_are_rejected(drawer: Drawer) -> None:
    canvas = Canvas.open(blank(), channel_order=ChannelOrder.RGB, drawer=drawer)
    with pytest.raises(ValueError, match="infinite"):
        canvas.draw_points([[np.inf, 1.0]])
    with pytest.raises(ValueError, match="infinite"):
        canvas.draw_boxes([[0, 0, np.inf, 1]])


@pytest.mark.parametrize("points", [[1.0, 2.0], [[1.0, 2.0, 3.0]], [[[1.0, 2.0]]]])
def test_point_shapes_are_checked(
    drawer: Drawer, points: list[float] | list[list[float]] | list[list[list[float]]]
) -> None:
    canvas = Canvas.open(blank(), channel_order=ChannelOrder.RGB, drawer=drawer)
    with pytest.raises(ValueError, match=r"shape \(N, 2\)"):
        canvas.draw_points(points)


def test_empty_inputs_draw_nothing(drawer: Drawer) -> None:
    rendered = (
        Canvas.open(blank(10, 10), channel_order=ChannelOrder.RGB, drawer=drawer)
        .draw_points(np.zeros((0, 2)))
        .draw_segments([], [])
        .draw_polylines([])
        .draw_boxes(np.zeros((0, 4)))
        .draw_polygons([])
        .draw_masks(np.zeros((0, 10, 10), dtype=np.bool_))
        .draw_labels([], np.zeros((0, 2)))
        .render()
    )
    assert int(rendered.sum()) == 0


def test_nan_items_are_skipped(drawer: Drawer) -> None:
    rendered = (
        Canvas.open(blank(20, 20), channel_order=ChannelOrder.RGB, drawer=drawer)
        .draw_points([[np.nan, 5.0], [10.0, 10.0]], PointStyle(color=WHITE, radius=1), radii=[3.0, 1.0])
        .draw_segments([[0.0, 0.0], [NAN, 0.0]], [[NAN, 19.0], [19.0, 19.0]], LineStyle(color=WHITE))
        .draw_boxes([[np.nan, 0, 5, 5]], BoxStyle(color=WHITE))
        .render()
    )
    assert rendered[10, 10, 0] == 255
    outside = rendered.copy()
    outside[7:14, 7:14] = 0
    assert int(outside.sum()) == 0


def test_polyline_skips_nan_vertices(drawer: Drawer) -> None:
    rendered = (
        Canvas.open(blank(20, 20), channel_order=ChannelOrder.RGB, drawer=drawer)
        .draw_polylines([[[2.0, 10.0], [NAN, NAN], [17.0, 10.0]], [[NAN, 1.0]]], LineStyle(color=WHITE, thickness=1))
        .render()
    )
    assert rendered[10, 10, 0] > 200
    assert int(rendered[:9].sum()) == 0


def test_single_vertex_polyline_is_a_dot(drawer: Drawer) -> None:
    rendered = (
        Canvas.open(blank(20, 20), channel_order=ChannelOrder.RGB, drawer=drawer)
        .draw_polylines([[[10, 10]]], LineStyle(color=WHITE, thickness=3))
        .render()
    )
    assert rendered[10, 10, 0] == 255
    assert rendered[10, 15, 0] == 0


def test_closed_polyline_joins_last_vertex_to_first(drawer: Drawer) -> None:
    triangle = [[3, 3], [16, 3], [16, 16]]
    open_line = (
        Canvas.open(blank(20, 20), channel_order=ChannelOrder.RGB, drawer=drawer)
        .draw_polylines([triangle], LineStyle(color=WHITE, thickness=1))
        .render()
    )
    closed_line = (
        Canvas.open(blank(20, 20), channel_order=ChannelOrder.RGB, drawer=drawer)
        .draw_polylines([triangle], LineStyle(color=WHITE, thickness=1), is_closed=True)
        .render()
    )
    assert open_line[9, 9, 0] < 64
    assert closed_line[9, 9, 0] > 128


def test_per_item_arguments_are_checked(drawer: Drawer) -> None:
    canvas = Canvas.open(blank(), channel_order=ChannelOrder.RGB, drawer=drawer)
    with pytest.raises(ValueError, match=r"colors must have shape \(2, 3\)"):
        canvas.draw_points([[1, 1], [2, 2]], colors=np.zeros((3, 3), dtype=np.uint8))
    with pytest.raises(TypeError, match="uint8"):
        canvas.draw_points([[1, 1]], colors=np.zeros((1, 3), dtype=np.float64))  # pyright: ignore[reportArgumentType]
    with pytest.raises(ValueError, match="hold 2 colors"):
        canvas.draw_points([[1, 1], [2, 2]], colors=[WHITE])
    with pytest.raises(ValueError, match="radii"):
        canvas.draw_points([[1, 1]], radii=[-1.0])
    with pytest.raises(TypeError, match="integers"):
        canvas.draw_segments([[1, 1]], [[2, 2]], thicknesses=[1.5])
    with pytest.raises(ValueError, match="positive"):
        canvas.draw_segments([[1, 1]], [[2, 2]], thicknesses=[0])
    with pytest.raises(ValueError, match="same length"):
        canvas.draw_segments([[1, 1]], [[2, 2], [3, 3]])


def test_per_item_radii_and_thicknesses(drawer: Drawer) -> None:
    rendered = (
        Canvas.open(blank(40, 40), channel_order=ChannelOrder.RGB, drawer=drawer)
        .draw_points([[10, 10], [30, 30]], PointStyle(color=WHITE), radii=[1.0, 6.0])
        .render()
    )
    assert rendered[10, 13, 0] == 0
    assert rendered[30, 35, 0] == 255


def test_drawer_rejects_invalid_targets() -> None:
    drawer = PillowDrawer()
    primitive = RectanglePrimitive(
        rectangles=np.array([[0, 0, 1, 1]], dtype=np.int64), colors=np.zeros((1, 3), dtype=np.uint8)
    )
    with pytest.raises(TypeError):
        drawer.draw(np.zeros((4, 4, 3), dtype=np.float64), [primitive])  # pyright: ignore[reportArgumentType]
    with pytest.raises(ValueError, match="shape"):
        drawer.draw(np.zeros((4, 4), dtype=np.uint8), [primitive])
    with pytest.raises(ValueError, match="C-contiguous"):
        drawer.draw(np.zeros((4, 8, 3), dtype=np.uint8)[:, ::2], [primitive])
    with pytest.raises(ValueError, match="opacity"):
        drawer.draw(blank(4, 4), [primitive], opacity=1.5)


def test_primitives_check_shapes() -> None:
    with pytest.raises(ValueError, match="shapes"):
        DiscPrimitive(centers=np.zeros((2, 2)), radii=np.zeros(1), colors=np.zeros((2, 3), dtype=np.uint8))
    with pytest.raises(ValueError, match="x_min <= x_max"):
        RectanglePrimitive(rectangles=np.array([[5, 0, 1, 1]], dtype=np.int64), colors=np.zeros((1, 3), dtype=np.uint8))
