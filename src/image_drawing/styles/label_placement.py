from dataclasses import dataclass

from .horizontal_alignment import HorizontalAlignment
from .vertical_alignment import VerticalAlignment


@dataclass(frozen=True)
class LabelPlacement:
    """
    Where a label plate goes relative to its anchor point, and how it is kept inside the image.

    The defaults put the label above and to the right of the anchor, as detection labels sit on a box's top-left
    corner, and move it below the anchor when there is no room above.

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

    def __post_init__(self) -> None:
        if self.margin < 0:
            raise ValueError(f"margin must not be negative. got {self.margin}")
