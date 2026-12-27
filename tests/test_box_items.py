import numpy as np
import pytest
from color.container import Hex
from conftest import blank

from image_drawing import BoxShape, BoxStyle, Canvas, ChannelOrder, Drawer, StrokeAlignment
from image_drawing.layout import BoxOutlineBuilder

RED = Hex(value="#ff0000")


def _drawn(image: np.ndarray[tuple[int, ...], np.dtype[np.uint8]]) -> np.ndarray[tuple[int, ...], np.dtype[np.bool_]]:
    return image.any(axis=2)


@pytest.mark.parametrize(
    ("alignment", "expected"), [(StrokeAlignment.CENTER, [0, 1, 1, 2]), (StrokeAlignment.INSIDE, [0, 0, 0, 0])]
)
def test_stroke_alignment_outward(alignment: StrokeAlignment, expected: list[int]) -> None:
    assert alignment.outward([1, 2, 3, 4]).tolist() == expected
    assert StrokeAlignment.OUTSIDE.outward(np.array([[1, 2]])).tolist() == [[1, 2]]
    with pytest.raises(TypeError):
        _ = alignment.outward([1.5])
    with pytest.raises(ValueError):
        _ = alignment.outward([-1])


def test_per_item_thicknesses_match_separate_calls(drawer: Drawer) -> None:
    boxes = np.array([[5.0, 5.0, 25.0, 25.0], [30.0, 30.0, 55.0, 50.0]])
    colors = np.array([[255, 0, 0], [0, 255, 0]], dtype=np.uint8)
    style = BoxStyle(alignment=StrokeAlignment.OUTSIDE)
    together = Canvas.open(blank(), channel_order=ChannelOrder.RGB, drawer=drawer)
    together.draw_boxes(boxes, style, colors=colors, thicknesses=[1, 4])
    apart = Canvas.open(blank(), channel_order=ChannelOrder.RGB, drawer=drawer)
    apart.draw_boxes(boxes[:1], BoxStyle(thickness=1, alignment=StrokeAlignment.OUTSIDE), colors=colors[:1])
    apart.draw_boxes(boxes[1:], BoxStyle(thickness=4, alignment=StrokeAlignment.OUTSIDE), colors=colors[1:])
    np.testing.assert_array_equal(together.render(), apart.render())


def test_per_item_thicknesses_override_a_zero_style_thickness() -> None:
    canvas = Canvas.open(blank(), channel_order=ChannelOrder.RGB)
    canvas.draw_boxes([[10, 10, 20, 20]], BoxStyle(thickness=0), thicknesses=[2])
    assert bool(_drawn(canvas.render())[10, 15])
    with pytest.raises(ValueError, match="negative"):
        canvas.draw_boxes([[10, 10, 20, 20]], thicknesses=[-1])
    unoutlined = Canvas.open(blank(), channel_order=ChannelOrder.RGB)
    unoutlined.draw_boxes([[10, 10, 20, 20], [30, 30, 40, 40]], thicknesses=[0, 2])
    drawn = _drawn(unoutlined.render())
    assert not bool(drawn[10, 15]) and bool(drawn[30, 35])
    with pytest.raises(TypeError):
        canvas.draw_boxes([[10, 10, 20, 20]], thicknesses=[1.5])
    with pytest.raises(ValueError, match="shape"):
        canvas.draw_boxes([[10, 10, 20, 20]], thicknesses=[1, 2])


def test_per_item_opacities_match_consecutive_calls(drawer: Drawer) -> None:
    boxes = np.array([[5.0, 5.0, 30.0, 30.0], [15.0, 15.0, 40.0, 40.0], [20.0, 20.0, 50.0, 50.0]])
    colors = np.array([[255, 0, 0], [0, 255, 0], [0, 0, 255]], dtype=np.uint8)
    style = BoxStyle(thickness=3, opacity=0.8, fill_opacity=0.5)
    weights = [0.5, 0.5, 1.0]
    together = Canvas.open(blank(), channel_order=ChannelOrder.RGB, drawer=drawer)
    together.draw_boxes(boxes, style, colors=colors, opacities=weights)
    apart = Canvas.open(blank(), channel_order=ChannelOrder.RGB, drawer=drawer)
    apart.draw_boxes(boxes[:2], BoxStyle(thickness=3, opacity=0.4, fill_opacity=0.25), colors=colors[:2])
    apart.draw_boxes(boxes[2:], style, colors=colors[2:])
    np.testing.assert_array_equal(together.render(), apart.render())
    with pytest.raises(ValueError, match="opacities"):
        together.draw_boxes(boxes, opacities=[0.5, 1.5, 1.0])


