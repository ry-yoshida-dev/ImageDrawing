from dataclasses import dataclass

import numpy as np
from array_type import BoolArray, Int64Array

from .pixel_region import PixelRegion


@dataclass(frozen=True)
class TileGrid:
    """
    Square blocks of pixels covering an image, for limiting work to the blocks that something touches.

    Tile ``(row, column)`` holds the pixels ``[column * tile_size, (column + 1) * tile_size)`` by
    ``[row * tile_size, (row + 1) * tile_size)``, cut off at the image border.

    Attributes
    ----------
    width : int
        Image width in pixels.
    height : int
        Image height in pixels.
    tile_size : int
        Side of a tile in pixels.

    Raises
    ------
    ValueError
        If a size is not positive.
    """

    width: int
    height: int
    tile_size: int

    def __post_init__(self) -> None:
        if self.width < 1 or self.height < 1 or self.tile_size < 1:
            raise ValueError(
                f"width, height and tile_size must be positive. got {self.width}, {self.height}, {self.tile_size}"
            )

    @property
    def shape(self) -> tuple[int, int]:
        """
        Number of tile rows and columns.
        """
        return (-(-self.height // self.tile_size), -(-self.width // self.tile_size))

    def empty(self) -> BoolArray:
        """
        Create a selection of no tile.

        Returns
        -------
        BoolArray
            False for every tile, shape :attr:`shape`.
        """
        return np.zeros(self.shape, dtype=np.bool_)

    def full(self) -> BoolArray:
        """
        Create a selection of every tile.

        Returns
        -------
        BoolArray
            True for every tile, shape :attr:`shape`.
        """
        return np.ones(self.shape, dtype=np.bool_)

    def tiles_of_regions(self, regions: Int64Array) -> BoolArray:
        """
        Select the tiles that pixel regions overlap.

        Parameters
        ----------
        regions : Int64Array
            Regions as (x_start, y_start, x_stop, y_stop) rows, shape (N, 4); parts outside the image are ignored.

        Returns
        -------
        BoolArray
            Whether each tile overlaps a region, shape :attr:`shape`.
        """
        rows, columns = self.shape
        clipped: Int64Array = np.clip(regions, 0, np.array([self.width, self.height] * 2, dtype=np.int64))
        is_kept: BoolArray = (clipped[:, 2] > clipped[:, 0]) & (clipped[:, 3] > clipped[:, 1])
        kept: Int64Array = clipped[is_kept]
        column_starts: Int64Array = kept[:, 0] // self.tile_size
        row_starts: Int64Array = kept[:, 1] // self.tile_size
        column_stops: Int64Array = -(-kept[:, 2] // self.tile_size)
        row_stops: Int64Array = -(-kept[:, 3] // self.tile_size)
        # Each region adds one to its block of tiles in a 2D difference array; prefix sums count the covers.
        counts: Int64Array = np.zeros((rows + 1, columns + 1), dtype=np.int64)
        np.add.at(counts, (row_starts, column_starts), 1)
        np.add.at(counts, (row_starts, column_stops), -1)
        np.add.at(counts, (row_stops, column_starts), -1)
        np.add.at(counts, (row_stops, column_stops), 1)
        return counts.cumsum(axis=0).cumsum(axis=1)[:rows, :columns] > 0

    def tiles_of_mask(self, mask: BoolArray) -> BoolArray:
        """
        Select the tiles holding a selected pixel.

        Parameters
        ----------
        mask : BoolArray
            Selected pixels, shape (height, width).

        Returns
        -------
        BoolArray
            Whether each tile holds a selected pixel, shape :attr:`shape`.
        """
        rows, columns = self.shape
        padded: BoolArray = np.zeros((rows * self.tile_size, columns * self.tile_size), dtype=np.bool_)
        padded[: self.height, : self.width] = mask
        return padded.reshape(rows, self.tile_size, columns, self.tile_size).any(axis=(1, 3))

    def regions(self, tiles: BoolArray) -> list[PixelRegion]:
        """
        Cover selected tiles with few pixel regions.

        Runs of selected tiles within a tile row become one region each, and runs spanning the same columns in
        consecutive rows are joined.

        Parameters
        ----------
        tiles : BoolArray
            Selected tiles, shape :attr:`shape`.

        Returns
        -------
        list[PixelRegion]
            Disjoint regions inside the image covering exactly the selected tiles, in row-major order of their
            first tile.
        """
        padded: Int64Array = np.pad(tiles.astype(np.int64), ((0, 0), (1, 1)))
        steps: Int64Array = np.diff(padded, axis=1)
        starts: Int64Array = np.argwhere(steps == 1)
        stops: Int64Array = np.argwhere(steps == -1)
        # Open runs by (first column, column after the last) -> (first row, last row).
        open_runs: dict[tuple[int, int], tuple[int, int]] = {}
        closed: list[tuple[int, int, int, int]] = []
        for (row, column_start), (_, column_stop) in zip(starts.tolist(), stops.tolist(), strict=True):
            key: tuple[int, int] = (column_start, column_stop)
            previous: tuple[int, int] | None = open_runs.get(key)
            if previous is not None and previous[1] == row - 1:
                open_runs[key] = (previous[0], row)
                continue
            if previous is not None:
                closed.append((previous[0], previous[1], column_start, column_stop))
            open_runs[key] = (row, row)
        closed.extend((first, last, start, stop) for (start, stop), (first, last) in open_runs.items())
        closed.sort()
        size: int = self.tile_size
        return [
            PixelRegion(
                x_start=column_start * size,
                y_start=first_row * size,
                x_stop=min(column_stop * size, self.width),
                y_stop=min((last_row + 1) * size, self.height),
            )
            for first_row, last_row, column_start, column_stop in closed
        ]
