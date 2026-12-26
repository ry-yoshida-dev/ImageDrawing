from dataclasses import dataclass

from color import ColorContainer, ColorType, ReadableTextColor

from ..text import FreeTypeTextRasterizer, TextRasterizer
from .box_label_placement import BoxLabelPlacement
from .default_colors import BLACK, WHITE
from .label_placement import LabelPlacement


@dataclass(frozen=True)
class LabelStyle:
    """
    Appearance of text labels on optional background plates.

    Attributes
    ----------
    rasterizer : TextRasterizer
        Font and text renderer; text looks the same in every backend.
    text_color : ColorContainer[ColorType]
        Text color, used for labels without a text color of their own; alpha is ignored.
    contrast_text_color : color.ReadableTextColor | None
        Chooser of a dark or light text color per plate color by contrast, used instead of ``text_color`` for
        labels without a text color of their own, or None to use ``text_color``.
    text_outline_color : ColorContainer[ColorType]
        Color of the outline around the glyphs.
    text_outline_width : int
        Outline width in pixels; 0 draws none.
    plate_color : ColorContainer[ColorType]
        Plate color, used for labels without a plate color of their own.
    plate_opacity : float
        Weight of the plate in ``[0, 1]``; 0 draws no plate.
    horizontal_padding : int
        Pixels between the text and the left and right plate edges.
    vertical_padding : int
        Pixels between the text and the top and bottom plate edges.
    placement : LabelPlacement
        Position of the plate relative to its anchor point, for ``Canvas.draw_labels``.
    box_placement : BoxLabelPlacement
        Positions of the plate around its box and overlap avoidance, for ``Canvas.draw_box_labels``.

    Raises
    ------
    ValueError
        If a width or padding is negative or ``plate_opacity`` is outside ``[0, 1]``.
    """

    rasterizer: TextRasterizer = FreeTypeTextRasterizer()
    text_color: ColorContainer[ColorType] = WHITE
    text_outline_color: ColorContainer[ColorType] = BLACK
    text_outline_width: int = 0
    plate_color: ColorContainer[ColorType] = BLACK
    plate_opacity: float = 1.0
    horizontal_padding: int = 4
    vertical_padding: int = 2
    placement: LabelPlacement = LabelPlacement()
    box_placement: BoxLabelPlacement = BoxLabelPlacement()
    contrast_text_color: ReadableTextColor | None = None

    def __post_init__(self) -> None:
        if self.text_outline_width < 0 or self.horizontal_padding < 0 or self.vertical_padding < 0:
            raise ValueError(
                "text_outline_width, horizontal_padding and vertical_padding must not be negative. got "
                + f"{self.text_outline_width}, {self.horizontal_padding}, {self.vertical_padding}"
            )
        if not 0.0 <= self.plate_opacity <= 1.0:
            raise ValueError(f"plate_opacity must be in [0, 1]. got {self.plate_opacity}")
