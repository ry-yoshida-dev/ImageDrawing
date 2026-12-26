from dataclasses import dataclass

from color import ColorContainer, ColorType

from ..text import FreeTypeTextRasterizer, TextRasterizer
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
        Position of the plate relative to its anchor.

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

    def __post_init__(self) -> None:
        if self.text_outline_width < 0 or self.horizontal_padding < 0 or self.vertical_padding < 0:
            raise ValueError(
                "text_outline_width, horizontal_padding and vertical_padding must not be negative. got "
                + f"{self.text_outline_width}, {self.horizontal_padding}, {self.vertical_padding}"
            )
        if not 0.0 <= self.plate_opacity <= 1.0:
            raise ValueError(f"plate_opacity must be in [0, 1]. got {self.plate_opacity}")
