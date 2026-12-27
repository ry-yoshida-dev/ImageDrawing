import numpy as np
from array_type import BoolArray, Int64Array

from ..styles import BoxShape, StrokeAlignment


class BoxOutlineBuilder:
    """
    Outlines of boxes as filled rectangles, so every backend draws them pixel for pixel alike.
    """

    @staticmethod
    def bands(
        boxes: Int64Array,
        thicknesses: Int64Array,
        alignment: StrokeAlignment,
        shape: BoxShape = BoxShape.RECTANGLE,
        corner_length: float = 0.25,
    ) -> tuple[Int64Array, Int64Array]:
        """
        Compute the rectangles forming the outline of each box.

        Parameters
        ----------
        boxes : Int64Array
            Boxes as inclusive pixel bounds (x_min, y_min, x_max, y_max), shape (N, 4).
        thicknesses : Int64Array
            Positive outline width of each box in pixels, shape (N,).
        alignment : StrokeAlignment
            Side of the box edges the outline is drawn on.
        shape : BoxShape, optional
            Full outline or corner brackets.
        corner_length : float, optional
            Length of each bracket arm for ``BoxShape.CORNERS``, as a fraction of the shorter side of the outline's
            outer bounds; arms are at least as long as the outline is thick.

        Returns
        -------
        rectangles : Int64Array
            Inclusive pixel bounds of the outline rectangles, shape (M, 4); a full outline has up to four per box,
            one when it fills the whole box, and corner brackets up to eight.
        box_indices : Int64Array
            Index of the box each rectangle belongs to, shape (M,).

        Raises
        ------
        ValueError
            If ``thicknesses`` does not have shape (N,) or a thickness is not positive.
        """
        count: int = len(boxes)
        if thicknesses.shape != (count,):
            raise ValueError(f"thicknesses must have shape ({count},). got {thicknesses.shape}")
        if bool((thicknesses < 1).any()):
            raise ValueError("thicknesses must be positive.")
        outward: Int64Array = alignment.outward(thicknesses)
        x_min: Int64Array = boxes[:, 0] - outward
        y_min: Int64Array = boxes[:, 1] - outward
        x_max: Int64Array = boxes[:, 2] + outward
        y_max: Int64Array = boxes[:, 3] + outward
        match shape:
            case BoxShape.RECTANGLE:
                rectangles, box_indices = BoxOutlineBuilder._rectangle(x_min, y_min, x_max, y_max, thicknesses)
            case BoxShape.CORNERS:
                rectangles, box_indices = BoxOutlineBuilder._corners(
                    x_min, y_min, x_max, y_max, thicknesses, corner_length
                )
        return rectangles, box_indices

    @staticmethod
    def _rectangle(
        x_min: Int64Array, y_min: Int64Array, x_max: Int64Array, y_max: Int64Array, thickness: Int64Array
    ) -> tuple[Int64Array, Int64Array]:
        is_solid: BoolArray = (x_max - x_min + 1 <= 2 * thickness) | (y_max - y_min + 1 <= 2 * thickness)
        top: Int64Array = np.stack([x_min, y_min, x_max, np.where(is_solid, y_max, y_min + thickness - 1)], axis=1)
        bottom: Int64Array = np.stack([x_min, y_max - thickness + 1, x_max, y_max], axis=1)
        left: Int64Array = np.stack([x_min, y_min + thickness, x_min + thickness - 1, y_max - thickness], axis=1)
        right: Int64Array = np.stack([x_max - thickness + 1, y_min + thickness, x_max, y_max - thickness], axis=1)
        rectangles: Int64Array = np.stack([top, bottom, left, right], axis=1).reshape(-1, 4)
        box_indices: Int64Array = np.repeat(np.arange(len(x_min), dtype=np.int64), 4)
        is_kept: BoolArray = np.stack([np.ones_like(is_solid), ~is_solid, ~is_solid, ~is_solid], axis=1).reshape(-1)
        return rectangles[is_kept].astype(np.int64), box_indices[is_kept]

    @staticmethod
    def _corners(
        x_min: Int64Array,
        y_min: Int64Array,
        x_max: Int64Array,
        y_max: Int64Array,
        thickness: Int64Array,
        corner_length: float,
    ) -> tuple[Int64Array, Int64Array]:
        widths: Int64Array = x_max - x_min + 1
        heights: Int64Array = y_max - y_min + 1
        arm: Int64Array = np.maximum(np.floor(corner_length * np.minimum(widths, heights) + 0.5), thickness).astype(
            np.int64
        )
        # Each corner is a horizontal arm along the box's top or bottom edge and a vertical arm below or above it.
        reach: Int64Array = arm - 1
        last: Int64Array = thickness - 1
        rectangles: Int64Array = np.stack(
            [
                np.stack([x_min, y_min, x_min + reach, y_min + last], axis=1),
                np.stack([x_min, y_min + thickness, x_min + last, y_min + reach], axis=1),
                np.stack([x_max - reach, y_min, x_max, y_min + last], axis=1),
                np.stack([x_max - last, y_min + thickness, x_max, y_min + reach], axis=1),
                np.stack([x_max - reach, y_max - last, x_max, y_max], axis=1),
                np.stack([x_max - last, y_max - reach, x_max, y_max - thickness], axis=1),
                np.stack([x_min, y_max - last, x_min + reach, y_max], axis=1),
                np.stack([x_min, y_max - reach, x_min + last, y_max - thickness], axis=1),
            ],
            axis=1,
        )
        # Vertical arms no longer than the outline is thick are empty; arms longer than the box is wide or high are
        # cut at the outline's outer bounds.
        is_kept: BoolArray = (rectangles[..., 2] >= rectangles[..., 0]) & (rectangles[..., 3] >= rectangles[..., 1])
        lower: Int64Array = np.stack([x_min, y_min, x_min, y_min], axis=1)[:, np.newaxis, :]
        upper: Int64Array = np.stack([x_max, y_max, x_max, y_max], axis=1)[:, np.newaxis, :]
        clipped: Int64Array = np.clip(rectangles, lower, upper).astype(np.int64)
        box_indices: Int64Array = np.repeat(np.arange(len(x_min), dtype=np.int64)[:, np.newaxis], 8, axis=1)
        return clipped[is_kept].reshape(-1, 4), box_indices[is_kept]
