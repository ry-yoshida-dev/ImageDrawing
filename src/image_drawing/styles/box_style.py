from dataclasses import dataclass

from color import ColorContainer, ColorType

from .default_colors import GREEN
from .stroke_alignment import StrokeAlignment


@dataclass(frozen=True)
class BoxStyle:
    """
    Appearance of axis-aligned boxes.

    Attributes
    ----------
    color : ColorContainer[ColorType]
        Outline color, used for items without a color of their own; alpha is ignored.
    thickness : int
        Outline width in pixels; 0 draws no outline.
    alignment : StrokeAlignment
        Side of the box edges the outline is drawn on.
    opacity : float
        Weight of the outline in ``[0, 1]``.
    fill_opacity : float
        Weight of the fill in ``[0, 1]``; 0 draws no fill.
    fill_color : ColorContainer[ColorType] | None
        Fill color, or None to fill each box with its outline color.

    Raises
    ------
    ValueError
        If ``thickness`` is negative or an opacity is outside ``[0, 1]``.
    """

    color: ColorContainer[ColorType] = GREEN
    thickness: int = 2
    alignment: StrokeAlignment = StrokeAlignment.CENTER
    opacity: float = 1.0
    fill_opacity: float = 0.0
    fill_color: ColorContainer[ColorType] | None = None

    def __post_init__(self) -> None:
        if self.thickness < 0:
            raise ValueError(f"thickness must not be negative. got {self.thickness}")
        if not (0.0 <= self.opacity <= 1.0 and 0.0 <= self.fill_opacity <= 1.0):
            raise ValueError(f"opacity and fill_opacity must be in [0, 1]. got {self.opacity}, {self.fill_opacity}")
