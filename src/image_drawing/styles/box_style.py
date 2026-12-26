from dataclasses import dataclass

from color.container import Hex

from .default_colors import GREEN
from .stroke_alignment import StrokeAlignment


@dataclass(frozen=True)
class BoxStyle:
    """
    Appearance of axis-aligned boxes.

    Attributes
    ----------
    color : color.container.Hex
        Outline color, used for items without a color of their own.
    thickness : int
        Outline width in pixels; 0 draws no outline.
    alignment : StrokeAlignment
        Side of the box edges the outline is drawn on.
    opacity : float
        Weight of the outline in ``[0, 1]``.
    fill_opacity : float
        Weight of the fill in ``[0, 1]``; 0 draws no fill.
    is_filled_with_outline_color : bool
        Whether each box is filled with its own outline color, per-item colors included, instead of ``fill_color``.
    fill_color : color.container.Hex
        Fill color of every box when ``is_filled_with_outline_color`` is False.

    Raises
    ------
    ValueError
        If ``thickness`` is negative or an opacity is outside ``[0, 1]``.
    """

    color: Hex = GREEN
    thickness: int = 2
    alignment: StrokeAlignment = StrokeAlignment.CENTER
    opacity: float = 1.0
    fill_opacity: float = 0.0
    is_filled_with_outline_color: bool = True
    fill_color: Hex = GREEN

    def __post_init__(self) -> None:
        if self.thickness < 0:
            raise ValueError(f"thickness must not be negative. got {self.thickness}")
        if not (0.0 <= self.opacity <= 1.0 and 0.0 <= self.fill_opacity <= 1.0):
            raise ValueError(f"opacity and fill_opacity must be in [0, 1]. got {self.opacity}, {self.fill_opacity}")
