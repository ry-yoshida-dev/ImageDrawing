from dataclasses import dataclass

import numpy as np
from array_type import Float64Array, Int64Array, UInt8Array

from ..raster import PixelRegion


@dataclass(frozen=True, eq=False)
class PolylinePrimitive:
    """
    Polylines with round caps and joins; the stroke of width ``thickness`` is centered on the path.

    Attributes
    ----------
    vertices : tuple[Float64Array, ...]
        Vertices of each polyline in pixel coordinates, each of shape (K, 2) with K >= 1.
    thicknesses : Int64Array
        Positive stroke widths in pixels, shape (N,).
    colors : UInt8Array
        Colors in the channel order of the target, shape (N, 3).
    is_closed : bool
        Whether each polyline also joins its last vertex to its first.

    Raises
    ------
    ValueError
        If the shapes disagree or a polyline has no vertex.
    """

    vertices: tuple[Float64Array, ...]
    thicknesses: Int64Array
    colors: UInt8Array
    is_closed: bool

    def __post_init__(self) -> None:
        count: int = len(self.vertices)
        if self.thicknesses.shape != (count,) or self.colors.shape != (count, 3):
            raise ValueError(
                f"thicknesses and colors must have shapes ({count},), ({count}, 3). got {self.thicknesses.shape}, "
                + f"{self.colors.shape}"
            )
        if any(polyline.ndim != 2 or polyline.shape[1] != 2 or polyline.shape[0] == 0 for polyline in self.vertices):
            raise ValueError("every polyline must have shape (K, 2) with K >= 1.")

    def item_regions(self) -> Int64Array:
        """
        Pixels each polyline may touch, including its anti-aliased fringe.

        Returns
        -------
        Int64Array
            Regions as (x_start, y_start, x_stop, y_stop) rows, shape (N, 4).
        """
        if not self.vertices:
            return np.zeros((0, 4), dtype=np.int64)
        # Every polyline gets the widest reach, so that the enclosing region matches the batch's widest stroke.
        return PixelRegion.vertex_bounds_array(self.vertices, float(self.thicknesses.max()) / 2.0)

    def region(self) -> PixelRegion | None:
        """
        Pixels the polylines may touch together.

        Returns
        -------
        PixelRegion | None
            The region enclosing :meth:`item_regions`, or None when there is no polyline.
        """
        return PixelRegion.enclosing(self.item_regions())

    def segments(self) -> tuple[Float64Array, Float64Array, Int64Array]:
        """
        Split the polylines into the segments a backend strokes.

        A polyline with one vertex gives one zero-length segment, drawn as a dot; a closed polyline with three or
        more vertices also gives the segment from its last vertex back to its first.

        Returns
        -------
        starts : Float64Array
            First endpoints, shape (M, 2).
        ends : Float64Array
            Second endpoints, shape (M, 2).
        polyline_indices : Int64Array
            Index of the polyline each segment belongs to, shape (M,).
        """
        starts: list[Float64Array] = []
        ends: list[Float64Array] = []
        indices: list[Int64Array] = []
        for index, vertices in enumerate(self.vertices):
            if len(vertices) == 1:
                segment_starts, segment_ends = vertices, vertices
            elif self.is_closed and len(vertices) > 2:
                segment_starts, segment_ends = vertices, np.roll(vertices, -1, axis=0)
            else:
                segment_starts, segment_ends = vertices[:-1], vertices[1:]
            starts.append(segment_starts)
            ends.append(segment_ends)
            indices.append(np.full(len(segment_starts), index, dtype=np.int64))
        if not starts:
            return np.zeros((0, 2)), np.zeros((0, 2)), np.zeros(0, dtype=np.int64)
        return np.concatenate(starts), np.concatenate(ends), np.concatenate(indices)
