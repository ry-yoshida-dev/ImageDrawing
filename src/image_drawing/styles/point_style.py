from dataclasses import dataclass

from color.container import Hex

from .default_colors import BLACK, GREEN


@dataclass(frozen=True)
class PointStyle:
    """
    Appearance of point markers.

    Attributes
    ----------
    color : color.container.Hex
        Marker color, used for items without a color of their own.
    radius : float
        Marker radius in pixels; radius 0 is a single pixel.
    is_filled : bool
        Whether markers are filled discs rather than circle outlines.
    thickness : int
        Outline width in pixels for markers that are not filled.
    border_color : color.container.Hex
        Color of the border drawn on the inner side of each marker's edge.
    border_thickness : int
        Border width in pixels; 0 draws no border.
    opacity : float
        Weight of the markers in ``[0, 1]``.

    Raises
    ------
    ValueError
        If ``radius`` or ``border_thickness`` is negative, ``thickness`` is not positive, or ``opacity`` is outside
        ``[0, 1]``.
    """

    color: Hex = GREEN
    radius: float = 3.0
    is_filled: bool = True
    thickness: int = 1
    border_color: Hex = BLACK
    border_thickness: int = 0
    opacity: float = 1.0

    def __post_init__(self) -> None:
        if self.radius < 0.0:
            raise ValueError(f"radius must not be negative. got {self.radius}")
        if self.thickness < 1:
            raise ValueError(f"thickness must be positive. got {self.thickness}")
        if self.border_thickness < 0:
            raise ValueError(f"border_thickness must not be negative. got {self.border_thickness}")
        if not 0.0 <= self.opacity <= 1.0:
            raise ValueError(f"opacity must be in [0, 1]. got {self.opacity}")
