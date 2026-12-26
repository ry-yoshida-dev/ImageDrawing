from dataclasses import dataclass

from .label_position import LabelPosition


@dataclass(frozen=True)
class LabelPositionRanks:
    """
    Preference rank of each box label position, one field per :class:`LabelPosition` named by its value.

    The lowest rank is the most preferred; None rules the position out. The defaults try the top-left corner
    first, above the box and then inside it, then the other corners in the same way.

    Attributes
    ----------
    above_left : int | None
        Rank of ``LabelPosition.ABOVE_LEFT``.
    above_center : int | None
        Rank of ``LabelPosition.ABOVE_CENTER``.
    above_right : int | None
        Rank of ``LabelPosition.ABOVE_RIGHT``.
    inside_top_left : int | None
        Rank of ``LabelPosition.INSIDE_TOP_LEFT``.
    inside_top_right : int | None
        Rank of ``LabelPosition.INSIDE_TOP_RIGHT``.
    inside_center : int | None
        Rank of ``LabelPosition.INSIDE_CENTER``.
    inside_bottom_left : int | None
        Rank of ``LabelPosition.INSIDE_BOTTOM_LEFT``.
    inside_bottom_right : int | None
        Rank of ``LabelPosition.INSIDE_BOTTOM_RIGHT``.
    below_left : int | None
        Rank of ``LabelPosition.BELOW_LEFT``.
    below_center : int | None
        Rank of ``LabelPosition.BELOW_CENTER``.
    below_right : int | None
        Rank of ``LabelPosition.BELOW_RIGHT``.

    Raises
    ------
    ValueError
        If every rank is None or two positions share a rank.
    """

    above_left: int | None = 1
    above_center: int | None = None
    above_right: int | None = 3
    inside_top_left: int | None = 2
    inside_top_right: int | None = 4
    inside_center: int | None = None
    inside_bottom_left: int | None = 6
    inside_bottom_right: int | None = 8
    below_left: int | None = 5
    below_center: int | None = None
    below_right: int | None = 7

    def __post_init__(self) -> None:
        ranks: list[int] = [rank for rank in self._ranks().values() if rank is not None]
        if not ranks:
            raise ValueError("at least one label position must have a rank.")
        if len(set(ranks)) != len(ranks):
            raise ValueError(f"label position ranks must be distinct. got {self}")

    @property
    def ordered_positions(self) -> tuple[LabelPosition, ...]:
        """
        Ranked positions, the most preferred first.
        """
        ranked: list[tuple[int, LabelPosition]] = [
            (rank, position) for position, rank in self._ranks().items() if rank is not None
        ]
        return tuple(position for _, position in sorted(ranked, key=lambda item: item[0]))

    def _ranks(self) -> dict[LabelPosition, int | None]:
        return {
            LabelPosition.ABOVE_LEFT: self.above_left,
            LabelPosition.ABOVE_CENTER: self.above_center,
            LabelPosition.ABOVE_RIGHT: self.above_right,
            LabelPosition.INSIDE_TOP_LEFT: self.inside_top_left,
            LabelPosition.INSIDE_TOP_RIGHT: self.inside_top_right,
            LabelPosition.INSIDE_CENTER: self.inside_center,
            LabelPosition.INSIDE_BOTTOM_LEFT: self.inside_bottom_left,
            LabelPosition.INSIDE_BOTTOM_RIGHT: self.inside_bottom_right,
            LabelPosition.BELOW_LEFT: self.below_left,
            LabelPosition.BELOW_CENTER: self.below_center,
            LabelPosition.BELOW_RIGHT: self.below_right,
        }
