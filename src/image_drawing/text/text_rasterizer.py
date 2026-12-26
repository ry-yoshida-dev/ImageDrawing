from abc import ABC, abstractmethod

from .text_bitmap import TextBitmap


class TextRasterizer(ABC):
    """
    Turns one line of text into coverage masks that any backend composites the same way.
    """

    def rasterize(self, text: str, outline_width: int = 0) -> TextBitmap:
        """
        Rasterize one line of text.

        Parameters
        ----------
        text : str
            Non-empty text without line breaks.
        outline_width : int, optional
            Width in pixels of the outline around the glyphs; 0 draws none.

        Returns
        -------
        TextBitmap
            Masks of the text, with ``outline`` set when ``outline_width`` is positive.

        Raises
        ------
        ValueError
            If ``text`` is empty or holds a line break, or ``outline_width`` is negative.
        """
        if not text:
            raise ValueError("text must not be empty.")
        if "\n" in text or "\r" in text:
            raise ValueError(f"text must be a single line. got {text!r}")
        if outline_width < 0:
            raise ValueError(f"outline_width must not be negative. got {outline_width}")
        return self._rasterize(text, outline_width)

    @abstractmethod
    def _rasterize(self, text: str, outline_width: int) -> TextBitmap:
        """
        Rasterize validated text.

        Parameters
        ----------
        text : str
            Non-empty single-line text.
        outline_width : int
            Non-negative outline width in pixels.

        Returns
        -------
        TextBitmap
            Masks of the text.
        """
