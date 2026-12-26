import numpy as np
from array_type import BoolArray, Int64Array

from ..styles import StrokeAlignment


class BoxOutline:
    """
    Outlines of boxes as filled rectangles, so every backend draws them pixel for pixel alike.
    """

    @staticmethod
    def bands(boxes: Int64Array, thickness: int, alignment: StrokeAlignment) -> tuple[Int64Array, Int64Array]:
        """
        Compute the rectangles forming the outline of each box.

        Parameters
        ----------
        boxes : Int64Array
            Boxes as inclusive pixel bounds (x_min, y_min, x_max, y_max), shape (N, 4).
        thickness : int
            Positive outline width in pixels.
        alignment : StrokeAlignment
            Side of the box edges the outline is drawn on.

        Returns
        -------
        rectangles : Int64Array
            Inclusive pixel bounds of the outline rectangles, shape (M, 4); up to four per box, one when the outline
            fills the whole box.
        box_indices : Int64Array
            Index of the box each rectangle belongs to, shape (M,).

        Raises
        ------
        ValueError
            If ``thickness`` is not positive.
        """
        if thickness < 1:
            raise ValueError(f"thickness must be positive. got {thickness}")
        match alignment:
            case StrokeAlignment.CENTER:
                outward: int = thickness // 2
            case StrokeAlignment.INSIDE:
                outward = 0
            case StrokeAlignment.OUTSIDE:
                outward = thickness
        x_min: Int64Array = boxes[:, 0] - outward
        y_min: Int64Array = boxes[:, 1] - outward
        x_max: Int64Array = boxes[:, 2] + outward
        y_max: Int64Array = boxes[:, 3] + outward
        is_solid: BoolArray = (x_max - x_min + 1 <= 2 * thickness) | (y_max - y_min + 1 <= 2 * thickness)
        top: Int64Array = np.stack([x_min, y_min, x_max, np.where(is_solid, y_max, y_min + thickness - 1)], axis=1)
        bottom: Int64Array = np.stack([x_min, y_max - thickness + 1, x_max, y_max], axis=1)
        left: Int64Array = np.stack([x_min, y_min + thickness, x_min + thickness - 1, y_max - thickness], axis=1)
        right: Int64Array = np.stack([x_max - thickness + 1, y_min + thickness, x_max, y_max - thickness], axis=1)
        rectangles: Int64Array = np.stack([top, bottom, left, right], axis=1).reshape(-1, 4)
        box_indices: Int64Array = np.repeat(np.arange(len(boxes), dtype=np.int64), 4)
        is_kept: BoolArray = np.stack([np.ones_like(is_solid), ~is_solid, ~is_solid, ~is_solid], axis=1).reshape(-1)
        return rectangles[is_kept].astype(np.int64), box_indices[is_kept]
