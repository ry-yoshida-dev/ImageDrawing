from dataclasses import dataclass

import numpy as np
from array_type import Float64Array, Int64Array

from .reference_length import ReferenceLength


@dataclass(frozen=True)
class ScaledLength:
    """
    Drawing size in pixels given as a ratio of a reference length, clamped to a legible range.

    Attributes
    ----------
    ratio : float
        Size as a fraction of the reference length.
    minimum : int
        Smallest size in pixels, keeping drawings legible on small images.
    maximum : int | None
        Largest size in pixels, or None for no upper bound.
    reference : ReferenceLength
        Length the ratio applies to.

    Raises
    ------
    ValueError
        If ``ratio`` or ``minimum`` is negative or ``maximum`` is below ``minimum``.
    """

    ratio: float
    minimum: int = 0
    maximum: int | None = None
    reference: ReferenceLength = ReferenceLength.IMAGE_DIAGONAL

    def __post_init__(self) -> None:
        if self.ratio < 0.0 or self.minimum < 0:
            raise ValueError(f"ratio and minimum must not be negative. got {self.ratio}, {self.minimum}")
        if self.maximum is not None and self.maximum < self.minimum:
            raise ValueError(f"maximum must not be below minimum. got {self.maximum} < {self.minimum}")

    def image_pixels(self, width: int, height: int) -> int:
        """
        Compute the one size used all over an image.

        Parameters
        ----------
        width : int
            Image width in pixels.
        height : int
            Image height in pixels.

        Returns
        -------
        int
            ``ratio * reference`` rounded half up and clamped to ``[minimum, maximum]``.

        Raises
        ------
        ValueError
            If ``reference`` is a length of each box.
        """
        return int(self._pixels(np.array([self.reference.of_image(width, height)], dtype=np.float64))[0])

    def box_pixels(self, width: int, height: int, box_widths: Float64Array, box_heights: Float64Array) -> Int64Array:
        """
        Compute the size for each box of an image.

        Parameters
        ----------
        width : int
            Image width in pixels.
        height : int
            Image height in pixels.
        box_widths : Float64Array
            Width of each box in pixels, shape (N,).
        box_heights : Float64Array
            Height of each box in pixels, shape (N,).

        Returns
        -------
        Int64Array
            ``ratio * reference`` rounded half up and clamped to ``[minimum, maximum]``, shape (N,).
        """
        return self._pixels(self.reference.of_boxes(width, height, box_widths, box_heights))

    def _pixels(self, references: Float64Array) -> Int64Array:
        sizes: Float64Array = np.floor(self.ratio * references + 0.5)
        upper: float = np.inf if self.maximum is None else float(self.maximum)
        return np.clip(sizes, float(self.minimum), upper).astype(np.int64)
