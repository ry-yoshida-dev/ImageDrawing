import numpy as np
from array_type import Float64Array, Int64Array


class PixelRounder:
    """
    Snapping of continuous coordinates to pixel indices, where integer coordinates are pixel centers.
    """

    @staticmethod
    def round(values: Float64Array) -> Int64Array:
        """
        Round to the nearest pixel index, halves upward, the same way in every backend.

        Parameters
        ----------
        values : Float64Array
            Finite coordinates of any shape.

        Returns
        -------
        Int64Array
            Pixel indices of the same shape.
        """
        return np.floor(values + 0.5).astype(np.int64)
