from dataclasses import dataclass

from color.container import Hex

from ..styles import BoxStyle, StrokeAlignment


@dataclass(frozen=True)
class BoxStyleConfig:
    """
    :class:`~image_drawing.BoxStyle` in plain values, for YAML or Hydra configs.

    The defaults build ``BoxStyle()``.

    Attributes
    ----------
    color : str
        Outline color as ``#rrggbb``.
    thickness : int
        Outline width in pixels; 0 draws none.
    alignment : StrokeAlignment
        Side of the box edges the outline is drawn on, written by value, such as ``"inside"``.
    opacity : float
        Outline weight in ``[0, 1]``.
    fill_opacity : float
        Fill weight in ``[0, 1]``.
    fill_color : str | None
        Fill color as ``#rrggbb``, or None for the outline color.
    """

    color: str = "#00ff00"
    thickness: int = 2
    alignment: StrokeAlignment = StrokeAlignment.CENTER
    opacity: float = 1.0
    fill_opacity: float = 0.0
    fill_color: str | None = None

    def build(self) -> BoxStyle:
        """
        Create the style.

        Returns
        -------
        BoxStyle
            The style.

        Raises
        ------
        ValueError
            If a color is not ``#rrggbb`` or the style rejects a value.
        """
        return BoxStyle(
            color=Hex(value=self.color),
            thickness=self.thickness,
            alignment=self.alignment,
            opacity=self.opacity,
            fill_opacity=self.fill_opacity,
            fill_color=None if self.fill_color is None else Hex(value=self.fill_color),
        )
