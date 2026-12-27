from dataclasses import dataclass

import numpy as np
import numpy.typing as npt
from array_type import Float64Array, Int64Array
from color.container import Hex

from ..inputs import CoordinateValidator
from ..raster import PixelRounder
from .box_shape import BoxShape
from .default_colors import GREEN
from .stroke_alignment import StrokeAlignment


@dataclass(frozen=True)
class BoxStyle:
    """
    Appearance of axis-aligned boxes.

    Attributes
    ----------
    color : color.container.Hex
        Outline color, used for items without a color of their own.
    thickness : int
        Outline width in pixels, used for items without a thickness of their own; 0 draws no outline.
    alignment : StrokeAlignment
        Side of the box edges the outline is drawn on.
    shape : BoxShape
        Full outline or corner brackets.
    corner_length : float
        Length of each bracket arm for ``BoxShape.CORNERS``, as a fraction in ``(0, 0.5]`` of the shorter side of
        the outline's outer bounds; arms are at least as long as the outline is thick.
    opacity : float
        Weight of the outline in ``[0, 1]``.
    fill_opacity : float
        Weight of the fill in ``[0, 1]``; 0 draws no fill.
    is_filled_with_outline_color : bool
        Whether each box is filled with its own outline color, per-item colors included, instead of ``fill_color``.
    fill_color : color.container.Hex
        Fill color of every box when ``is_filled_with_outline_color`` is False.

    Raises
    ------
    ValueError
        If ``thickness`` is negative, ``corner_length`` is outside ``(0, 0.5]`` or an opacity is outside ``[0, 1]``.
    """

    color: Hex = GREEN
    thickness: int = 2
    alignment: StrokeAlignment = StrokeAlignment.CENTER
    shape: BoxShape = BoxShape.RECTANGLE
    corner_length: float = 0.25
    opacity: float = 1.0
    fill_opacity: float = 0.0
    is_filled_with_outline_color: bool = True
    fill_color: Hex = GREEN

    def __post_init__(self) -> None:
        if self.thickness < 0:
            raise ValueError(f"thickness must not be negative. got {self.thickness}")
        if not 0.0 < self.corner_length <= 0.5:
            raise ValueError(f"corner_length must be in (0, 0.5]. got {self.corner_length}")
        if not (0.0 <= self.opacity <= 1.0 and 0.0 <= self.fill_opacity <= 1.0):
            raise ValueError(f"opacity and fill_opacity must be in [0, 1]. got {self.opacity}, {self.fill_opacity}")

    def outer_bounds(self, boxes: npt.ArrayLike, *, thicknesses: npt.ArrayLike | None = None) -> Int64Array:
        """
        Inclusive pixel bounds of the outlines this style draws around boxes, as ``Canvas.draw_boxes`` draws them.

        Pass them to ``Canvas.draw_box_labels`` to make each label plate flush with its box's outline.

        Parameters
        ----------
        boxes : numpy.typing.ArrayLike
            Finite boxes as (x_min, y_min, x_max, y_max), shape (N, 4), rounded to pixels as ``Canvas.draw_boxes``
            does.
        thicknesses : numpy.typing.ArrayLike | None, optional
            Integer outline width of each box, shape (N,), overriding ``thickness``; 0 means no outline.

        Returns
        -------
        Int64Array
            Bounds (x_min, y_min, x_max, y_max) grown by each outline's outward extent, shape (N, 4).

        Raises
        ------
        TypeError
            If ``thicknesses`` are not integers.
        ValueError
            If a shape is wrong, a coordinate is not finite or a thickness is negative.
        """
        values: Float64Array = CoordinateValidator.rows(boxes, 4, "boxes")
        if not bool(np.isfinite(values).all()):
            raise ValueError("boxes must be finite.")
        count: int = len(values)
        widths: Int64Array = CoordinateValidator.thicknesses(thicknesses, self.thickness, count, is_zero_allowed=True)
        outward: Int64Array = self.alignment.outward(widths)
        offsets: Int64Array = np.stack([-outward, -outward, outward, outward], axis=1).astype(np.int64)
        bounds: Int64Array = (PixelRounder.round(values) + offsets).astype(np.int64)
        return bounds
