from dataclasses import dataclass

from color import ReadableTextColor

from ..text import TextRasterizerConfig
from .box_label_placement import BoxLabelPlacement
from .label_placement import LabelPlacement
from .label_plate_style import LabelPlateStyle
from .label_style import LabelStyle
from .label_text_style import LabelTextStyle


@dataclass(frozen=True)
class LabelStyleConfig:
    """
    ``LabelStyle`` for YAML or Hydra configs; the defaults build ``LabelStyle()``.

    The text, plate, placement and contrast text color sections are the runtime dataclasses themselves; only the
    rasterizer, which is chosen among implementations, is converted. Because an optional nested section cannot be
    written in YAML, ``is_text_color_by_contrast`` switches ``contrast_text_color`` on.

    Attributes
    ----------
    rasterizer : TextRasterizerConfig
        Font and text renderer.
    text : LabelTextStyle
        Text color and glyph outline, written as a nested section.
    plate : LabelPlateStyle
        Plate color, opacity and padding, written as a nested section.
    placement : LabelPlacement
        Plate position around anchor points, written as a nested section of enum values, integers and booleans.
    box_placement : BoxLabelPlacement
        Plate positions around boxes and overlap avoidance, written as a nested section with a rank per position.
    is_text_color_by_contrast : bool
        Whether the text color is chosen per plate by ``contrast_text_color`` instead of ``text.color``.
    contrast_text_color : color.ReadableTextColor
        Dark and light text colors chosen by contrast with each plate, written as a nested section whose colors are
        ``{value: '#rrggbb'}``.
    """

    rasterizer: TextRasterizerConfig = TextRasterizerConfig()
    text: LabelTextStyle = LabelTextStyle()
    plate: LabelPlateStyle = LabelPlateStyle()
    placement: LabelPlacement = LabelPlacement()
    box_placement: BoxLabelPlacement = BoxLabelPlacement()
    is_text_color_by_contrast: bool = False
    contrast_text_color: ReadableTextColor = ReadableTextColor()

    def build(self) -> LabelStyle:
        """
        Create the style.

        Returns
        -------
        LabelStyle
            The style.

        Raises
        ------
        ValueError
            If a rasterizer value is out of range.
        FileNotFoundError
            If the font file does not exist.
        """
        return LabelStyle(
            rasterizer=self.rasterizer.build(),
            text=self.text,
            plate=self.plate,
            placement=self.placement,
            box_placement=self.box_placement,
            contrast_text_color=self.contrast_text_color if self.is_text_color_by_contrast else None,
        )
