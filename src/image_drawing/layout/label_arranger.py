from dataclasses import dataclass

import numpy as np
from array_type import BoolArray, Int64Array

from ..styles import LabelOverlapAvoidance

_MAXIMUM_PASSES: int = 10
"""Most improvement passes of ``ITERATED``; each pass only ever lowers the total overlap, and few are ever needed."""


@dataclass(frozen=True)
class LabelArranger:
    """
    Chooses one candidate plate per label so that plates stay inside the image and clear of each other.

    A candidate's cost is ranked by, in order: the area it covers of the plates that must be avoided plus its area
    outside the image, how far clamping had to shift it into the image, and its position in the candidate list.
    The lowest cost wins, so a label takes its first candidate that fits and covers nothing.

    Attributes
    ----------
    width : int
        Image width in pixels.
    height : int
        Image height in pixels.
    is_clamped : bool
        Whether candidates leaving the image are shifted inside it before being ranked.
    avoidance : LabelOverlapAvoidance
        Which plates a label avoids: none, those placed before it, or all others.

    Raises
    ------
    ValueError
        If ``width`` or ``height`` is not positive.
    """

    width: int
    height: int
    is_clamped: bool
    avoidance: LabelOverlapAvoidance

    def __post_init__(self) -> None:
        if self.width < 1 or self.height < 1:
            raise ValueError(f"width and height must be positive. got {self.width}, {self.height}")

    def arrange(self, candidates: Int64Array, order: Int64Array, obstacles: Int64Array) -> Int64Array:
        """
        Choose the plate of every label.

        Parameters
        ----------
        candidates : Int64Array
            Candidate plates of each label as inclusive pixel bounds (x_min, y_min, x_max, y_max), shape (N, C, 4),
            the most preferred first.
        order : Int64Array
            Permutation of ``range(N)`` placing the labels from the highest priority down.
        obstacles : Int64Array
            Plates to avoid besides the labels' own, such as labels drawn earlier, shape (M, 4).

        Returns
        -------
        Int64Array
            The chosen plates, clamped into the image when ``is_clamped``, shape (N, 4).

        Raises
        ------
        ValueError
            If the shapes are wrong or ``order`` is not a permutation of the labels.
        """
        count: int = candidates.shape[0]
        if candidates.ndim != 3 or candidates.shape[2] != 4 or candidates.shape[1] == 0:
            raise ValueError(f"candidates must have shape (N, C, 4) with C >= 1. got {candidates.shape}")
        if order.shape != (count,) or not np.array_equal(np.sort(order), np.arange(count)):
            raise ValueError("order must be a permutation of the labels.")
        if obstacles.ndim != 2 or obstacles.shape[1] != 4:
            raise ValueError(f"obstacles must have shape (M, 4). got {obstacles.shape}")
        placed_candidates: Int64Array = self._clamped(candidates)
        displacements: Int64Array = np.abs(placed_candidates - candidates)[:, :, :2].sum(axis=2)
        outside: Int64Array = self._areas(placed_candidates) - self._inside_areas(placed_candidates)
        choices: Int64Array = np.zeros(count, dtype=np.int64)
        if count == 0:
            return np.zeros((0, 4), dtype=np.int64)
        match self.avoidance:
            case LabelOverlapAvoidance.NONE:
                for index in range(count):
                    choices[index] = self._best(outside[index], displacements[index])
            case LabelOverlapAvoidance.GREEDY | LabelOverlapAvoidance.ITERATED:
                is_placed: BoolArray = np.zeros(count, dtype=np.bool_)
                for index in order.tolist():
                    placed: Int64Array = np.flatnonzero(is_placed)
                    covered: Int64Array = self._covered(
                        placed_candidates[index], obstacles, placed_candidates[placed, choices[placed]]
                    )
                    choices[index] = self._best(covered + outside[index], displacements[index])
                    is_placed[index] = True
                if self.avoidance is LabelOverlapAvoidance.ITERATED:
                    self._improve(placed_candidates, outside, displacements, obstacles, order, choices)
        return placed_candidates[np.arange(count), choices]

    def _improve(
        self,
        placed_candidates: Int64Array,
        outside: Int64Array,
        displacements: Int64Array,
        obstacles: Int64Array,
        order: Int64Array,
        choices: Int64Array,
    ) -> None:
        # A move strictly lowers one label's (covered area, shift, rank), and labels cover each other by the same
        # area, so the summed cost falls with every move and the passes end; the pass limit only bounds the time.
        count: int = len(choices)
        indices: Int64Array = np.arange(count)
        for _ in range(_MAXIMUM_PASSES):
            is_moved: bool = False
            for index in order.tolist():
                others: Int64Array = np.flatnonzero(indices != index)
                covered: Int64Array = self._covered(
                    placed_candidates[index], obstacles, placed_candidates[others, choices[others]]
                )
                costs: Int64Array = covered + outside[index]
                best: int = self._best(costs, displacements[index])
                current: int = int(choices[index])
                if (int(costs[best]), int(displacements[index, best]), best) < (
                    int(costs[current]),
                    int(displacements[index, current]),
                    current,
                ):
                    choices[index] = best
                    is_moved = True
            if not is_moved:
                return

    @staticmethod
    def _best(costs: Int64Array, displacements: Int64Array) -> int:
        # lexsort sorts by its last key first; the candidate index breaks ties toward the more preferred position.
        return int(np.lexsort((np.arange(len(costs)), displacements, costs))[0])

    def _covered(self, plates: Int64Array, obstacles: Int64Array, others: Int64Array) -> Int64Array:
        blockers: Int64Array = np.concatenate([obstacles, others]).reshape(-1, 4)
        if len(blockers) == 0:
            return np.zeros(len(plates), dtype=np.int64)
        widths: Int64Array = np.minimum(plates[:, np.newaxis, 2], blockers[np.newaxis, :, 2]) - np.maximum(
            plates[:, np.newaxis, 0], blockers[np.newaxis, :, 0]
        )
        heights: Int64Array = np.minimum(plates[:, np.newaxis, 3], blockers[np.newaxis, :, 3]) - np.maximum(
            plates[:, np.newaxis, 1], blockers[np.newaxis, :, 1]
        )
        return (np.maximum(widths + 1, 0) * np.maximum(heights + 1, 0)).sum(axis=1).astype(np.int64)

    def _clamped(self, plates: Int64Array) -> Int64Array:
        if not self.is_clamped:
            return plates.copy()
        sizes: Int64Array = plates[..., 2:] - plates[..., :2] + 1
        limits: Int64Array = np.array([self.width, self.height], dtype=np.int64)
        starts: Int64Array = np.maximum(np.minimum(plates[..., :2], limits - sizes), 0)
        return np.concatenate([starts, starts + sizes - 1], axis=-1).astype(np.int64)

    def _inside_areas(self, plates: Int64Array) -> Int64Array:
        widths: Int64Array = np.minimum(plates[..., 2], self.width - 1) - np.maximum(plates[..., 0], 0) + 1
        heights: Int64Array = np.minimum(plates[..., 3], self.height - 1) - np.maximum(plates[..., 1], 0) + 1
        return (np.maximum(widths, 0) * np.maximum(heights, 0)).astype(np.int64)

    @staticmethod
    def _areas(plates: Int64Array) -> Int64Array:
        widths: Int64Array = np.maximum(plates[..., 2] - plates[..., 0] + 1, 0)
        heights: Int64Array = np.maximum(plates[..., 3] - plates[..., 1] + 1, 0)
        return (widths * heights).astype(np.int64)
