from __future__ import annotations

import numpy as np
from array_type import BoolArray, Int64Array, UInt8Array

from .alpha_compositor import AlphaCompositor
from .tile_grid import TileGrid


class LayerBuffer:
    """
    Copy of an image that is made tile by tile, only where drawing is about to happen, and mixed back the same way.

    The copy reads exactly like a full copy wherever it was prepared, and drawing must stay inside the prepared
    tiles; the rest of :attr:`buffer` is uninitialized. Mixing back touches only the prepared tiles. Pixels left
    unchanged keep their value when mixed, so the result is identical to copying and mixing the whole image, at a
    cost that grows with the drawn area instead of the image size.

    When the source is itself a layer's buffer, preparing a tile prepares it in that layer first.
    """

    def __init__(self, source: UInt8Array, tile_size: int, parent: LayerBuffer | None = None) -> None:
        """
        Create an empty copy of an image.

        Parameters
        ----------
        source : UInt8Array
            Image to copy and mix back into, shape (H, W, 3); it must stay unchanged until :meth:`composite`.
        tile_size : int
            Side in pixels of the tiles copied and mixed as a whole.
        parent : LayerBuffer | None, optional
            Layer whose :attr:`buffer` is ``source``, or None when ``source`` is a complete image.

        Raises
        ------
        ValueError
            If ``tile_size`` is not positive, or ``parent`` does not own ``source``.
        """
        if parent is not None and parent.buffer is not source:
            raise ValueError("parent must be the layer whose buffer is source.")
        self._source: UInt8Array = source
        self._grid: TileGrid = TileGrid(width=source.shape[1], height=source.shape[0], tile_size=tile_size)
        self._parent: LayerBuffer | None = parent
        self._buffer: UInt8Array = np.empty_like(source, order="C")
        self._is_prepared: BoolArray = self._grid.empty()

    @property
    def buffer(self) -> UInt8Array:
        """
        The copy, valid in the prepared tiles.
        """
        return self._buffer

    def prepare_regions(self, regions: Int64Array) -> None:
        """
        Copy the tiles that pixel regions overlap, unless already copied.

        Parameters
        ----------
        regions : Int64Array
            Regions about to be drawn, as (x_start, y_start, x_stop, y_stop) rows, shape (N, 4).
        """
        self.prepare_tiles(self._grid.tiles_of_regions(regions))

    def prepare_mask(self, mask: BoolArray) -> None:
        """
        Copy the tiles holding selected pixels, unless already copied.

        Parameters
        ----------
        mask : BoolArray
            Pixels about to be drawn, shape (H, W).
        """
        self.prepare_tiles(self._grid.tiles_of_mask(mask))

    def prepare_all(self) -> None:
        """
        Complete the copy.
        """
        self.prepare_tiles(self._grid.full())

    def prepare_tiles(self, tiles: BoolArray) -> None:
        """
        Copy selected tiles, unless already copied.

        Parameters
        ----------
        tiles : BoolArray
            Tiles about to be drawn, in the grid of :attr:`tile_size`.
        """
        if self._parent is not None:
            self._parent.prepare_tiles(tiles)
        fresh: BoolArray = tiles & ~self._is_prepared
        if not bool(fresh.any()):
            return
        for region in self._grid.regions(fresh):
            self._buffer[region.slices] = self._source[region.slices]
        self._is_prepared |= fresh

    def composite(self, opacity: float) -> None:
        """
        Mix the prepared tiles into the source, ``source * (1 - opacity) + buffer * opacity``.

        Parameters
        ----------
        opacity : float
            Weight of the copy in ``[0, 1]``.
        """
        for region in self._grid.regions(self._is_prepared):
            AlphaCompositor.blend(self._source[region.slices], self._buffer[region.slices], opacity)

    @property
    def tile_size(self) -> int:
        """
        Side in pixels of the tiles copied and mixed as a whole.
        """
        return self._grid.tile_size
