from dataclasses import dataclass

import numpy as np
from array_type import Float64Array, Int64Array


@dataclass(frozen=True)
class PixelTransform:
    """
    Maps canvas pixel coordinates into a layer that starts at an offset and may be supersampled.

    Pixel centers stay pixel centers: canvas pixel ``x`` spans layer pixels ``(x - offset) * scale`` up to
    ``(x - offset + 1) * scale - 1``, so its center lands on ``(x - offset + 0.5) * scale - 0.5``.

    Attributes
    ----------
    offset_x : int
        Canvas column of the first layer column.
    offset_y : int
        Canvas row of the first layer row.
    scale : int
        Layer pixels per canvas pixel along each axis.

    Raises
    ------
    ValueError
        If ``scale`` is not positive.
    """

    offset_x: int
    offset_y: int
    scale: int = 1

    def __post_init__(self) -> None:
        if self.scale < 1:
            raise ValueError(f"scale must be positive. got {self.scale}")

    def points(self, points: Float64Array) -> Float64Array:
        """
        Map points.

        Parameters
        ----------
        points : Float64Array
            Canvas coordinates, shape (..., 2) as (x, y).

        Returns
        -------
        Float64Array
            Layer coordinates of the same shape.
        """
        offset: Float64Array = np.array([self.offset_x, self.offset_y], dtype=np.float64)
        return (points - offset + 0.5) * self.scale - 0.5

    def rectangles(self, rectangles: Int64Array) -> Int64Array:
        """
        Map rectangles given by inclusive pixel bounds.

        Parameters
        ----------
        rectangles : Int64Array
            Canvas rectangles, shape (N, 4) as inclusive (x_min, y_min, x_max, y_max).

        Returns
        -------
        Int64Array
            Layer rectangles covering exactly the layer pixels of the canvas pixels, shape (N, 4).
        """
        offset: Int64Array = np.array([self.offset_x, self.offset_y, self.offset_x, self.offset_y], dtype=np.int64)
        shifted: Int64Array = rectangles - offset
        return (shifted * self.scale + np.array([0, 0, self.scale - 1, self.scale - 1], dtype=np.int64)).astype(
            np.int64
        )
