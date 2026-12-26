from dataclasses import dataclass

from color.container import Hex

from ..styles import PointStyle


@dataclass(frozen=True)
class PointStyleConfig:
    """
    :class:`~image_drawing.PointStyle` in plain values, for YAML or Hydra configs.

    The defaults build ``PointStyle()``.

    Attributes
    ----------
    color : str
        Marker color as ``#rrggbb``.
    radius : float
        Radius in pixels.
    is_filled : bool
        Whether markers are filled discs or rings.
    thickness : int
        Ring width in pixels.
    border_color : str | None
        Border color as ``#rrggbb``, or None for no border.
    border_thickness : int
        Border width in pixels.
    opacity : float
        Weight in ``[0, 1]``.
    """

    color: str = "#00ff00"
    radius: float = 3.0
    is_filled: bool = True
    thickness: int = 1
    border_color: str | None = None
    border_thickness: int = 1
    opacity: float = 1.0

    def build(self) -> PointStyle:
        """
        Create the style.

        Returns
        -------
        PointStyle
            The style.

        Raises
        ------
        ValueError
            If a color is not ``#rrggbb`` or the style rejects a value.
        """
        return PointStyle(
            color=Hex(value=self.color),
            radius=self.radius,
            is_filled=self.is_filled,
            thickness=self.thickness,
            border_color=None if self.border_color is None else Hex(value=self.border_color),
            border_thickness=self.border_thickness,
            opacity=self.opacity,
        )
