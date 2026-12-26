from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class PixelRegion:
    """
    Axis-aligned block of pixels, ``[x_start, x_stop) x [y_start, y_stop)``.

    Attributes
    ----------
    x_start : int
        First column.
    y_start : int
        First row.
    x_stop : int
        Column after the last one.
    y_stop : int
        Row after the last one.
    """

    x_start: int
    y_start: int
    x_stop: int
    y_stop: int

    @classmethod
    def from_bounds(cls, x_min: float, y_min: float, x_max: float, y_max: float) -> PixelRegion:
        """
        Pixels a shape may touch, including its anti-aliased fringe.

        Parameters
        ----------
        x_min, y_min, x_max, y_max : float
            Extent of the shape in pixel-center coordinates.

        Returns
        -------
        PixelRegion
            Region with one pixel of margin on every side.
        """
        return cls(
            x_start=math.floor(x_min) - 1,
            y_start=math.floor(y_min) - 1,
            x_stop=math.ceil(x_max) + 2,
            y_stop=math.ceil(y_max) + 2,
        )

    @property
    def width(self) -> int:
        """
        Number of columns; zero when the region is empty.
        """
        return max(self.x_stop - self.x_start, 0)

    @property
    def height(self) -> int:
        """
        Number of rows; zero when the region is empty.
        """
        return max(self.y_stop - self.y_start, 0)

    @property
    def is_empty(self) -> bool:
        """
        Whether the region holds no pixel.
        """
        return self.width == 0 or self.height == 0

    @property
    def slices(self) -> tuple[slice, slice]:
        """
        Row and column slices selecting the region of an (H, W, ...) array.
        """
        return (slice(self.y_start, self.y_stop), slice(self.x_start, self.x_stop))

    def union(self, other: PixelRegion) -> PixelRegion:
        """
        Smallest region holding both regions.

        Parameters
        ----------
        other : PixelRegion
            Region to join.

        Returns
        -------
        PixelRegion
            The joined region.
        """
        return PixelRegion(
            x_start=min(self.x_start, other.x_start),
            y_start=min(self.y_start, other.y_start),
            x_stop=max(self.x_stop, other.x_stop),
            y_stop=max(self.y_stop, other.y_stop),
        )

    def intersects(self, other: PixelRegion) -> bool:
        """
        Check whether two regions share a pixel.

        Parameters
        ----------
        other : PixelRegion
            Region to test.

        Returns
        -------
        bool
            Whether the regions overlap.
        """
        return max(self.x_start, other.x_start) < min(self.x_stop, other.x_stop) and max(
            self.y_start, other.y_start
        ) < min(self.y_stop, other.y_stop)

    def clipped(self, width: int, height: int) -> PixelRegion:
        """
        Part of the region inside an image.

        Parameters
        ----------
        width : int
            Image width in pixels.
        height : int
            Image height in pixels.

        Returns
        -------
        PixelRegion
            The clipped region, possibly empty.
        """
        return PixelRegion(
            x_start=min(max(self.x_start, 0), width),
            y_start=min(max(self.y_start, 0), height),
            x_stop=min(max(self.x_stop, 0), width),
            y_stop=min(max(self.y_stop, 0), height),
        )
