from dataclasses import dataclass

import numpy as np
from array_type import Float64Array, UInt8Array

from ..raster import PixelRegion


@dataclass(frozen=True, eq=False)
class PolygonPrimitive:
    """
    Filled simple polygons; a polygon covers the pixels whose centers lie inside it or on its boundary.

    Attributes
    ----------
    vertices : tuple[Float64Array, ...]
        Vertices of each polygon in pixel coordinates, each of shape (K, 2) with K >= 3.
    colors : UInt8Array
        Colors in the channel order of the target, shape (N, 3).

    Raises
    ------
    ValueError
        If the shapes disagree or a polygon has fewer than three vertices.
    """

    vertices: tuple[Float64Array, ...]
    colors: UInt8Array

    def __post_init__(self) -> None:
        count: int = len(self.vertices)
        if self.colors.shape != (count, 3):
            raise ValueError(f"colors must have shape ({count}, 3). got {self.colors.shape}")
        if any(polygon.ndim != 2 or polygon.shape[1] != 2 or polygon.shape[0] < 3 for polygon in self.vertices):
            raise ValueError("every polygon must have shape (K, 2) with K >= 3.")

    def region(self) -> PixelRegion | None:
        """
        Pixels the polygons may touch.

        Returns
        -------
        PixelRegion | None
            The region, or None when there is no polygon.
        """
        if not self.vertices:
            return None
        stacked: Float64Array = np.concatenate(self.vertices, axis=0)
        lower: Float64Array = stacked.min(axis=0) - 0.5
        upper: Float64Array = stacked.max(axis=0) + 0.5
        return PixelRegion.from_bounds(float(lower[0]), float(lower[1]), float(upper[0]), float(upper[1]))
