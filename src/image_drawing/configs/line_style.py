from dataclasses import dataclass

from color.container import Hex

from ..styles import LineStyle


@dataclass(frozen=True)
class LineStyleConfig:
    """
    :class:`~image_drawing.LineStyle` in plain values, for YAML or Hydra configs.

    The defaults build ``LineStyle()``.

    Attributes
    ----------
    color : str
        Stroke color as ``#rrggbb``.
    thickness : int
        Stroke width in pixels.
    opacity : float
        Weight in ``[0, 1]``.
    """

    color: str = "#00ff00"
    thickness: int = 2
    opacity: float = 1.0

    def build(self) -> LineStyle:
        """
        Create the style.

        Returns
        -------
        LineStyle
            The style.

        Raises
        ------
        ValueError
            If the color is not ``#rrggbb`` or the style rejects a value.
        """
        return LineStyle(color=Hex(value=self.color), thickness=self.thickness, opacity=self.opacity)
