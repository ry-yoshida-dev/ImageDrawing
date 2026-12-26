from dataclasses import dataclass

from array_type import Int64Array, UInt8Array

from ..raster import PixelRegion


@dataclass(frozen=True, eq=False)
class RectanglePrimitive:
    """
    Filled axis-aligned rectangles given by inclusive pixel bounds, drawn identically by every backend.

    Attributes
    ----------
    rectangles : Int64Array
        Inclusive (x_min, y_min, x_max, y_max) pixel bounds, shape (N, 4), with ``x_min <= x_max`` and
        ``y_min <= y_max``.
    colors : UInt8Array
        Colors in the channel order of the target, shape (N, 3).

    Raises
    ------
    ValueError
        If the shapes disagree or a rectangle has a minimum above its maximum.
    """

    rectangles: Int64Array
    colors: UInt8Array

    def __post_init__(self) -> None:
        count: int = self.rectangles.shape[0]
        if self.rectangles.shape != (count, 4) or self.colors.shape != (count, 3):
            raise ValueError(
                f"rectangles and colors must have shapes (N, 4), (N, 3). got {self.rectangles.shape}, "
                + f"{self.colors.shape}"
            )
        if bool((self.rectangles[:, 2] < self.rectangles[:, 0]).any()) or bool(
            (self.rectangles[:, 3] < self.rectangles[:, 1]).any()
        ):
            raise ValueError("every rectangle must have x_min <= x_max and y_min <= y_max.")

    def region(self) -> PixelRegion | None:
        """
        Pixels the rectangles cover.

        Returns
        -------
        PixelRegion | None
            The region, or None when there is no rectangle.
        """
        if self.rectangles.shape[0] == 0:
            return None
        return PixelRegion(
            x_start=int(self.rectangles[:, 0].min()),
            y_start=int(self.rectangles[:, 1].min()),
            x_stop=int(self.rectangles[:, 2].max()) + 1,
            y_stop=int(self.rectangles[:, 3].max()) + 1,
        )
