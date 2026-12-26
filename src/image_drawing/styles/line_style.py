from dataclasses import dataclass

from color import ColorContainer, ColorType

from .default_colors import GREEN


@dataclass(frozen=True)
class LineStyle:
    """
    Appearance of segments and polylines; strokes have round caps and joins.

    Attributes
    ----------
    color : ColorContainer[ColorType]
        Stroke color, used for items without a color of their own; alpha is ignored.
    thickness : int
        Stroke width in pixels, used for items without a thickness of their own.
    opacity : float
        Weight of the strokes in ``[0, 1]``.

    Raises
    ------
    ValueError
        If ``thickness`` is not positive or ``opacity`` is outside ``[0, 1]``.
    """

    color: ColorContainer[ColorType] = GREEN
    thickness: int = 2
    opacity: float = 1.0

    def __post_init__(self) -> None:
        if self.thickness < 1:
            raise ValueError(f"thickness must be positive. got {self.thickness}")
        if not 0.0 <= self.opacity <= 1.0:
            raise ValueError(f"opacity must be in [0, 1]. got {self.opacity}")
