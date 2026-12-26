from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from array_type import Float64Array, Int64Array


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

    @staticmethod
    def bounds_array(lower: Float64Array, upper: Float64Array) -> Int64Array:
        """
        Pixels each of several shapes may touch, as :meth:`from_bounds` computes them for one shape.

        Parameters
        ----------
        lower : Float64Array
            Minimum (x, y) of each shape in pixel-center coordinates, shape (N, 2).
        upper : Float64Array
            Maximum (x, y) of each shape, shape (N, 2).

        Returns
        -------
        Int64Array
            Regions as (x_start, y_start, x_stop, y_stop) rows, shape (N, 4), with one pixel of margin on every side.
        """
        starts: Int64Array = np.floor(lower).astype(np.int64) - 1
        stops: Int64Array = np.ceil(upper).astype(np.int64) + 2
        return np.concatenate([starts, stops], axis=1).reshape(-1, 4)

    @classmethod
    def vertex_bounds_array(cls, vertex_sets: Sequence[Float64Array], reach: float) -> Int64Array:
        """
        Pixels each of several vertex sets may touch, widened by a reach, in one vectorized pass.

        Parameters
        ----------
        vertex_sets : Sequence[Float64Array]
            Non-empty vertex arrays in pixel-center coordinates, each of shape (M_i, 2).
        reach : float
            Distance the drawn shape extends beyond its vertices, in pixels.

        Returns
        -------
        Int64Array
            Regions as (x_start, y_start, x_stop, y_stop) rows, shape (N, 4), as :meth:`bounds_array` computes them.
        """
        if not vertex_sets:
            return np.zeros((0, 4), dtype=np.int64)
        points: Float64Array = np.concatenate(vertex_sets, axis=0)
        offsets: Int64Array = np.cumsum([0, *[len(vertices) for vertices in vertex_sets[:-1]]], dtype=np.int64)
        lower: Float64Array = np.minimum.reduceat(points, offsets, axis=0) - reach
        upper: Float64Array = np.maximum.reduceat(points, offsets, axis=0) + reach
        return cls.bounds_array(lower, upper)

    @classmethod
    def enclosing(cls, regions: Int64Array) -> PixelRegion | None:
        """
        Smallest region holding every row of a region array.

        Parameters
        ----------
        regions : Int64Array
            Regions as (x_start, y_start, x_stop, y_stop) rows, shape (N, 4).

        Returns
        -------
        PixelRegion | None
            The enclosing region, or None when there is no row.
        """
        if len(regions) == 0:
            return None
        return cls(
            x_start=int(regions[:, 0].min()),
            y_start=int(regions[:, 1].min()),
            x_stop=int(regions[:, 2].max()),
            y_stop=int(regions[:, 3].max()),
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
