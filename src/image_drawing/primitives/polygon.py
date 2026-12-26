from dataclasses import dataclass

from array_type import Float64Array, Int64Array, UInt8Array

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

    def item_regions(self) -> Int64Array:
        """
        Pixels each polygon may touch, including its anti-aliased fringe.

        Returns
        -------
        Int64Array
            Regions as (x_start, y_start, x_stop, y_stop) rows, shape (N, 4).
        """
        return PixelRegion.vertex_bounds_array(self.vertices, 0.5)

    def region(self) -> PixelRegion | None:
        """
        Pixels the polygons may touch together.

        Returns
        -------
        PixelRegion | None
            The region enclosing :meth:`item_regions`, or None when there is no polygon.
        """
        return PixelRegion.enclosing(self.item_regions())
