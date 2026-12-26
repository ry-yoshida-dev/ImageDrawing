from pathlib import Path

import numpy as np
import pytest
from array_type import Float64Array, Int64Array, UInt8Array
from color.container import Hex
from conftest import blank

from image_drawing import (
    BoxAnchor,
    Canvas,
    ChannelOrder,
    Drawer,
    FreeTypeTextRasterizer,
    HersheyFontFace,
    HersheyTextRasterizer,
    HorizontalAlignment,
    LabelPlacement,
    LabelPlateStyle,
    LabelStyle,
    LabelTextStyle,
    OpenCVDrawer,
    PillowDrawer,
    VerticalAlignment,
)
from image_drawing.layout import LabelLayout

NAN = float("nan")
RED = Hex(value="#ff0000")


def _plates(anchors: list[list[float]], placement: LabelPlacement, size: tuple[int, int] = (20, 10)) -> list[list[int]]:
    sizes: Int64Array = np.tile(np.array(size, dtype=np.int64), (len(anchors), 1))
    points: Float64Array = np.array(anchors, dtype=np.float64)
    plates: list[list[int]] = LabelLayout.plates(sizes, points, placement, width=100, height=50).tolist()
    return plates


def test_default_placement_puts_plate_above_right() -> None:
    assert _plates([[30, 30]], LabelPlacement()) == [[30, 21, 49, 30]]


def test_plate_flips_below_at_top_border() -> None:
    assert _plates([[30, 4]], LabelPlacement()) == [[30, 4, 49, 13]]


def test_plate_flips_left_at_right_border() -> None:
    assert _plates([[95, 30]], LabelPlacement()) == [[76, 21, 95, 30]]


def test_plate_is_clamped_when_flipping_does_not_fit() -> None:
    assert _plates([[30, 30]], LabelPlacement(), size=(20, 40)) == [[30, 0, 49, 39]]


def test_plate_without_flipping_is_clamped() -> None:
    assert _plates([[30, 4]], LabelPlacement(is_flipped_to_fit=False)) == [[30, 0, 49, 9]]


def test_plate_without_clamping_may_leave_image() -> None:
    placement = LabelPlacement(is_flipped_to_fit=False, is_clamped=False)
    assert _plates([[-5, 4]], placement) == [[-5, -5, 14, 4]]


def test_plate_larger_than_image_keeps_top_left_inside() -> None:
    assert _plates([[50, 25]], LabelPlacement(), size=(150, 80)) == [[0, 0, 149, 79]]


@pytest.mark.parametrize(
    ("horizontal", "vertical", "expected"),
    [
        (HorizontalAlignment.CENTER, VerticalAlignment.MIDDLE, [20, 25, 39, 34]),
        (HorizontalAlignment.RIGHT, VerticalAlignment.TOP, [9, 32, 28, 41]),
        (HorizontalAlignment.LEFT, VerticalAlignment.BOTTOM, [32, 19, 51, 28]),
    ],
)
def test_alignments_and_margin(
    horizontal: HorizontalAlignment, vertical: VerticalAlignment, expected: list[int]
) -> None:
    placement = LabelPlacement(horizontal=horizontal, vertical=vertical, margin=2)
    assert _plates([[30, 30]], placement) == [expected]


def test_box_anchor_points() -> None:
    boxes = [[10, 20, 30, 60]]
    assert BoxAnchor.TOP_LEFT.points(boxes).tolist() == [[10, 20]]
    assert BoxAnchor.CENTER.points(boxes).tolist() == [[20, 40]]
    assert BoxAnchor.BOTTOM_RIGHT.points(boxes).tolist() == [[30, 60]]
    with pytest.raises(ValueError, match=r"shape \(N, 4\)"):
        BoxAnchor.TOP_LEFT.points([[1, 2]])


def test_labels_are_identical_across_backends() -> None:
    style = LabelStyle(text=LabelTextStyle(outline_width=1), plate=LabelPlateStyle(opacity=0.7))
    images: list[UInt8Array] = [
        Canvas.open(np.full((60, 120, 3), 90, dtype=np.uint8), channel_order=ChannelOrder.RGB, drawer=drawer)
        .draw_labels(["person 0.92", "café"], [[5, 30], [118, 2]], style, plate_colors=[RED, RED])
        .render()
        for drawer in (PillowDrawer(), OpenCVDrawer())
    ]
    np.testing.assert_array_equal(images[0], images[1])


