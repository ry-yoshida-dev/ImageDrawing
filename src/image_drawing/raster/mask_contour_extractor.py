import cv2
import numpy as np
from array_type import BoolArray, Float64Array, UInt8Array


class MaskContourExtractor:
    """
    Boundaries of binary masks as closed polylines through the centers of boundary pixels.
    """

    @staticmethod
    def polylines(mask: BoolArray) -> list[Float64Array]:
        """
        Outer and hole boundaries of every region of a mask.

        Parameters
        ----------
        mask : BoolArray
            Mask, shape (H, W).

        Returns
        -------
        list[Float64Array]
            One closed polyline per boundary, each of shape (K, 2) as (x, y).
        """
        pixels: UInt8Array = np.ascontiguousarray(mask, dtype=np.uint8)
        contours, _ = cv2.findContours(pixels, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        return [np.asarray(contour, dtype=np.float64).reshape(-1, 2) for contour in contours]
