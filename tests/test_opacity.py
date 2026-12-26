import numpy as np
import pytest
from array_type import BoolArray, UInt8Array
from color.container import RGB_INT
from conftest import blank

from image_drawing import BoxStyle, Canvas, ChannelOrder, Drawer, LineStyle, PointStyle

WHITE = RGB_INT(value=(255, 255, 255))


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


def test_blend_image_with_mask_and_channel_order(drawer: Drawer) -> None:
    overlay: UInt8Array = np.zeros((10, 10, 3), dtype=np.uint8)
    overlay[:, :, 2] = 200
    mask: BoolArray = np.zeros((10, 10), dtype=np.bool_)
    mask[:5] = True
    rendered = (
        Canvas.open(blank(10, 10), channel_order=ChannelOrder.RGB, drawer=drawer)
        .blend_image(overlay, channel_order=ChannelOrder.BGR, opacity=0.5, mask=mask)
        .render()
    )
    np.testing.assert_array_equal(rendered[0, 0], [100, 0, 0])
    np.testing.assert_array_equal(rendered[9, 9], [0, 0, 0])


def test_blend_image_validation(drawer: Drawer) -> None:
    canvas = Canvas.open(blank(10, 10), channel_order=ChannelOrder.RGB, drawer=drawer)
    with pytest.raises(ValueError, match="overlay must have shape"):
        canvas.blend_image(blank(5, 5), channel_order=ChannelOrder.RGB, opacity=0.5)
    with pytest.raises(ValueError, match="opacity"):
        canvas.blend_image(blank(10, 10), channel_order=ChannelOrder.RGB, opacity=2.0)
    with pytest.raises(TypeError, match="mask must be boolean"):
        canvas.blend_image(blank(10, 10), channel_order=ChannelOrder.RGB, opacity=0.5, mask=np.ones((10, 10)))
