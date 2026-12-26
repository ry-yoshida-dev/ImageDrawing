import numpy as np
import pytest
from conftest import blank

from image_drawing import (
    BoxLabelPlacement,
    Canvas,
    ChannelOrder,
    FreeTypeTextRasterizer,
    HersheyTextRasterizer,
    LabelOverlapAvoidance,
    LabelPlateStyle,
    LabelStyle,
)


def test_resized_rasterizers_are_cached_and_keep_the_font() -> None:
    rasterizer = FreeTypeTextRasterizer(size=12, font_index=0)
    resized = rasterizer.resized(20)
    assert resized == FreeTypeTextRasterizer(size=20)
    assert rasterizer.resized(20) is resized
    assert rasterizer.resized(12) is rasterizer
    assert resized.rasterize("Ag").height > rasterizer.rasterize("Ag").height
    with pytest.raises(ValueError, match="positive"):
        _ = rasterizer.resized(0)


def test_resized_hershey_scales_its_fallback() -> None:
    hershey = HersheyTextRasterizer(height=10, non_ascii_fallback=FreeTypeTextRasterizer(size=14))
    resized = hershey.resized(20)
    assert isinstance(resized, HersheyTextRasterizer)
    assert resized.height == 20
    assert resized.non_ascii_fallback == FreeTypeTextRasterizer(size=28)
    assert resized.nominal_size == 20


def test_mixed_sizes_match_labels_drawn_with_each_size() -> None:
    style = LabelStyle(rasterizer=FreeTypeTextRasterizer(size=10))
    mixed = Canvas.open(blank(120, 200), channel_order=ChannelOrder.RGB)
    mixed.draw_box_labels(["small", "large"], [[10, 40, 60, 80], [100, 40, 190, 80]], style, text_sizes=[10, 24])
    separate = Canvas.open(blank(120, 200), channel_order=ChannelOrder.RGB)
    separate.draw_box_labels(["small"], [[10, 40, 60, 80]], style)
    separate.draw_box_labels(["large"], [[100, 40, 190, 80]], LabelStyle(rasterizer=FreeTypeTextRasterizer(size=24)))
    np.testing.assert_array_equal(mixed.render(), separate.render())
    plates = mixed.label_plates
    assert int(plates[1, 3] - plates[1, 1]) > int(plates[0, 3] - plates[0, 1])


def test_mixed_sizes_are_placed_in_one_priority_order() -> None:
    # Two labels of different sizes compete for the same box corner: the higher priority one takes it, whatever its
    # size, which separate calls per size could not guarantee.
    placement = BoxLabelPlacement(avoidance=LabelOverlapAvoidance.GREEDY)
    style = LabelStyle(rasterizer=FreeTypeTextRasterizer(size=10), box_placement=placement)
    boxes = [[40, 60, 120, 110], [42, 61, 125, 112]]
    first = Canvas.open(blank(160, 200), channel_order=ChannelOrder.RGB)
    first.draw_box_labels(["low", "high"], boxes, style, text_sizes=[10, 16], priorities=[0.1, 0.9])
    alone = Canvas.open(blank(160, 200), channel_order=ChannelOrder.RGB)
    alone.draw_box_labels(["high"], boxes[1:], style, text_sizes=[16])
    np.testing.assert_array_equal(first.label_plates[1], alone.label_plates[0])


def test_per_item_paddings_grow_the_plates() -> None:
    style = LabelStyle(plate=LabelPlateStyle(horizontal_padding=0, vertical_padding=0))
    canvas = Canvas.open(blank(120, 200), channel_order=ChannelOrder.RGB)
    canvas.draw_labels(["a", "a"], [[40, 60], [140, 60]], style, paddings=[[0, 0], [5, 3]])
    plates = canvas.label_plates
    widths = plates[:, 2] - plates[:, 0]
    heights = plates[:, 3] - plates[:, 1]
    assert int(widths[1] - widths[0]) == 10
    assert int(heights[1] - heights[0]) == 6


def test_size_and_padding_arguments_are_validated() -> None:
    canvas = Canvas.open(blank(), channel_order=ChannelOrder.RGB)
    box = [[10, 10, 30, 30]]
    with pytest.raises(ValueError, match="text_sizes"):
        canvas.draw_box_labels(["a"], box, text_sizes=[10, 12])
    with pytest.raises(ValueError, match="positive"):
        canvas.draw_box_labels(["a"], box, text_sizes=[0])
    with pytest.raises(TypeError, match="text_sizes"):
        canvas.draw_box_labels(["a"], box, text_sizes=[1.5])
    with pytest.raises(ValueError, match="paddings"):
        canvas.draw_box_labels(["a"], box, paddings=[1, 2])
    with pytest.raises(ValueError, match="negative"):
        canvas.draw_box_labels(["a"], box, paddings=[[-1, 0]])
    with pytest.raises(TypeError, match="paddings"):
        canvas.draw_labels(["a"], [[10, 10]], paddings=[[1.5, 0.0]])
