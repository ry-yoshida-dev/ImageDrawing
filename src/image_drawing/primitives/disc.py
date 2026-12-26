from dataclasses import dataclass

import numpy as np
from array_type import Float64Array, UInt8Array

from ..raster import PixelRegion


@dataclass(frozen=True, eq=False)
class DiscPrimitive:
    """
    Filled discs; a disc of radius ``r`` covers the pixels whose centers lie within ``r`` of its center.

    Attributes
    ----------
    centers : Float64Array
        Centers in pixel coordinates, shape (N, 2) as (x, y).
    radii : Float64Array
        Non-negative radii in pixels, shape (N,).
    colors : UInt8Array
        Colors in the channel order of the target, shape (N, 3).

    Raises
    ------
    ValueError
        If the shapes disagree.
    """

    centers: Float64Array
    radii: Float64Array
    colors: UInt8Array

    def __post_init__(self) -> None:
        count: int = self.centers.shape[0]
        if self.centers.shape != (count, 2) or self.radii.shape != (count,) or self.colors.shape != (count, 3):
            raise ValueError(
                f"centers, radii and colors must have shapes (N, 2), (N,), (N, 3). got {self.centers.shape}, "
                + f"{self.radii.shape}, {self.colors.shape}"
            )

    def region(self) -> PixelRegion | None:
        """
        Pixels the discs may touch.

        Returns
        -------
        PixelRegion | None
            The region, or None when there is no disc.
        """
        if self.centers.shape[0] == 0:
            return None
        reach: Float64Array = self.radii[:, np.newaxis] + 0.5
        lower: Float64Array = (self.centers - reach).min(axis=0)
        upper: Float64Array = (self.centers + reach).max(axis=0)
        return PixelRegion.from_bounds(float(lower[0]), float(lower[1]), float(upper[0]), float(upper[1]))
