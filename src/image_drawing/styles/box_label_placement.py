from dataclasses import dataclass

from .label_overlap_avoidance import LabelOverlapAvoidance
from .label_position_ranks import LabelPositionRanks


@dataclass(frozen=True)
class BoxLabelPlacement:
    """
    Where labels of boxes may go, and how they avoid each other and the image border.

    Each label takes one of the positions ranked by ``ranks``. A position is ruled out when the plate would cover
    labels already placed (by ``avoidance``) or leave the image; among the rest the best ranked wins. When every
    position covers something, the one covering the least area wins, and plates still leaving the image are shifted
    inside it when ``is_clamped``, a shifted position counting as worse than one that fits.

    Attributes
    ----------
    ranks : LabelPositionRanks
        Positions to choose from and their preference.
    avoidance : LabelOverlapAvoidance
        How labels avoid covering each other and labels drawn earlier on the same canvas.
    margin : int
        Gap in pixels between a position's anchor point on the box and the plate edges placed at it, on both axes;
        ignored on centered axes.
    is_clamped : bool
        Whether a plate leaving the image is shifted inside it; a plate larger than the image keeps its top-left
        corner inside.

    Raises
    ------
    ValueError
        If ``margin`` is negative.
    """

    ranks: LabelPositionRanks = LabelPositionRanks()
    avoidance: LabelOverlapAvoidance = LabelOverlapAvoidance.GREEDY
    margin: int = 0
    is_clamped: bool = True

    def __post_init__(self) -> None:
        if self.margin < 0:
            raise ValueError(f"margin must not be negative. got {self.margin}")
