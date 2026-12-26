from dataclasses import dataclass

from .horizontal_alignment import HorizontalAlignment
from .label_overlap_avoidance import LabelOverlapAvoidance
from .vertical_alignment import VerticalAlignment


@dataclass(frozen=True)
class LabelPlacement:
    """
    Where a label plate goes relative to its anchor point, and how it is kept inside the image.

    The defaults put the label above and to the right of the anchor, as detection labels sit on a box's top-left
    corner, and move it below the anchor when there is no room above.

    With an ``avoidance`` other than ``NONE`` and ``is_flipped_to_fit``, a label may take any place mirrored
    across its anchor (horizontally, vertically or both, in that order of preference) to stay clear of other labels
    and of the image border, as :class:`BoxLabelPlacement` chooses among its positions.

    Attributes
    ----------
    horizontal : HorizontalAlignment
        Part of the plate placed at the anchor horizontally.
    vertical : VerticalAlignment
        Part of the plate placed at the anchor vertically.
    margin : int
        Gap in pixels between the anchor and the plate edge placed at it; ignored on centered axes.
    is_flipped_to_fit : bool
        Whether a plate leaving the image moves to the opposite side of the anchor when it fits there.
    is_clamped : bool
        Whether a plate still leaving the image is shifted inside it; a plate larger than the image keeps its
        top-left corner inside.
    avoidance : LabelOverlapAvoidance
        How labels avoid covering each other and labels drawn earlier on the same canvas; it needs
        ``is_flipped_to_fit`` to have places to choose from.

    Raises
    ------
    ValueError
        If ``margin`` is negative.
    """

    horizontal: HorizontalAlignment = HorizontalAlignment.LEFT
    vertical: VerticalAlignment = VerticalAlignment.BOTTOM
    margin: int = 0
    is_flipped_to_fit: bool = True
    is_clamped: bool = True
    avoidance: LabelOverlapAvoidance = LabelOverlapAvoidance.NONE

    def __post_init__(self) -> None:
        if self.margin < 0:
            raise ValueError(f"margin must not be negative. got {self.margin}")
