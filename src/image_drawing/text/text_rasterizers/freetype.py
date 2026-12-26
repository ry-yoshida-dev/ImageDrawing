import math
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import override

import numpy as np
from array_type import UInt8Array
from PIL import Image, ImageDraw, ImageFont

from ..text_bitmap import TextBitmap
from ..text_rasterizer import TextRasterizer


@dataclass(frozen=True)
class FreeTypeTextRasterizer(TextRasterizer):
    """
    Anti-aliased text from a TrueType or OpenType font, rendered by Pillow's FreeType binding.

    Without ``font_path`` it uses the scalable font bundled with Pillow, which covers Latin, Greek and Cyrillic
    but not CJK; for Japanese or other scripts pass a font that covers them, such as Noto Sans CJK. Fonts are loaded
    once per rasterizer.

    Attributes
    ----------
    size : int
        Font size (em height) in pixels.
    font_path : pathlib.Path | None
        Font file, or None for Pillow's bundled font.
    font_index : int
        Face to load from a font collection such as a ``.ttc`` file.

    Raises
    ------
    ValueError
        If ``size`` is not positive or ``font_index`` is negative.
    FileNotFoundError
        If ``font_path`` does not exist.
    """

    size: int = 16
    font_path: Path | None = None
    font_index: int = 0

    def __post_init__(self) -> None:
        if self.size < 1:
            raise ValueError(f"size must be positive. got {self.size}")
        if self.font_index < 0:
            raise ValueError(f"font_index must not be negative. got {self.font_index}")
        if self.font_path is not None and not self.font_path.is_file():
            raise FileNotFoundError(f"font file not found: {self.font_path}")

    @property
    @override
    def nominal_size(self) -> int:
        """
        The font size (em height) in pixels.
        """
        return self.size

    @override
    def _resized(self, size: int) -> "FreeTypeTextRasterizer":
        return FreeTypeTextRasterizer(size=size, font_path=self.font_path, font_index=self.font_index)

    @cached_property
    def font(self) -> ImageFont.FreeTypeFont:
        """
        The loaded font.

        Raises
        ------
        OSError
            If the font file cannot be read or Pillow was built without FreeType.
        """
        if self.font_path is not None:
            return ImageFont.truetype(self.font_path, size=self.size, index=self.font_index)
        font: ImageFont.FreeTypeFont | ImageFont.ImageFont = ImageFont.load_default(size=self.size)
        if not isinstance(font, ImageFont.FreeTypeFont):
            raise OSError("Pillow was built without FreeType, so no scalable default font is available.")
        return font

    @override
    def _rasterize(self, text: str, outline_width: int) -> TextBitmap:
        font: ImageFont.FreeTypeFont = self.font
        ascent, descent = font.getmetrics()
        left, top, right, bottom = font.getbbox(text, anchor="la", stroke_width=outline_width)
        x_min: int = min(math.floor(left), -outline_width)
        y_min: int = min(math.floor(top), -outline_width)
        x_max: int = max(math.ceil(right), math.ceil(font.getlength(text)) + outline_width)
        y_max: int = max(math.ceil(bottom), ascent + descent + outline_width)
        size: tuple[int, int] = (x_max - x_min, y_max - y_min)
        origin: tuple[int, int] = (-x_min, -y_min)
        fill: Image.Image = Image.new("L", size, 0)
        ImageDraw.Draw(fill).text(origin, text, fill=255, font=font, anchor="la")
        if outline_width == 0:
            return TextBitmap(fill=np.asarray(fill, dtype=np.uint8).copy())
        outline: Image.Image = Image.new("L", size, 0)
        ImageDraw.Draw(outline).text(
            origin, text, fill=255, font=font, anchor="la", stroke_width=outline_width, stroke_fill=255
        )
        fill_pixels: UInt8Array = np.asarray(fill, dtype=np.uint8).copy()
        outline_pixels: UInt8Array = np.asarray(outline, dtype=np.uint8).copy()
        return TextBitmap(fill=fill_pixels, outline=outline_pixels)
