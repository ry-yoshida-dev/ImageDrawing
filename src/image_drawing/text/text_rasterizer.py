from __future__ import annotations

from abc import ABC, abstractmethod
from functools import lru_cache

from .text_bitmap import TextBitmap


class TextRasterizer(ABC):
    """
    Turns one line of text into coverage masks that any backend composites the same way.

    A rasterizer is a font at one size; :meth:`resized` gives the same font at other sizes, so labels of mixed sizes
    share one font specification.
    """

    @property
    @abstractmethod
    def nominal_size(self) -> int:
        """
        Size of the text in pixels as :meth:`resized` takes it, such as the em height of a FreeType font.
        """

    # Rasterizers are immutable and hashable, and keeping the resized ones with their fonts loaded is the point.
    @lru_cache(maxsize=256)
    def resized(self, size: int) -> TextRasterizer:
        """
        Return the same font at another size, created once per rasterizer and size and reused, fonts included.

        Parameters
        ----------
        size : int
            Positive size in pixels, measured as :attr:`nominal_size`.

        Returns
        -------
        TextRasterizer
            This rasterizer when ``size`` is its own, otherwise one of the same kind and settings at ``size``.

        Raises
        ------
        ValueError
            If ``size`` is not positive.
        """
        if size < 1:
            raise ValueError(f"size must be positive. got {size}")
        if size == self.nominal_size:
            return self
        return self._resized(size)

    @abstractmethod
    def _resized(self, size: int) -> TextRasterizer:
        """
        Create the same font at another validated size.

        Parameters
        ----------
        size : int
            Positive size in pixels, different from :attr:`nominal_size`.

        Returns
        -------
        TextRasterizer
            The rasterizer at ``size``.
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
