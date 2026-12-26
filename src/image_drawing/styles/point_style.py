from dataclasses import dataclass

from color import ColorContainer, ColorType

from .default_colors import GREEN


@dataclass(frozen=True)
class PointStyle:
    """
    Appearance of point markers.

    Attributes
    ----------
    color : ColorContainer[ColorType]
        Marker color, used for items without a color of their own; alpha is ignored.
    radius : float
        Marker radius in pixels; radius 0 is a single pixel.
    is_filled : bool
        Whether markers are filled discs rather than circle outlines.
    thickness : int
        Outline width in pixels for markers that are not filled.
    border_color : ColorContainer[ColorType] | None
        Color of a border drawn on the inner side of each marker's edge, or None for no border.
    border_thickness : int
        Border width in pixels.
    opacity : float
        Weight of the markers in ``[0, 1]``.

    Raises
    ------
    ValueError
        If ``radius`` is negative, a thickness is not positive, or ``opacity`` is outside ``[0, 1]``.
    """

    color: ColorContainer[ColorType] = GREEN
    radius: float = 3.0
    is_filled: bool = True
    thickness: int = 1
    border_color: ColorContainer[ColorType] | None = None
    border_thickness: int = 1
    opacity: float = 1.0

    def __post_init__(self) -> None:
        if self.radius < 0.0:
            raise ValueError(f"radius must not be negative. got {self.radius}")
        if self.thickness < 1 or self.border_thickness < 1:
            raise ValueError(
                f"thickness and border_thickness must be positive. got {self.thickness}, {self.border_thickness}"
            )
        if not 0.0 <= self.opacity <= 1.0:
            raise ValueError(f"opacity must be in [0, 1]. got {self.opacity}")
