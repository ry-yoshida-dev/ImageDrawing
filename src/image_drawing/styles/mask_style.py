from dataclasses import dataclass

from color.container import Hex

from .default_colors import GREEN


@dataclass(frozen=True)
class MaskStyle:
    """
    Appearance of binary masks.

    Attributes
    ----------
    color : color.container.Hex
        Tint color, used for masks without a color of their own.
    opacity : float
        Weight of the tint in ``[0, 1]``.
    outline_thickness : int
        Width in pixels of an outline along the mask boundaries, drawn opaque in the mask color; 0 draws none.
    is_overlap_blended : bool
        Whether each mask is blended over the masks before it, so that all masks covering a pixel stay visible there,
        such as nested regions. Otherwise the last mask covering a pixel is the only one that tints it.

    Raises
    ------
    ValueError
        If ``opacity`` is outside ``[0, 1]`` or ``outline_thickness`` is negative.
    """

    color: Hex = GREEN
    opacity: float = 0.5
    outline_thickness: int = 0
    is_overlap_blended: bool = False

    def __post_init__(self) -> None:
        if not 0.0 <= self.opacity <= 1.0:
            raise ValueError(f"opacity must be in [0, 1]. got {self.opacity}")
        if self.outline_thickness < 0:
            raise ValueError(f"outline_thickness must not be negative. got {self.outline_thickness}")
