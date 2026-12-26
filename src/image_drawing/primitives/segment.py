from dataclasses import dataclass

import numpy as np
from array_type import Float64Array, Int64Array, UInt8Array

from ..raster import PixelRegion


@dataclass(frozen=True, eq=False)
class SegmentPrimitive:
    """
    Line segments with round caps; the stroke of width ``thickness`` is centered on the segment.

    Attributes
    ----------
    starts : Float64Array
        First endpoints in pixel coordinates, shape (N, 2) as (x, y).
    ends : Float64Array
        Second endpoints in pixel coordinates, shape (N, 2) as (x, y).
    thicknesses : Int64Array
        Positive stroke widths in pixels, shape (N,).
    colors : UInt8Array
        Colors in the channel order of the target, shape (N, 3).

    Raises
    ------
    ValueError
        If the shapes disagree.
    """

    starts: Float64Array
    ends: Float64Array
    thicknesses: Int64Array
    colors: UInt8Array

    def __post_init__(self) -> None:
        count: int = self.starts.shape[0]
        if (
            self.starts.shape != (count, 2)
            or self.ends.shape != (count, 2)
            or self.thicknesses.shape != (count,)
            or self.colors.shape != (count, 3)
        ):
            raise ValueError(
                "starts, ends, thicknesses and colors must have shapes (N, 2), (N, 2), (N,), (N, 3). got "
                + f"{self.starts.shape}, {self.ends.shape}, {self.thicknesses.shape}, {self.colors.shape}"
            )

    def item_regions(self) -> Int64Array:
        """
        Pixels each segment may touch, including its anti-aliased fringe.

        Returns
        -------
        Int64Array
            Regions as (x_start, y_start, x_stop, y_stop) rows, shape (N, 4).
        """
        reach: Float64Array = (self.thicknesses / 2.0)[:, np.newaxis]
        return PixelRegion.bounds_array(
            np.minimum(self.starts, self.ends) - reach, np.maximum(self.starts, self.ends) + reach
        )

    def region(self) -> PixelRegion | None:
        """
        Pixels the segments may touch together.

        Returns
        -------
        PixelRegion | None
            The region enclosing :meth:`item_regions`, or None when there is no segment.
        """
        return PixelRegion.enclosing(self.item_regions())
