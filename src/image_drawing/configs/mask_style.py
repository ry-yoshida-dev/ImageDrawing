from dataclasses import dataclass

from color.container import Hex

from ..styles import MaskStyle


@dataclass(frozen=True)
class MaskStyleConfig:
    """
    :class:`~image_drawing.MaskStyle` in plain values, for YAML or Hydra configs.

    The defaults build ``MaskStyle()``.

    Attributes
    ----------
    color : str
        Tint color as ``#rrggbb``.
    opacity : float
        Tint weight in ``[0, 1]``.
    outline_thickness : int
        Outline width in pixels; 0 draws none.
    """

    color: str = "#00ff00"
    opacity: float = 0.5
    outline_thickness: int = 0

    def build(self) -> MaskStyle:
        """
        Create the style.

        Returns
        -------
        MaskStyle
            The style.

        Raises
        ------
        ValueError
            If the color is not ``#rrggbb`` or the style rejects a value.
        """
        return MaskStyle(color=Hex(value=self.color), opacity=self.opacity, outline_thickness=self.outline_thickness)
