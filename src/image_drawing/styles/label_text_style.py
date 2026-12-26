from dataclasses import dataclass

from color.container import Hex

from .default_colors import BLACK, WHITE


@dataclass(frozen=True)
class LabelTextStyle:
    """
    Appearance of the text of labels.

    Attributes
    ----------
    color : color.container.Hex
        Text color, used for labels without a text color of their own.
    outline_color : color.container.Hex
        Color of the outline around the glyphs.
    outline_width : int
        Outline width in pixels; 0 draws none.

    Raises
    ------
    ValueError
        If ``outline_width`` is negative.
    """

    color: Hex = WHITE
    outline_color: Hex = BLACK
    outline_width: int = 0

    def __post_init__(self) -> None:
        if self.outline_width < 0:
            raise ValueError(f"outline_width must not be negative. got {self.outline_width}")
