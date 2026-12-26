from dataclasses import dataclass
from pathlib import Path

from .text_rasterizer import TextRasterizer
from .text_rasterizer_kind import TextRasterizerKind
from .text_rasterizers import FreeTypeTextRasterizer, HersheyTextRasterizer


@dataclass(frozen=True)
class TextRasterizerConfig:
    """
    Text rasterizer in plain values, for YAML or Hydra configs; the defaults build ``FreeTypeTextRasterizer()``.

    Attributes
    ----------
    kind : TextRasterizerKind
        Rasterizer to build, written by value, such as ``"hershey"``.
    size : int
        FreeType font size (em height) in pixels.
    font_path : str | None
        FreeType font file, or None for Pillow's bundled font.
    font_index : int
        Face to load from a font collection such as a ``.ttc`` file.
    hershey : HersheyTextRasterizer
        Hershey height, face and stroke thickness, written as a nested section.
    is_freetype_fallback : bool
        Whether the Hershey rasterizer hands non-ASCII text to the FreeType rasterizer configured here instead of
        rejecting it.
    """

    kind: TextRasterizerKind = TextRasterizerKind.FREETYPE
    size: int = 16
    font_path: str | None = None
    font_index: int = 0
    hershey: HersheyTextRasterizer = HersheyTextRasterizer()
    is_freetype_fallback: bool = False

    def build(self) -> TextRasterizer:
        """
        Create the rasterizer.

        Returns
        -------
        TextRasterizer
            The FreeType or Hershey rasterizer.

        Raises
        ------
        ValueError
            If a size or index is out of range.
        FileNotFoundError
            If ``font_path`` does not exist.
        """
        freetype: FreeTypeTextRasterizer = FreeTypeTextRasterizer(
            size=self.size,
            font_path=None if self.font_path is None else Path(self.font_path),
            font_index=self.font_index,
        )
        match self.kind:
            case TextRasterizerKind.FREETYPE:
                return freetype
            case TextRasterizerKind.HERSHEY:
                return HersheyTextRasterizer(
                    height=self.hershey.height,
                    face=self.hershey.face,
                    thickness=self.hershey.thickness,
                    non_ascii_fallback=freetype if self.is_freetype_fallback else None,
                )