def test_label_plate_is_drawn_inside_image_at_borders(drawer: Drawer) -> None:
    rendered = (
        Canvas.open(blank(40, 60), channel_order=ChannelOrder.RGB, drawer=drawer)
        .draw_labels(["ABC"], [[59, 0]], LabelStyle(plate=LabelPlateStyle(color=RED)))
        .render()
    )
    is_plate = np.all(rendered == [255, 0, 0], axis=2) | (rendered[:, :, 0] == 255)
    rows, columns = np.nonzero(is_plate)
    assert columns.max() == 59
    assert rows.min() == 0
    assert rendered[0, 59, 0] == 255


def test_label_text_has_text_color_and_plate_size(drawer: Drawer) -> None:
    style = LabelStyle(
        rasterizer=FreeTypeTextRasterizer(size=12),
        plate=LabelPlateStyle(color=RED, horizontal_padding=3, vertical_padding=1),
    )
    bitmap = style.rasterizer.rasterize("Hi")
    rendered = (
        Canvas.open(blank(40, 60), channel_order=ChannelOrder.RGB, drawer=drawer)
        .draw_labels(["Hi"], [[10, 30]], style)
        .render()
    )
    rows, columns = np.nonzero(rendered[:, :, 0] == 255)
    assert columns.max() - columns.min() + 1 == bitmap.width + 6
    assert rows.max() - rows.min() + 1 == bitmap.height + 2
    assert rows.max() == 30
    assert int(rendered[:, :, 1].max()) > 200


def test_empty_texts_and_nan_anchors_are_skipped(drawer: Drawer) -> None:
    rendered = (
        Canvas.open(blank(20, 20), channel_order=ChannelOrder.RGB, drawer=drawer)
        .draw_labels(["", "x"], [[5.0, 5.0], [NAN, 5.0]])
        .render()
    )
    assert int(rendered.sum()) == 0


def test_label_counts_must_match(drawer: Drawer) -> None:
    with pytest.raises(ValueError, match="same length"):
        Canvas.open(blank(), channel_order=ChannelOrder.RGB, drawer=drawer).draw_labels(["a", "b"], [[1, 1]])


def test_multiline_text_is_rejected() -> None:
    with pytest.raises(ValueError, match="single line"):
        FreeTypeTextRasterizer().rasterize("a\nb")
    with pytest.raises(ValueError, match="empty"):
        FreeTypeTextRasterizer().rasterize("")
    with pytest.raises(ValueError, match="outline_width"):
        FreeTypeTextRasterizer().rasterize("a", outline_width=-1)


def test_freetype_bitmaps_share_line_height() -> None:
    rasterizer = FreeTypeTextRasterizer(size=20)
    assert rasterizer.rasterize("ace").height == rasterizer.rasterize("Agjy").height
    outlined = rasterizer.rasterize("Agjy", outline_width=2)
    assert outlined.outline is not None
    assert outlined.height == rasterizer.rasterize("Agjy").height + 4
    assert int(outlined.outline.astype(np.int64).sum()) > int(outlined.fill.astype(np.int64).sum())


def test_freetype_renders_non_ascii_latin_with_default_font() -> None:
    bitmap = FreeTypeTextRasterizer(size=20).rasterize("é")
    assert int(bitmap.fill.max()) == 255


def test_freetype_rejects_missing_font_file() -> None:
    with pytest.raises(FileNotFoundError):
        FreeTypeTextRasterizer(font_path=Path("/nonexistent/font.ttf"))


def test_hershey_bitmaps_share_line_height() -> None:
    rasterizer = HersheyTextRasterizer(height=14, face=HersheyFontFace.DUPLEX)
    assert rasterizer.rasterize("ace").height == rasterizer.rasterize("Agjy").height
    assert int(rasterizer.rasterize("A").fill.max()) == 255


def test_hershey_rejects_non_ascii_without_fallback() -> None:
    with pytest.raises(ValueError, match="ASCII only"):
        HersheyTextRasterizer().rasterize("人物")


def test_hershey_hands_non_ascii_to_fallback() -> None:
    fallback = FreeTypeTextRasterizer(size=14)
    rasterizer = HersheyTextRasterizer(non_ascii_fallback=fallback)
    np.testing.assert_array_equal(rasterizer.rasterize("café").fill, fallback.rasterize("café").fill)


@pytest.mark.parametrize(
    "font_path",
    [
        "/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
    ],
)
def test_japanese_text_with_cjk_font(font_path: str) -> None:
    path = Path(font_path)
    if not path.is_file():
        pytest.skip(f"{font_path} is not installed")
    rasterizer = FreeTypeTextRasterizer(size=20, font_path=path)
    default_font = FreeTypeTextRasterizer(size=20)
    bitmap = rasterizer.rasterize("人物")
    assert int(bitmap.fill.max()) == 255
    assert not np.array_equal(bitmap.fill, default_font.rasterize("人物").fill)
