import numpy as np
import pytest
from array_type import UInt8Array
from color.container import RGB_INT, Hex
from conftest import blank
from PIL import Image

from image_drawing import BoxStyle, Canvas, ChannelOrder, Drawer, DrawingBackend, OpenCVDrawer, PillowDrawer, PointStyle

RED = RGB_INT(value=(255, 0, 0))


def test_array_input_returns_new_array_and_keeps_input(drawer: Drawer, noise_image: UInt8Array) -> None:
    original: UInt8Array = noise_image.copy()
    canvas = Canvas.open(noise_image, channel_order=ChannelOrder.RGB, drawer=drawer)
    rendered = canvas.draw_boxes([[5, 5, 30, 30]]).draw_points([[40, 20]]).render()
    assert isinstance(rendered, np.ndarray)
    assert rendered is not noise_image
    assert not np.shares_memory(rendered, noise_image)
    np.testing.assert_array_equal(noise_image, original)
    assert not np.array_equal(rendered, original)


def test_pil_input_returns_new_pil_image_and_keeps_input(drawer: Drawer) -> None:
    image = Image.new("RGB", (32, 24), (10, 20, 30))
    original = np.asarray(image).copy()
    rendered = Canvas.open(image, drawer=drawer).draw_boxes([[2, 2, 20, 20]]).render()
    assert isinstance(rendered, Image.Image)
    assert rendered is not image
    assert rendered.size == (32, 24)
    np.testing.assert_array_equal(np.asarray(image), original)


def test_in_place_array_draws_into_caller_array(drawer: Drawer) -> None:
    image = blank(20, 20)
    rendered = (
        Canvas.open(image, channel_order=ChannelOrder.RGB, drawer=drawer, is_in_place=True)
        .draw_boxes([[2, 2, 10, 10]], BoxStyle(color=RED, thickness=1))
        .render()
    )
    assert rendered is image
    np.testing.assert_array_equal(image[2, 2], [255, 0, 0])


def test_in_place_pil_writes_on_render(drawer: Drawer) -> None:
    image = Image.new("RGB", (20, 20))
    rendered = (
        Canvas.open(image, drawer=drawer, is_in_place=True)
        .draw_boxes([[2, 2, 10, 10]], BoxStyle(color=RED, thickness=1))
        .render()
    )
    assert rendered is image
    assert image.getpixel((2, 2)) == (255, 0, 0)


def test_rendered_image_does_not_change_with_later_drawing(drawer: Drawer) -> None:
    canvas = Canvas.open(blank(20, 20), channel_order=ChannelOrder.RGB, drawer=drawer)
    first = canvas.render()
    canvas.draw_boxes([[0, 0, 19, 19]])
    assert int(first.sum()) == 0
    assert int(canvas.render().sum()) > 0


@pytest.mark.parametrize("channel_order", [ChannelOrder.RGB, ChannelOrder.BGR])
def test_colors_follow_channel_order(drawer: Drawer, channel_order: ChannelOrder) -> None:
    rendered = (
        Canvas.open(blank(10, 10), channel_order=channel_order, drawer=drawer)
        .draw_boxes([[0, 0, 9, 9]], BoxStyle(color=Hex(value="#ff8000"), thickness=1))
        .render()
    )
    expected: list[int] = [255, 128, 0] if channel_order is ChannelOrder.RGB else [0, 128, 255]
    np.testing.assert_array_equal(rendered[0, 0], expected)


def test_per_item_color_arrays_are_rgb_in_bgr_canvas(drawer: Drawer) -> None:
    colors = np.array([[255, 0, 0]], dtype=np.uint8)
    rendered = (
        Canvas.open(blank(10, 10), channel_order=ChannelOrder.BGR, drawer=drawer)
        .draw_boxes([[0, 0, 9, 9]], BoxStyle(thickness=1), colors=colors)
        .render()
    )
    np.testing.assert_array_equal(rendered[0, 0], [0, 0, 255])


def test_drawing_backend_creates_default_drawers() -> None:
    assert DrawingBackend.PILLOW.create_drawer() == PillowDrawer()
    assert DrawingBackend.OPENCV.create_drawer() == OpenCVDrawer()


def test_default_drawer_is_pillow() -> None:
    assert isinstance(Canvas.open(blank(4, 4), channel_order=ChannelOrder.RGB).drawer, PillowDrawer)


def test_canvas_size() -> None:
    canvas = Canvas.open(blank(7, 11), channel_order=ChannelOrder.RGB)
    assert (canvas.width, canvas.height) == (11, 7)


def test_array_requires_channel_order() -> None:
    with pytest.raises(ValueError, match="channel_order is required"):
        Canvas.open(blank(4, 4))  # type: ignore[call-overload]  # pyright: ignore[reportCallIssue, reportArgumentType]


def test_pil_rejects_channel_order() -> None:
    with pytest.raises(ValueError, match="PIL images are RGB"):
        Canvas.open(Image.new("RGB", (4, 4)), channel_order=ChannelOrder.BGR)  # type: ignore[call-overload]  # pyright: ignore[reportCallIssue, reportArgumentType]


def test_pil_rejects_other_modes() -> None:
    with pytest.raises(ValueError, match="mode must be RGB"):
        Canvas.open(Image.new("RGBA", (4, 4)))


def test_array_rejects_wrong_dtype() -> None:
    with pytest.raises(TypeError, match="uint8"):
        Canvas.open(np.zeros((4, 4, 3), dtype=np.float32), channel_order=ChannelOrder.RGB)  # pyright: ignore[reportArgumentType, reportCallIssue]


@pytest.mark.parametrize("shape", [(4, 4), (4, 4, 4), (0, 4, 3)])
def test_array_rejects_wrong_shape(shape: tuple[int, ...]) -> None:
    with pytest.raises(ValueError, match=r"shape \(H, W, 3\)"):
        Canvas.open(np.zeros(shape, dtype=np.uint8), channel_order=ChannelOrder.RGB)


def test_in_place_rejects_non_contiguous_and_read_only_arrays() -> None:
    with pytest.raises(ValueError, match="C-contiguous"):
        Canvas.open(blank(8, 8)[:, ::2], channel_order=ChannelOrder.RGB, is_in_place=True)
    read_only = blank(8, 8)
    read_only.flags.writeable = False
    with pytest.raises(ValueError, match="writable"):
        Canvas.open(read_only, channel_order=ChannelOrder.RGB, is_in_place=True)


def test_non_contiguous_array_is_copied_when_not_in_place(drawer: Drawer) -> None:
    source = np.zeros((10, 20, 3), dtype=np.uint8)
    view = source[:, ::2]
    rendered = (
        Canvas.open(view, channel_order=ChannelOrder.RGB, drawer=drawer)
        .draw_points([[5, 5]], PointStyle(color=RED))
        .render()
    )
    assert int(source.sum()) == 0
    np.testing.assert_array_equal(rendered[5, 5], [255, 0, 0])
