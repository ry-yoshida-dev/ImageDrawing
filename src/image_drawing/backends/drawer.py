from abc import ABC, abstractmethod
from collections.abc import Sequence

import numpy as np
from array_type import UInt8Array

from ..primitives import Primitive
from ..raster import PixelRegion


class Drawer(ABC):
    """
    Rendering backend that rasterizes batches of shapes into a NumPy image buffer.

    Every backend follows the same geometry, so their results differ only in anti-aliasing:

    - Integer coordinates are pixel centers; pixel ``(x, y)`` is the unit square centered on ``(x, y)``.
    - A disc of radius ``r`` covers the pixels whose centers lie within ``r`` of its center, so radius 0 is one pixel.
    - A stroke of thickness ``t`` is ``t`` pixels wide and centered on its path, with round caps and joins.
    - A polygon covers the pixels whose centers lie inside it or on its boundary.
    - A rectangle covers exactly the pixels within its inclusive bounds, identically in every backend.

    Shapes drawn by one call form a single layer: overlapping shapes of one call replace each other, and the
    layer is mixed into the target with ``opacity`` once, so overlaps are never blended twice.
    """

    def draw(self, target: UInt8Array, primitives: Sequence[Primitive], opacity: float = 1.0) -> None:
        """
        Draw batches of shapes, in order, as one layer.

        Parameters
        ----------
        target : UInt8Array
            Writable, C-contiguous image of shape (H, W, 3), updated in place. Colors of the primitives must be in
            its channel order.
        primitives : Sequence[Primitive]
            Shapes to draw; later ones cover earlier ones.
        opacity : float, optional
            Weight of the layer in ``[0, 1]``.

        Raises
        ------
        TypeError
            If ``target`` is not a ``uint8`` array.
        ValueError
            If ``target`` does not have shape (H, W, 3), is read-only or not C-contiguous, or ``opacity`` is
            outside ``[0, 1]``.
        """
        if target.dtype != np.uint8:
            raise TypeError(f"target must be a uint8 array. got {target.dtype}")
        if target.ndim != 3 or target.shape[2] != 3:
            raise ValueError(f"target must have shape (H, W, 3). got {target.shape}")
        if not (target.flags.writeable and target.flags.c_contiguous):
            raise ValueError("target must be writable and C-contiguous.")
        if not 0.0 <= opacity <= 1.0:
            raise ValueError(f"opacity must be in [0, 1]. got {opacity}")
        regions: list[PixelRegion] = [region for primitive in primitives if (region := primitive.region()) is not None]
        if opacity == 0.0 or not regions:
            return
        touched: PixelRegion = regions[0]
        for other in regions[1:]:
            touched = touched.union(other)
        clipped: PixelRegion = touched.clipped(width=target.shape[1], height=target.shape[0])
        if clipped.is_empty:
            return
        self._draw(target, primitives, clipped, opacity)

    @abstractmethod
    def _draw(self, target: UInt8Array, primitives: Sequence[Primitive], region: PixelRegion, opacity: float) -> None:
        """
        Draw validated, non-empty batches.

        Parameters
        ----------
        target : UInt8Array
            Image updated in place, shape (H, W, 3).
        primitives : Sequence[Primitive]
            Shapes to draw in order.
        region : PixelRegion
            Non-empty part of ``target`` that the shapes may touch.
        opacity : float
            Weight of the layer in ``(0, 1]``.
        """
