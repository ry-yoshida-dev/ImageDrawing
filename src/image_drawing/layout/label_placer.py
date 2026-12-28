import numpy as np
import numpy.typing as npt
from array_type import BoolArray, Float64Array, Int64Array

from ..raster import PixelRounder
from ..styles import (
    BoxLabelPlacement,
    HorizontalAlignment,
    LabelOverlapAvoidance,
    LabelPlacement,
    VerticalAlignment,
)
from .label_arranger import LabelArranger


class LabelPlacer:
    """
    Positions of label plates around anchor points or boxes, kept inside the image and clear of each other.

    Overlap avoidance is optional and set by the placement. Canvases place their labels with it; call it directly
    to place plates for drawing of your own, such as plates measured before drawing.
    """

    @classmethod
    def plates(
        cls,
        sizes: Int64Array,
        anchors: Float64Array,
        placement: LabelPlacement,
        width: int,
        height: int,
        *,
        priorities: npt.ArrayLike | None = None,
        obstacles: Int64Array | None = None,
    ) -> Int64Array:
        """
        Place one plate per anchor point.

        Parameters
        ----------
        sizes : Int64Array
            Positive plate widths and heights in pixels, shape (N, 2).
        anchors : Float64Array
            Finite anchor points as (x, y), shape (N, 2).
        placement : LabelPlacement
            Alignment, margin, flipping, clamping and overlap avoidance rules.
        width : int
            Image width in pixels.
        height : int
            Image height in pixels.
        priorities : numpy.typing.ArrayLike | None, optional
            Priority of each label, shape (N,); higher ones are placed first, ties in input order. None places them
            in input order. Only used when avoiding overlaps.
        obstacles : Int64Array | None, optional
            Plates to avoid as inclusive pixel bounds, shape (M, 4), such as labels drawn earlier. Only used when
            avoiding overlaps.

        Returns
        -------
        Int64Array
            Plates as inclusive pixel bounds (x_min, y_min, x_max, y_max), shape (N, 4).

        Raises
        ------
        ValueError
            If ``priorities`` or ``obstacles`` has the wrong shape or ``priorities`` is not finite.
        """
        anchor_pixels: Int64Array = PixelRounder.round(anchors)
        horizontal_side: int = cls._horizontal_side(placement.horizontal)
        vertical_side: int = cls._vertical_side(placement.vertical)
        if placement.avoidance is LabelOverlapAvoidance.NONE:
            x_start: Int64Array = cls._axis_starts(anchor_pixels[:, 0], sizes[:, 0], horizontal_side, placement, width)
            y_start: Int64Array = cls._axis_starts(anchor_pixels[:, 1], sizes[:, 1], vertical_side, placement, height)
            return np.stack([x_start, y_start, x_start + sizes[:, 0] - 1, y_start + sizes[:, 1] - 1], axis=1)
        sides: list[tuple[int, int]] = [(horizontal_side, vertical_side)]
        if placement.is_flipped_to_fit:
            sides += [(-horizontal_side, vertical_side), (horizontal_side, -vertical_side)]
            sides += [(-horizontal_side, -vertical_side)]
        candidates: Int64Array = np.stack(
            [cls._plates_at(anchor_pixels, sizes, x_side, y_side, placement.margin) for x_side, y_side in sides],
            axis=1,
        )
        arranger: LabelArranger = LabelArranger(
            width=width, height=height, is_clamped=placement.is_clamped, avoidance=placement.avoidance
        )
        return arranger.arrange(candidates, cls._order(priorities, len(sizes)), cls._obstacles(obstacles))

    @classmethod
    def box_plates(
        cls,
        sizes: Int64Array,
        boxes: Float64Array,
        placement: BoxLabelPlacement,
        width: int,
        height: int,
        *,
        priorities: npt.ArrayLike | None = None,
        obstacles: Int64Array | None = None,
    ) -> Int64Array:
        """
        Place one plate per box, at one of the placement's ranked positions around it.

        Box edges are rounded to the nearest pixel and both are inclusive, as boxes are drawn.

        Parameters
        ----------
        sizes : Int64Array
            Positive plate widths and heights in pixels, shape (N, 2).
        boxes : Float64Array
            Finite boxes as (x_min, y_min, x_max, y_max), shape (N, 4), such as the outer bounds of their outlines.
        placement : BoxLabelPlacement
            Positions, overlap avoidance, margin and clamping rules.
        width : int
            Image width in pixels.
        height : int
            Image height in pixels.
        priorities : numpy.typing.ArrayLike | None, optional
            Priority of each label, shape (N,), such as scores or box areas; higher ones are placed first, ties in
            input order. None places them in input order.
        obstacles : Int64Array | None, optional
            Plates to avoid as inclusive pixel bounds, shape (M, 4), such as labels drawn earlier.

        Returns
        -------
        Int64Array
            Plates as inclusive pixel bounds (x_min, y_min, x_max, y_max), shape (N, 4).

        Raises
        ------
        ValueError
            If ``priorities`` or ``obstacles`` has the wrong shape or ``priorities`` is not finite.
        """
        pixels: Int64Array = PixelRounder.round(boxes)
        candidates: list[Int64Array] = []
        for position in placement.ranks.ordered_positions:
            fractions: Float64Array = np.array(position.anchor_fractions, dtype=np.float64)
            corners: Float64Array = pixels.astype(np.float64)
            anchor_pixels: Int64Array = PixelRounder.round(
                corners[:, :2] + (corners[:, 2:] - corners[:, :2]) * fractions
            )
            x_side: int = cls._horizontal_side(position.horizontal)
            y_side: int = cls._vertical_side(position.vertical)
            candidates.append(cls._plates_at(anchor_pixels, sizes, x_side, y_side, placement.margin))
        arranger: LabelArranger = LabelArranger(
            width=width, height=height, is_clamped=placement.is_clamped, avoidance=placement.avoidance
        )
        return arranger.arrange(
            np.stack(candidates, axis=1).reshape(len(sizes), len(candidates), 4),
            cls._order(priorities, len(sizes)),
            cls._obstacles(obstacles),
        )

    @staticmethod
    def _order(priorities: npt.ArrayLike | None, count: int) -> Int64Array:
        if priorities is None:
            return np.arange(count, dtype=np.int64)
        values: Float64Array = np.asarray(priorities, dtype=np.float64)
        if values.shape != (count,):
            raise ValueError(f"priorities must have shape ({count},). got {values.shape}")
        if not bool(np.isfinite(values).all()):
            raise ValueError("priorities must be finite.")
        return np.argsort(-values, kind="stable").astype(np.int64)

    @staticmethod
    def _obstacles(obstacles: Int64Array | None) -> Int64Array:
        if obstacles is None:
            return np.zeros((0, 4), dtype=np.int64)
        if obstacles.ndim != 2 or obstacles.shape[1] != 4:
            raise ValueError(f"obstacles must have shape (M, 4). got {obstacles.shape}")
        return obstacles.astype(np.int64)

    @staticmethod
    def _horizontal_side(alignment: HorizontalAlignment) -> int:
        # The side is +1 when the plate extends toward larger coordinates, -1 toward smaller ones, 0 when centered.
        match alignment:
            case HorizontalAlignment.LEFT:
                return 1
            case HorizontalAlignment.CENTER:
                return 0
            case HorizontalAlignment.RIGHT:
                return -1

    @staticmethod
    def _vertical_side(alignment: VerticalAlignment) -> int:
        match alignment:
            case VerticalAlignment.TOP:
                return 1
            case VerticalAlignment.MIDDLE:
                return 0
            case VerticalAlignment.BOTTOM:
                return -1

    @classmethod
    def _plates_at(cls, anchors: Int64Array, sizes: Int64Array, x_side: int, y_side: int, margin: int) -> Int64Array:
        x_start: Int64Array = cls._starts(anchors[:, 0], sizes[:, 0], x_side, margin)
        y_start: Int64Array = cls._starts(anchors[:, 1], sizes[:, 1], y_side, margin)
        return np.stack([x_start, y_start, x_start + sizes[:, 0] - 1, y_start + sizes[:, 1] - 1], axis=1).astype(
            np.int64
        )

    @staticmethod
    def _starts(anchors: Int64Array, sizes: Int64Array, side: int, margin: int) -> Int64Array:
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
