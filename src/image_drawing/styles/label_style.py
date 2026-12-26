from dataclasses import dataclass

from color import ReadableTextColor

from ..text import FreeTypeTextRasterizer, TextRasterizer
from .box_label_placement import BoxLabelPlacement
from .label_placement import LabelPlacement
from .label_plate_style import LabelPlateStyle
from .label_text_style import LabelTextStyle


@dataclass(frozen=True)
class LabelStyle:
    """
    Appearance of text labels on optional background plates.

    Attributes
    ----------
    rasterizer : TextRasterizer
        Font and text renderer; text looks the same in every backend.
    text : LabelTextStyle
        Text color and glyph outline.
    plate : LabelPlateStyle
        Plate color, opacity and padding around the text.
    placement : LabelPlacement
        Position of the plate relative to its anchor point, for ``Canvas.draw_labels``.
    box_placement : BoxLabelPlacement
        Positions of the plate around its box and overlap avoidance, for ``Canvas.draw_box_labels``.
    contrast_text_color : color.ReadableTextColor | None
        Chooser of a dark or light text color per plate color by contrast, used instead of ``text.color`` for
        labels without a text color of their own, or None to use ``text.color``.
    """

    rasterizer: TextRasterizer = FreeTypeTextRasterizer()
    text: LabelTextStyle = LabelTextStyle()
    plate: LabelPlateStyle = LabelPlateStyle()
    placement: LabelPlacement = LabelPlacement()
    box_placement: BoxLabelPlacement = BoxLabelPlacement()
    contrast_text_color: ReadableTextColor | None = None
