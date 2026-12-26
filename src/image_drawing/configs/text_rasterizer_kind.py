from enum import Enum


class TextRasterizerKind(Enum):
    """
    Text rasterizer a :class:`TextRasterizerConfig` builds.
    """

    FREETYPE = "freetype"
    """``FreeTypeTextRasterizer``: any script the font covers."""
    HERSHEY = "hershey"
    """``HersheyTextRasterizer``: OpenCV's ASCII stroke fonts."""
