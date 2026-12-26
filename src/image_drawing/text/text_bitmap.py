from dataclasses import dataclass

import numpy as np
from array_type import UInt8Array


@dataclass(frozen=True, eq=False)
class TextBitmap:
    """
    Coverage masks of one line of rasterized text.

    Both masks span the full line height of the font, so labels of one font share one height whatever their
    characters.

    Attributes
    ----------
    fill : UInt8Array
        Coverage of the glyphs in ``[0, 255]``, shape (H, W).
    outline : UInt8Array | None
        Coverage of the glyphs grown by the outline width, shape (H, W), or None when no outline was asked for.

    Raises
    ------
    TypeError
        If a mask is not a ``uint8`` array.
    ValueError
        If a mask is not two-dimensional or the masks differ in shape.
    """

    fill: UInt8Array
    outline: UInt8Array | None = None

    def __post_init__(self) -> None:
        if self.fill.dtype != np.uint8 or (self.outline is not None and self.outline.dtype != np.uint8):
            raise TypeError("text masks must be uint8 arrays.")
        if self.fill.ndim != 2:
            raise ValueError(f"fill must have shape (H, W). got {self.fill.shape}")
        if self.outline is not None and self.outline.shape != self.fill.shape:
            raise ValueError(f"outline must have shape {self.fill.shape}. got {self.outline.shape}")

    @property
    def width(self) -> int:
        """
        Width in pixels.
        """
        return int(self.fill.shape[1])

    @property
    def height(self) -> int:
        """
        Height in pixels.
        """
        return int(self.fill.shape[0])
