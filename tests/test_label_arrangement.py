import numpy as np
import pytest
from array_type import Float64Array, Int64Array, UInt8Array
from color import ReadableTextColor
from color.container import Hex
from conftest import blank

from image_drawing import (
    BoxLabelPlacement,
    Canvas,
    ChannelOrder,
    Drawer,
    HersheyTextRasterizer,
    LabelLayout,
    LabelOverlapAvoidance,
    LabelPlacement,
    LabelPlateStyle,
    LabelPosition,
    LabelPositionRanks,
    LabelStyle,
)


def _overlap(plates: Int64Array) -> int:
    widths = np.minimum(plates[:, None, 2], plates[None, :, 2]) - np.maximum(plates[:, None, 0], plates[None, :, 0])
    heights = np.minimum(plates[:, None, 3], plates[None, :, 3]) - np.maximum(plates[:, None, 1], plates[None, :, 1])
    areas = np.maximum(widths + 1, 0) * np.maximum(heights + 1, 0)
    return int((areas.sum() - np.trace(areas)) // 2)


def _crowd(seed: int, count: int = 30) -> tuple[Int64Array, Float64Array]:
    rng = np.random.default_rng(seed)
    corners = rng.uniform(0, [560, 380], (count, 2))
    boxes: Float64Array = np.concatenate([corners, corners + rng.uniform(20, 90, (count, 2))], axis=1)
    sizes: Int64Array = np.stack([rng.integers(30, 70, count), np.full(count, 14)], axis=1)
    return sizes, boxes


def _place(
    sizes: Int64Array,
    boxes: Float64Array,
    avoidance: LabelOverlapAvoidance,
    priorities: list[float] | None = None,
    obstacles: Int64Array | None = None,
) -> Int64Array:
    placement = BoxLabelPlacement(avoidance=avoidance)
    return LabelLayout.box_plates(sizes, boxes, placement, 640, 480, priorities=priorities, obstacles=obstacles)


def test_positions_sit_on_the_box_edges() -> None:
    sizes: Int64Array = np.array([[10, 6]])
    boxes: Float64Array = np.array([[20.0, 30.0, 60.0, 70.0]])

    def plate(position: LabelPosition, margin: int = 0) -> list[int]:
        only = LabelPositionRanks(**{other.value: 1 if other is position else None for other in LabelPosition})
        placement = BoxLabelPlacement(ranks=only, avoidance=LabelOverlapAvoidance.NONE, margin=margin)
        return [int(value) for value in LabelLayout.box_plates(sizes, boxes, placement, 100, 100)[0]]

    assert plate(LabelPosition.ABOVE_LEFT) == [20, 25, 29, 30]
    assert plate(LabelPosition.ABOVE_LEFT, margin=1) == [21, 24, 30, 29]
    assert plate(LabelPosition.INSIDE_TOP_LEFT) == [20, 30, 29, 35]
    assert plate(LabelPosition.ABOVE_RIGHT) == [51, 25, 60, 30]
    assert plate(LabelPosition.INSIDE_BOTTOM_RIGHT) == [51, 65, 60, 70]
    assert plate(LabelPosition.BELOW_LEFT) == [20, 70, 29, 75]
    assert plate(LabelPosition.ABOVE_CENTER) == [35, 25, 44, 30]
    assert plate(LabelPosition.INSIDE_CENTER) == [35, 47, 44, 52]


def test_none_takes_the_first_position_that_fits() -> None:
    sizes: Int64Array = np.array([[10, 6], [10, 6]])
    boxes: Float64Array = np.array([[20.0, 2.0, 60.0, 70.0], [20.0, 30.0, 60.0, 70.0]])
    plates = _place(sizes, boxes, LabelOverlapAvoidance.NONE)
    assert plates.tolist() == [[20, 2, 29, 7], [20, 25, 29, 30]]


@pytest.mark.parametrize("avoidance", [LabelOverlapAvoidance.GREEDY, LabelOverlapAvoidance.ITERATED])
def test_labels_of_touching_boxes_do_not_overlap_when_there_is_room(avoidance: LabelOverlapAvoidance) -> None:
    sizes: Int64Array = np.array([[40, 12]] * 3)
    boxes: Float64Array = np.array([[100.0, 100.0, 180.0, 200.0], [105.0, 102.0, 190.0, 210.0], [98.0, 99.0, 170, 190]])
    assert _overlap(_place(sizes, boxes, LabelOverlapAvoidance.NONE)) > 0
    plates = _place(sizes, boxes, avoidance)
    assert _overlap(plates) == 0
    assert plates[0].tolist() == [100, 89, 139, 100]


@pytest.mark.parametrize("avoidance", list(LabelOverlapAvoidance))
@pytest.mark.parametrize("seed", range(5))
def test_plates_stay_inside_the_image_and_placement_is_deterministic(
    avoidance: LabelOverlapAvoidance, seed: int
) -> None:
    sizes, boxes = _crowd(seed)
    boxes[0] = [-30.0, -20.0, 700.0, 10.0]
    plates = _place(sizes, boxes, avoidance)
    assert bool((plates[:, :2] >= 0).all()) and bool((plates[:, 2] < 640).all()) and bool((plates[:, 3] < 480).all())
    np.testing.assert_array_equal(plates[:, 2:] - plates[:, :2] + 1, sizes)
    np.testing.assert_array_equal(_place(sizes, boxes, avoidance), plates)


@pytest.mark.parametrize("seed", range(5))
def test_avoidance_reduces_overlap_and_iterating_never_hurts(seed: int) -> None:
    sizes, boxes = _crowd(seed, 40)
    none = _overlap(_place(sizes, boxes, LabelOverlapAvoidance.NONE))
    greedy = _overlap(_place(sizes, boxes, LabelOverlapAvoidance.GREEDY))
    iterated = _overlap(_place(sizes, boxes, LabelOverlapAvoidance.ITERATED))
    assert iterated <= greedy < none


def test_priorities_give_the_preferred_position_to_the_most_important_label() -> None:
    sizes: Int64Array = np.array([[40, 12], [40, 12]])
    boxes: Float64Array = np.array([[100.0, 100.0, 180.0, 200.0], [101.0, 100.0, 181.0, 200.0]])
    first = _place(sizes, boxes, LabelOverlapAvoidance.GREEDY)
    assert first[0].tolist() == [100, 89, 139, 100]
    second = _place(sizes, boxes, LabelOverlapAvoidance.GREEDY, priorities=[0.2, 0.9])
    assert second[1].tolist() == [101, 89, 140, 100]
    assert second[0].tolist() != [100, 89, 139, 100]


def test_obstacles_are_avoided() -> None:
    sizes: Int64Array = np.array([[40, 12]])
    boxes: Float64Array = np.array([[100.0, 100.0, 180.0, 200.0]])
    obstacles: Int64Array = np.array([[90, 80, 150, 101]])
    plate = _place(sizes, boxes, LabelOverlapAvoidance.GREEDY, obstacles=obstacles)[0]
    assert plate.tolist() == [100, 200, 139, 211]


def test_point_labels_flip_across_the_anchor_to_avoid_each_other() -> None:
    sizes: Int64Array = np.array([[20, 10], [20, 10]])
    anchors: Float64Array = np.array([[50.0, 50.0], [52.0, 52.0]])
    placement = LabelPlacement(avoidance=LabelOverlapAvoidance.GREEDY)
    plates = LabelLayout.plates(sizes, anchors, placement, 200, 200)
    assert plates.tolist() == [[50, 41, 69, 50], [52, 52, 71, 61]]
    unchanged = LabelLayout.plates(sizes, anchors, LabelPlacement(), 200, 200)
    assert _overlap(unchanged) > 0


def test_invalid_arrangement_inputs_are_rejected() -> None:
    sizes, boxes = _crowd(0, 3)
    with pytest.raises(ValueError, match="priorities"):
        _place(sizes, boxes, LabelOverlapAvoidance.GREEDY, priorities=[1.0, 2.0])
    with pytest.raises(ValueError, match="priorities"):
        _place(sizes, boxes, LabelOverlapAvoidance.GREEDY, priorities=[1.0, np.nan, 2.0])
    with pytest.raises(ValueError, match="obstacles"):
        _place(sizes, boxes, LabelOverlapAvoidance.GREEDY, obstacles=np.zeros((2, 3), dtype=np.int64))
    with pytest.raises(ValueError, match="at least one"):
        LabelPositionRanks(**dict.fromkeys((position.value for position in LabelPosition), None))
    with pytest.raises(ValueError, match="distinct"):
        LabelPositionRanks(above_left=1, inside_top_left=1)
    with pytest.raises(ValueError, match="margin"):
        BoxLabelPlacement(margin=-1)


def test_box_labels_on_a_canvas_avoid_each_other_and_earlier_labels(drawer: Drawer) -> None:
    style = LabelStyle(rasterizer=HersheyTextRasterizer(), plate=LabelPlateStyle(color=Hex(value="#ff0000")))
    canvas = Canvas.open(blank(120, 160), channel_order=ChannelOrder.RGB, drawer=drawer)
    canvas.draw_box_labels(["one", "two"], [[40, 60, 120, 110], [42, 61, 125, 112]], style)
    canvas.draw_box_labels(["three"], [[41, 62, 126, 113]], style)
    plates = canvas.label_plates
    assert _overlap(plates) == 0
    rendered: UInt8Array = canvas.render()
    assert int((rendered[:, :, 0] == 255).sum()) == int(
        ((plates[:, 2] - plates[:, 0] + 1) * (plates[:, 3] - plates[:, 1] + 1)).sum()
    )


def test_box_labels_skip_empty_texts_and_validate_inputs(drawer: Drawer) -> None:
    canvas = Canvas.open(blank(), channel_order=ChannelOrder.RGB, drawer=drawer)
    canvas.draw_box_labels(["", "x"], np.array([[1, 1, 20, 20], [np.nan, 0, 5, 5]]))
    assert int(canvas.render().sum()) == 0
    with pytest.raises(ValueError, match="same length"):
        canvas.draw_box_labels(["a"], [[1, 1, 5, 5], [2, 2, 6, 6]])
    with pytest.raises(ValueError, match="x_min <= x_max"):
        canvas.draw_box_labels(["a"], [[5, 1, 1, 5]])
    with pytest.raises(ValueError, match="colors"):
        canvas.draw_box_labels(["", ""], [[1, 1, 5, 5]] * 2, plate_colors=np.zeros((3, 3), dtype=np.uint8))


def test_contrast_text_color_follows_each_plate(drawer: Drawer) -> None:
    style = LabelStyle(rasterizer=HersheyTextRasterizer(), contrast_text_color=ReadableTextColor())
    plates: UInt8Array = np.array([[255, 220, 0], [20, 40, 200]], dtype=np.uint8)
    for channel_order in ChannelOrder:
        canvas = Canvas.open(blank(60, 120), channel_order=channel_order, drawer=drawer)
        canvas.draw_box_labels(["Mg", "Mg"], [[5, 20, 50, 50], [65, 20, 110, 50]], style, plate_colors=plates)
        rendered: UInt8Array = canvas.render()
        rgb: UInt8Array = rendered if channel_order is ChannelOrder.RGB else rendered[:, :, ::-1]
        left = {tuple(pixel) for pixel in rgb[8:20, 5:50].reshape(-1, 3).tolist()}
        right = {tuple(pixel) for pixel in rgb[8:20, 65:110].reshape(-1, 3).tolist()}
        assert (20, 20, 24) in left and (255, 255, 255) not in left
        assert (255, 255, 255) in right and (20, 20, 24) not in right


def test_ranks_order_positions_and_rule_out_unranked_ones() -> None:
    assert LabelPositionRanks().ordered_positions == (
        LabelPosition.ABOVE_LEFT,
        LabelPosition.INSIDE_TOP_LEFT,
        LabelPosition.ABOVE_RIGHT,
        LabelPosition.INSIDE_TOP_RIGHT,
        LabelPosition.BELOW_LEFT,
        LabelPosition.INSIDE_BOTTOM_LEFT,
        LabelPosition.BELOW_RIGHT,
        LabelPosition.INSIDE_BOTTOM_RIGHT,
    )
    ranks = LabelPositionRanks(above_center=-5, above_left=None, inside_top_left=10)
    assert ranks.ordered_positions[:2] == (LabelPosition.ABOVE_CENTER, LabelPosition.ABOVE_RIGHT)
    assert LabelPosition.ABOVE_LEFT not in ranks.ordered_positions
    assert ranks.ordered_positions[-1] is LabelPosition.INSIDE_TOP_LEFT
