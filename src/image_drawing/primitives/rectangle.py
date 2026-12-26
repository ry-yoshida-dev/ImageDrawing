from dataclasses import dataclass

import numpy as np
from array_type import Int64Array, UInt8Array

from ..raster import PixelRegion


@dataclass(frozen=True, eq=False)
class RectanglePrimitive:
    """
    Filled axis-aligned rectangles given by inclusive pixel bounds, drawn identically by every backend.

    Attributes
    ----------
    rectangles : Int64Array
        Inclusive (x_min, y_min, x_max, y_max) pixel bounds, shape (N, 4), with ``x_min <= x_max`` and
        ``y_min <= y_max``.
    colors : UInt8Array
        Colors in the channel order of the target, shape (N, 3).

    Raises
    ------
    ValueError
        If the shapes disagree or a rectangle has a minimum above its maximum.
    """

    rectangles: Int64Array
    colors: UInt8Array

    def __post_init__(self) -> None:
        count: int = self.rectangles.shape[0]
        if self.rectangles.shape != (count, 4) or self.colors.shape != (count, 3):
            raise ValueError(
                f"rectangles and colors must have shapes (N, 4), (N, 3). got {self.rectangles.shape}, "
                + f"{self.colors.shape}"
            )
        if bool((self.rectangles[:, 2] < self.rectangles[:, 0]).any()) or bool(
            (self.rectangles[:, 3] < self.rectangles[:, 1]).any()
        ):
            raise ValueError("every rectangle must have x_min <= x_max and y_min <= y_max.")

    def item_regions(self) -> Int64Array:
        """
        Pixels each rectangle covers.

        Returns
        -------
        Int64Array
            Regions as (x_start, y_start, x_stop, y_stop) rows, shape (N, 4).
        """
        return (self.rectangles + np.array([0, 0, 1, 1], dtype=np.int64)).astype(np.int64)

    def region(self) -> PixelRegion | None:
        """
        Pixels the rectangles cover together.

        Returns
        -------
        PixelRegion | None
            The region enclosing :meth:`item_regions`, or None when there is no rectangle.
        """
        return PixelRegion.enclosing(self.item_regions())
