import numpy as np
import pytest
from array_type import UInt8Array
from color.container import Hex
from conftest import blank

from image_drawing import BoxStyle, Canvas, ChannelOrder, Drawer, LineStyle, PointStyle

WHITE = Hex(value="#ffffff")


def test_overlapping_items_of_one_call_blend_once(drawer: Drawer) -> None:
    rendered = (
        Canvas.open(blank(40, 40), channel_order=ChannelOrder.RGB, drawer=drawer)
        .draw_points([[20, 20], [22, 20]], PointStyle(color=WHITE, radius=6, opacity=0.5))
        .render()
    )
    assert rendered[20, 21, 0] in (127, 128)


def test_opacity_mixes_with_background(drawer: Drawer) -> None:
    image: UInt8Array = np.full((20, 20, 3), 100, dtype=np.uint8)
    rendered = (
        Canvas.open(image, channel_order=ChannelOrder.RGB, drawer=drawer)
        .draw_boxes([[2, 2, 17, 17]], BoxStyle(color=WHITE, thickness=0, fill_opacity=0.25))
        .render()
    )
    np.testing.assert_array_equal(rendered[10, 10], [139, 139, 139])
    np.testing.assert_array_equal(rendered[0, 0], [100, 100, 100])


def test_zero_opacity_draws_nothing(drawer: Drawer, noise_image: UInt8Array) -> None:
    rendered = (
        Canvas.open(noise_image, channel_order=ChannelOrder.RGB, drawer=drawer)
        .draw_segments([[0, 0]], [[60, 40]], LineStyle(opacity=0.0))
        .render()
    )
    np.testing.assert_array_equal(rendered, noise_image)


def test_translucent_call_leaves_untouched_pixels_exact(drawer: Drawer, noise_image: UInt8Array) -> None:
    rendered = (
        Canvas.open(noise_image, channel_order=ChannelOrder.RGB, drawer=drawer)
        .draw_points([[30, 20]], PointStyle(radius=3, opacity=0.4))
        .render()
    )
    np.testing.assert_array_equal(rendered[:12], noise_image[:12])
    np.testing.assert_array_equal(rendered[:, :24], noise_image[:, :24])


def test_layer_blends_calls_together_once(drawer: Drawer) -> None:
    canvas = Canvas.open(blank(40, 40), channel_order=ChannelOrder.RGB, drawer=drawer)
    with canvas.layer(0.5) as layer:
        layer.draw_segments([[5, 20]], [[35, 20]], LineStyle(color=WHITE, thickness=5))
        layer.draw_points([[20, 20]], PointStyle(color=WHITE, radius=4))
        assert int(canvas.render().sum()) == 0
    rendered = canvas.render()
    assert rendered[20, 20, 0] in (127, 128)
    assert rendered[20, 10, 0] == rendered[20, 20, 0]


def test_layer_rejects_invalid_opacity(drawer: Drawer) -> None:
    canvas = Canvas.open(blank(4, 4), channel_order=ChannelOrder.RGB, drawer=drawer)
    with pytest.raises(ValueError, match="opacity"), canvas.layer(1.5):
        pass
