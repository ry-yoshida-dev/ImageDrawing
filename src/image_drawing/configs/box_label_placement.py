from dataclasses import dataclass

from ..styles import DEFAULT_LABEL_POSITIONS, BoxLabelPlacement, LabelOverlapAvoidance, LabelPosition


@dataclass(frozen=True)
class BoxLabelPlacementConfig:
    """
    :class:`~image_drawing.BoxLabelPlacement` in plain values, for YAML or Hydra configs.

    The defaults build ``BoxLabelPlacement()``.

    Attributes
    ----------
    positions : tuple[str, ...]
        :class:`~image_drawing.LabelPosition` values, the most preferred first, such as ``["above_left"]``.
    avoidance : LabelOverlapAvoidance
        How labels avoid each other, written by value, such as ``"iterated"``.
    margin : int
        Gap in pixels between a position's anchor point and the plate.
    is_clamped : bool
        Whether plates leaving the image are shifted inside it.
    """

    positions: tuple[str, ...] = tuple(position.value for position in DEFAULT_LABEL_POSITIONS)
    avoidance: LabelOverlapAvoidance = LabelOverlapAvoidance.GREEDY
    margin: int = 0
    is_clamped: bool = True

    def build(self) -> BoxLabelPlacement:
        """
        Create the placement.

        Returns
        -------
        BoxLabelPlacement
            The placement.

        Raises
        ------
        ValueError
            If a position is unknown, or the placement rejects a value.
        """
        return BoxLabelPlacement(
            positions=tuple(LabelPosition(position) for position in self.positions),
            avoidance=self.avoidance,
            margin=self.margin,
            is_clamped=self.is_clamped,
        )
