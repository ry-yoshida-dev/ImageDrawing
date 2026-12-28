from enum import Enum

import numpy as np
from array_type import Float64Array


class ReferenceLength(Enum):
    """
    Length that drawing sizes are proportional to, so drawings look alike at every image resolution.

    The image-wide references give everything on an image the same size; the per-box references scale each box's line
    and label with the box, which suits close-ups with few, large objects.
    """

    IMAGE_DIAGONAL = "image_diagonal"
    """Diagonal of the image; independent of orientation and aspect ratio."""
    IMAGE_SHORT_SIDE = "image_short_side"
    """Shorter side of the image."""
    IMAGE_LONG_SIDE = "image_long_side"
    """Longer side of the image."""
    BOX_DIAGONAL = "box_diagonal"
    """Diagonal of each box."""
    BOX_SHORT_SIDE = "box_short_side"
    """Shorter side of each box."""

    @property
    def is_per_box(self) -> bool:
        """
        Whether the length differs between the boxes of an image.
        """
        return self in (ReferenceLength.BOX_DIAGONAL, ReferenceLength.BOX_SHORT_SIDE)

    def of_image(self, width: int, height: int) -> float:
        """
        Compute the reference length of an image.

        Parameters
        ----------
        width : int
            Image width in pixels.
        height : int
            Image height in pixels.

        Returns
        -------
        float
            Length in pixels.

        Raises
        ------
        ValueError
            If the reference is a length of each box.
        """
        match self:
            case ReferenceLength.IMAGE_DIAGONAL:
                return float(np.hypot(width, height))
            case ReferenceLength.IMAGE_SHORT_SIDE:
                return float(min(width, height))
            case ReferenceLength.IMAGE_LONG_SIDE:
                return float(max(width, height))
            case ReferenceLength.BOX_DIAGONAL | ReferenceLength.BOX_SHORT_SIDE:
                raise ValueError(f"{self.value} is a length of each box, not of the image.")

    def of_boxes(self, width: int, height: int, box_widths: Float64Array, box_heights: Float64Array) -> Float64Array:
        """
        Compute the reference length of each box of an image.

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
        Float64Array
            Length per box in pixels, shape (N,); the same for all boxes when the reference is a length of the image.
        """
        match self:
            case ReferenceLength.BOX_DIAGONAL:
                return np.hypot(box_widths, box_heights).astype(np.float64)
            case ReferenceLength.BOX_SHORT_SIDE:
                return np.minimum(box_widths, box_heights).astype(np.float64)
            case ReferenceLength.IMAGE_DIAGONAL | ReferenceLength.IMAGE_SHORT_SIDE | ReferenceLength.IMAGE_LONG_SIDE:
                return np.full(len(box_widths), self.of_image(width, height), dtype=np.float64)