def test_equal_opacities_are_one_layer() -> None:
    boxes = [[5, 5, 30, 30], [10, 10, 40, 40]]
    with_weights = Canvas.open(blank(), channel_order=ChannelOrder.RGB)
    with_weights.draw_boxes(boxes, BoxStyle(opacity=0.5), opacities=[1.0, 1.0])
    without = Canvas.open(blank(), channel_order=ChannelOrder.RGB)
    without.draw_boxes(boxes, BoxStyle(opacity=0.5))
    np.testing.assert_array_equal(with_weights.render(), without.render())


def test_corner_brackets_cover_only_the_corners(drawer: Drawer) -> None:
    canvas = Canvas.open(blank(), channel_order=ChannelOrder.RGB, drawer=drawer)
    style = BoxStyle(color=RED, thickness=2, alignment=StrokeAlignment.INSIDE, shape=BoxShape.CORNERS)
    canvas.draw_boxes([[10, 10, 49, 29]], style)
    drawn = _drawn(canvas.render())
    # The shorter side is 20 pixels, so each arm is 5 pixels long and 2 thick.
    expected = np.zeros_like(drawn)
    for x0, x1 in ((10, 14), (45, 49)):
        for y0, y1 in ((10, 11), (28, 29)):
            expected[y0 : y1 + 1, x0 : x1 + 1] = True
    for x0, x1 in ((10, 11), (48, 49)):
        for y0, y1 in ((10, 14), (25, 29)):
            expected[y0 : y1 + 1, x0 : x1 + 1] = True
    np.testing.assert_array_equal(drawn, expected)


def test_corner_brackets_of_small_boxes_stay_inside_the_outline() -> None:
    boxes = np.array([[0, 0, 2, 2], [10, 10, 30, 11]], dtype=np.int64)
    rectangles, indices = BoxOutlineBuilder.bands(
        boxes, np.array([2, 3], dtype=np.int64), StrokeAlignment.INSIDE, BoxShape.CORNERS, 0.5
    )
    assert set(indices.tolist()) == {0, 1}
    for rectangle, index in zip(rectangles.tolist(), indices.tolist(), strict=True):
        x0, y0, x1, y1 = boxes[index].tolist()
        assert x0 <= rectangle[0] <= rectangle[2] <= x1
        assert y0 <= rectangle[1] <= rectangle[3] <= y1


def test_outer_bounds_match_the_drawn_outline() -> None:
    style = BoxStyle(thickness=3, alignment=StrokeAlignment.OUTSIDE)
    bounds = style.outer_bounds([[10.4, 10.0, 20.0, 20.6]], thicknesses=[4])
    assert bounds.tolist() == [[6, 6, 24, 25]]
    canvas = Canvas.open(blank(), channel_order=ChannelOrder.RGB)
    canvas.draw_boxes([[10.4, 10.0, 20.0, 20.6]], style, thicknesses=[4])
    rows, columns = np.nonzero(_drawn(canvas.render()))
    assert [int(columns.min()), int(rows.min()), int(columns.max()), int(rows.max())] == bounds[0].tolist()
    assert BoxStyle(thickness=2).outer_bounds([[10, 10, 20, 20]]).tolist() == [[9, 9, 21, 21]]
    assert BoxStyle(thickness=2).outer_bounds([[10, 10, 20, 20]], thicknesses=[0]).tolist() == [[10, 10, 20, 20]]
    with pytest.raises(ValueError, match="finite"):
        _ = style.outer_bounds([[float("nan"), 0, 1, 1]])


def test_corner_length_is_validated() -> None:
    with pytest.raises(ValueError, match="corner_length"):
        _ = BoxStyle(corner_length=0.0)
    with pytest.raises(ValueError, match="corner_length"):
        _ = BoxStyle(corner_length=0.6)
