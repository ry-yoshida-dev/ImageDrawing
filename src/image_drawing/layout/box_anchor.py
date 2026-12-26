from enum import Enum

import numpy as np
import numpy.typing as npt
from array_type import Float64Array


class BoxAnchor(Enum):
    """
    Named point of an axis-aligned box, for anchoring labels to boxes.
    """

    TOP_LEFT = "top_left"
    TOP_CENTER = "top_center"
    TOP_RIGHT = "top_right"
    CENTER_LEFT = "center_left"
    CENTER = "center"
    CENTER_RIGHT = "center_right"
    BOTTOM_LEFT = "bottom_left"
    BOTTOM_CENTER = "bottom_center"
    BOTTOM_RIGHT = "bottom_right"

    @property
    def fractions(self) -> tuple[float, float]:
        """
        Position of the point within the box as fractions of its width and height.
        """
        match self:
            case BoxAnchor.TOP_LEFT:
                return (0.0, 0.0)
            case BoxAnchor.TOP_CENTER:
                return (0.5, 0.0)
            case BoxAnchor.TOP_RIGHT:
                return (1.0, 0.0)
            case BoxAnchor.CENTER_LEFT:
                return (0.0, 0.5)
            case BoxAnchor.CENTER:
                return (0.5, 0.5)
            case BoxAnchor.CENTER_RIGHT:
                return (1.0, 0.5)
            case BoxAnchor.BOTTOM_LEFT:
                return (0.0, 1.0)
            case BoxAnchor.BOTTOM_CENTER:
                return (0.5, 1.0)
            case BoxAnchor.BOTTOM_RIGHT:
                return (1.0, 1.0)

    def points(self, boxes: npt.ArrayLike) -> Float64Array:
        """
        Compute the anchor point of each box.

        Parameters
        ----------
        boxes : numpy.typing.ArrayLike
            Boxes as (x_min, y_min, x_max, y_max), shape (N, 4).

        Returns
        -------
        Float64Array
            Points as (x, y), shape (N, 2); NaN boxes give NaN points.

        Raises
        ------
        ValueError
            If ``boxes`` does not have shape (N, 4).
        """
        values: Float64Array = np.asarray(boxes, dtype=np.float64)
        if values.ndim != 2 or values.shape[1] != 4:
            raise ValueError(f"boxes must have shape (N, 4). got {values.shape}")
        fractions: Float64Array = np.array(self.fractions, dtype=np.float64)
        return values[:, :2] + (values[:, 2:] - values[:, :2]) * fractions
