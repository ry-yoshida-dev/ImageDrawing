from dataclasses import dataclass

from color.container import Hex

from .default_colors import BLACK


@dataclass(frozen=True)
class LabelPlateStyle:
    """
    Appearance of the background plates of labels.

    Attributes
    ----------
    color : color.container.Hex
        Plate color, used for labels without a plate color of their own.
    opacity : float
        Weight of the plate in ``[0, 1]``; 0 draws no plate.
    horizontal_padding : int
        Pixels between the text and the left and right plate edges.
    vertical_padding : int
        Pixels between the text and the top and bottom plate edges.

    Raises
    ------
    ValueError
        If ``opacity`` is outside ``[0, 1]`` or a padding is negative.
    """

    color: Hex = BLACK
    opacity: float = 1.0
    horizontal_padding: int = 4
    vertical_padding: int = 2

    def __post_init__(self) -> None:
        if not 0.0 <= self.opacity <= 1.0:
            raise ValueError(f"opacity must be in [0, 1]. got {self.opacity}")
        if self.horizontal_padding < 0 or self.vertical_padding < 0:
            raise ValueError(
                "horizontal_padding and vertical_padding must not be negative. got "
                + f"{self.horizontal_padding}, {self.vertical_padding}"
            )
