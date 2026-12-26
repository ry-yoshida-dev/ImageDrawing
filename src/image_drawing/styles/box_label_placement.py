from dataclasses import dataclass

from .label_overlap_avoidance import LabelOverlapAvoidance
from .label_position import LabelPosition

DEFAULT_LABEL_POSITIONS: tuple[LabelPosition, ...] = (
    LabelPosition.ABOVE_LEFT,
    LabelPosition.INSIDE_TOP_LEFT,
    LabelPosition.ABOVE_RIGHT,
    LabelPosition.INSIDE_TOP_RIGHT,
    LabelPosition.BELOW_LEFT,
    LabelPosition.INSIDE_BOTTOM_LEFT,
    LabelPosition.BELOW_RIGHT,
    LabelPosition.INSIDE_BOTTOM_RIGHT,
)
"""Box label positions from the most to the least preferred: the top-left corner first, then the other corners."""


@dataclass(frozen=True)
class BoxLabelPlacement:
    """
    Where labels of boxes may go, and how they avoid each other and the image border.

    Each label takes one of ``positions``. A position is ruled out when the plate would cover labels already
    placed (by ``avoidance``) or leave the image; among the rest the first in ``positions`` wins. When every
    position covers something, the one covering the least area wins, and plates still leaving the image are shifted
    inside it when ``is_clamped``, a shifted position counting as worse than one that fits.

    Attributes
    ----------
    positions : tuple[LabelPosition, ...]
        Positions to choose from, the most preferred first.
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
        If ``positions`` is empty or holds a position twice, or ``margin`` is negative.
    """

    positions: tuple[LabelPosition, ...] = DEFAULT_LABEL_POSITIONS
    avoidance: LabelOverlapAvoidance = LabelOverlapAvoidance.GREEDY
    margin: int = 0
    is_clamped: bool = True

    def __post_init__(self) -> None:
        if not self.positions or len(set(self.positions)) != len(self.positions):
            raise ValueError(f"positions must be non-empty and distinct. got {self.positions}")
        if self.margin < 0:
            raise ValueError(f"margin must not be negative. got {self.margin}")
