from dataclasses import dataclass

from color import ReadableTextColorConfig
from color.container import Hex

from ..styles import LabelPlacement, LabelStyle
from .box_label_placement import BoxLabelPlacementConfig
from .text_rasterizer import TextRasterizerConfig


@dataclass(frozen=True)
class LabelStyleConfig:
    """
    :class:`~image_drawing.LabelStyle` in plain values, for YAML or Hydra configs.

    The defaults build ``LabelStyle()``.

    Attributes
    ----------
    rasterizer : TextRasterizerConfig
        Font and text renderer.
    text_color : str
        Text color as ``#rrggbb``.
    is_text_color_by_contrast : bool
        Whether the text color is chosen per plate by ``contrast_text_color`` instead of ``text_color``.
    contrast_text_color : color.ReadableTextColorConfig
        Dark and light text colors chosen by contrast with each plate.
    text_outline_color : str
        Glyph outline color as ``#rrggbb``.
    text_outline_width : int
        Glyph outline width in pixels; 0 draws none.
    plate_color : str
        Plate color as ``#rrggbb``.
    plate_opacity : float
        Plate weight in ``[0, 1]``; 0 draws no plate.
    horizontal_padding : int
        Pixels between the text and the left and right plate edges.
    vertical_padding : int
        Pixels between the text and the top and bottom plate edges.
    placement : LabelPlacement
        Plate position around anchor points, written as a nested section of enum values, integers and booleans.
    box_placement : BoxLabelPlacementConfig
        Plate positions around boxes and overlap avoidance.
    """

    rasterizer: TextRasterizerConfig = TextRasterizerConfig()
    text_color: str = "#ffffff"
    is_text_color_by_contrast: bool = False
    contrast_text_color: ReadableTextColorConfig = ReadableTextColorConfig()
    text_outline_color: str = "#000000"
    text_outline_width: int = 0
    plate_color: str = "#000000"
    plate_opacity: float = 1.0
    horizontal_padding: int = 4
    vertical_padding: int = 2
    placement: LabelPlacement = LabelPlacement()
    box_placement: BoxLabelPlacementConfig = BoxLabelPlacementConfig()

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
            If a color is not ``#rrggbb``, a position is unknown, or the style rejects a value.
        FileNotFoundError
            If the font file does not exist.
        """
        return LabelStyle(
            rasterizer=self.rasterizer.build(),
            text_color=Hex(value=self.text_color),
            text_outline_color=Hex(value=self.text_outline_color),
            text_outline_width=self.text_outline_width,
            plate_color=Hex(value=self.plate_color),
            plate_opacity=self.plate_opacity,
            horizontal_padding=self.horizontal_padding,
            vertical_padding=self.vertical_padding,
            placement=self.placement,
            box_placement=self.box_placement.build(),
            contrast_text_color=self.contrast_text_color.build() if self.is_text_color_by_contrast else None,
        )
