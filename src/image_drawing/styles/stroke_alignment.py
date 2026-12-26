from enum import Enum

import numpy as np
import numpy.typing as npt
from array_type import Int64Array


class StrokeAlignment(Enum):
    """
    Side of a box edge its outline is drawn on.
    """

    CENTER = "center"
    """Centered on the edge; an even thickness puts the extra pixel outside."""
    INSIDE = "inside"
    """Within the box, so the outline never leaves the box."""
    OUTSIDE = "outside"
    """Around the box, so the outline never hides the boxed pixels."""

    def outward(self, thicknesses: npt.ArrayLike) -> Int64Array:
        """
        Pixels an outline of each thickness reaches beyond the box edges.

        Parameters
        ----------
        thicknesses : numpy.typing.ArrayLike
            Non-negative integer outline widths in pixels, of any shape.

        Returns
        -------
        Int64Array
            Outward extent of each outline, of the shape of ``thicknesses``.

        Raises
        ------
        TypeError
            If the thicknesses are not integers.
        ValueError
            If a thickness is negative.
        """
        values: npt.NDArray[np.generic] = np.asarray(thicknesses)
        if values.size > 0 and not np.issubdtype(values.dtype, np.integer):
            raise TypeError(f"thicknesses must be integers. got {values.dtype}")
        widths: Int64Array = values.astype(np.int64)
        if bool((widths < 0).any()):
            raise ValueError("thicknesses must not be negative.")
        match self:
            case StrokeAlignment.CENTER:
                return (widths // 2).astype(np.int64)
            case StrokeAlignment.INSIDE:
                return np.zeros_like(widths)
            case StrokeAlignment.OUTSIDE:
                return widths
