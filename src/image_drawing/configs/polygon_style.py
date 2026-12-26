from dataclasses import dataclass

from color.container import Hex

from ..styles import PolygonStyle


@dataclass(frozen=True)
class PolygonStyleConfig:
    """
    :class:`~image_drawing.PolygonStyle` in plain values, for YAML or Hydra configs.

    The defaults build ``PolygonStyle()``.

    Attributes
    ----------
    color : str
        Outline color as ``#rrggbb``.
    thickness : int
        Outline width in pixels; 0 draws none.
    opacity : float
        Outline weight in ``[0, 1]``.
    fill_opacity : float
        Fill weight in ``[0, 1]``.
    fill_color : str | None
        Fill color as ``#rrggbb``, or None for the outline color.
    """

    color: str = "#00ff00"
    thickness: int = 2
    opacity: float = 1.0
    fill_opacity: float = 0.4
    fill_color: str | None = None

    def build(self) -> PolygonStyle:
        """
        Create the style.

        Returns
        -------
        PolygonStyle
            The style.

        Raises
        ------
        ValueError
            If a color is not ``#rrggbb`` or the style rejects a value.
        """
        return PolygonStyle(
            color=Hex(value=self.color),
            thickness=self.thickness,
            opacity=self.opacity,
            fill_opacity=self.fill_opacity,
            fill_color=None if self.fill_color is None else Hex(value=self.fill_color),
        )
