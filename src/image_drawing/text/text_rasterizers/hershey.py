from dataclasses import dataclass
from functools import cached_property
from typing import override

import cv2
import numpy as np
from array_type import UInt8Array

from ..hershey_font_face import HersheyFontFace
from ..text_bitmap import TextBitmap
from ..text_rasterizer import TextRasterizer

_LINE_REFERENCE: str = "Agjpqy|"
"""Characters reaching the full ascent and descent, used to give every label of one font the same height."""


@dataclass(frozen=True)
class HersheyTextRasterizer(TextRasterizer):
    """
    Text drawn with OpenCV's Hershey stroke fonts; fast, but limited to ASCII.

    Hershey fonts have no glyphs outside ASCII, and OpenCV would draw ``?`` in their place. Text with other
    characters is therefore handed to ``non_ascii_fallback``, or rejected when it is None, instead of being drawn
    wrongly.

    Attributes
    ----------
    height : int
        Height in pixels of capital letters.
    face : HersheyFontFace
        Font face.
    thickness : int
        Stroke width of the glyphs in pixels.
    non_ascii_fallback : TextRasterizer | None
        Rasterizer for text that is not pure ASCII, such as a ``FreeTypeTextRasterizer`` with a CJK font, or None
        to reject such text.

    Raises
    ------
    ValueError
        If ``height`` or ``thickness`` is not positive.
    """

    height: int = 12
    face: HersheyFontFace = HersheyFontFace.SIMPLEX
    thickness: int = 1
    non_ascii_fallback: TextRasterizer | None = None

    def __post_init__(self) -> None:
        if self.height < 1:
            raise ValueError(f"height must be positive. got {self.height}")
        if self.thickness < 1:
            raise ValueError(f"thickness must be positive. got {self.thickness}")

    @property
    @override
    def nominal_size(self) -> int:
        """
        The height in pixels of capital letters.
        """
        return self.height

    @override
    def _resized(self, size: int) -> "HersheyTextRasterizer":
        # The fallback keeps its size relative to the Hershey text, so mixed-script labels stay balanced.
        fallback: TextRasterizer | None = (
            None
            if self.non_ascii_fallback is None
            else self.non_ascii_fallback.resized(
                max(round(self.non_ascii_fallback.nominal_size * size / self.height), 1)
            )
        )
        return HersheyTextRasterizer(height=size, face=self.face, thickness=self.thickness, non_ascii_fallback=fallback)

    @cached_property
    def font_scale(self) -> float:
        """
        OpenCV font scale giving capital letters :attr:`height` pixels.
        """
        return float(cv2.getFontScaleFromHeight(self.face.flag, self.height, self.thickness))

    @override
    def _rasterize(self, text: str, outline_width: int) -> TextBitmap:
        if not text.isascii():
            if self.non_ascii_fallback is None:
                raise ValueError(
                    f"Hershey fonts cover ASCII only. got {text!r}; set non_ascii_fallback or use "
                    + "FreeTypeTextRasterizer."
                )
            return self.non_ascii_fallback.rasterize(text, outline_width)
        (width, _), _ = cv2.getTextSize(text, self.face.flag, self.font_scale, self.thickness)
        (_, ascent), descent = cv2.getTextSize(_LINE_REFERENCE, self.face.flag, self.font_scale, self.thickness)
        padding: int = self.thickness + outline_width
        shape: tuple[int, int] = (ascent + descent + 2 * padding, width + 2 * padding)
        origin: tuple[int, int] = (padding, padding + ascent)
        fill: UInt8Array = np.zeros(shape, dtype=np.uint8)
        cv2.putText(fill, text, origin, self.face.flag, self.font_scale, 255, self.thickness, cv2.LINE_AA)
        if outline_width == 0:
            return TextBitmap(fill=fill)
        outline: UInt8Array = np.zeros(shape, dtype=np.uint8)
        cv2.putText(
            outline, text, origin, self.face.flag, self.font_scale, 255, self.thickness + 2 * outline_width, cv2.LINE_AA
        )
        return TextBitmap(fill=fill, outline=outline)
