import numpy as np
from array_type import BoolArray, Float64Array, Int64Array

from ..raster import PixelGrid
from ..styles import HorizontalAlignment, LabelPlacement, VerticalAlignment


class LabelLayout:
    """
    Positions of label plates around their anchors, kept inside the image.
    """

    @classmethod
    def plates(
        cls, sizes: Int64Array, anchors: Float64Array, placement: LabelPlacement, width: int, height: int
    ) -> Int64Array:
        """
        Place one plate per anchor.

        Parameters
        ----------
        sizes : Int64Array
            Positive plate widths and heights in pixels, shape (N, 2).
        anchors : Float64Array
            Finite anchor points as (x, y), shape (N, 2).
        placement : LabelPlacement
            Alignment, margin, flipping and clamping rules.
        width : int
            Image width in pixels.
        height : int
            Image height in pixels.

        Returns
        -------
        Int64Array
            Plates as inclusive pixel bounds (x_min, y_min, x_max, y_max), shape (N, 4).
        """
        anchor_pixels: Int64Array = PixelGrid.round(anchors)
        match placement.horizontal:
            case HorizontalAlignment.LEFT:
                horizontal_side: int = 1
            case HorizontalAlignment.CENTER:
                horizontal_side = 0
            case HorizontalAlignment.RIGHT:
                horizontal_side = -1
        match placement.vertical:
            case VerticalAlignment.TOP:
                vertical_side: int = 1
            case VerticalAlignment.MIDDLE:
                vertical_side = 0
            case VerticalAlignment.BOTTOM:
                vertical_side = -1
        x_start: Int64Array = cls._axis_starts(anchor_pixels[:, 0], sizes[:, 0], horizontal_side, placement, width)
        y_start: Int64Array = cls._axis_starts(anchor_pixels[:, 1], sizes[:, 1], vertical_side, placement, height)
        return np.stack([x_start, y_start, x_start + sizes[:, 0] - 1, y_start + sizes[:, 1] - 1], axis=1)

    @staticmethod
    def _starts(anchors: Int64Array, sizes: Int64Array, side: int, margin: int) -> Int64Array:
        # side is +1 when the plate extends toward larger coordinates, -1 toward smaller ones, 0 when centered.
        if side > 0:
            return anchors + margin
        if side < 0:
            return anchors - margin - sizes + 1
        return anchors - sizes // 2

    @classmethod
    def _axis_starts(
        cls, anchors: Int64Array, sizes: Int64Array, side: int, placement: LabelPlacement, limit: int
    ) -> Int64Array:
        starts: Int64Array = cls._starts(anchors, sizes, side, placement.margin)
        if placement.is_flipped_to_fit and side != 0:
            flipped: Int64Array = cls._starts(anchors, sizes, -side, placement.margin)
            is_outside: BoolArray = (starts < 0) | (starts + sizes > limit)
            is_flipped_inside: BoolArray = (flipped >= 0) & (flipped + sizes <= limit)
            starts = np.where(is_outside & is_flipped_inside, flipped, starts)
        if placement.is_clamped:
            starts = np.maximum(np.minimum(starts, limit - sizes), 0)
        return starts.astype(np.int64)
