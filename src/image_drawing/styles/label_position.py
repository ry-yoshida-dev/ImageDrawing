from enum import Enum

from .horizontal_alignment import HorizontalAlignment
from .vertical_alignment import VerticalAlignment


class LabelPosition(Enum):
    """
    Place of a label plate relative to the box it belongs to.

    Outside positions put the plate's edge on the box edge, so the plate and the box share one row of pixels, as a
    label sits flush on a box outline; inside positions hang the plate inside the box from its corner.
    """

    ABOVE_LEFT = "above_left"
    """Above the box, left edges aligned."""
    ABOVE_CENTER = "above_center"
    """Above the box, centered."""
    ABOVE_RIGHT = "above_right"
    """Above the box, right edges aligned."""
    INSIDE_TOP_LEFT = "inside_top_left"
    """Inside the box, in its top-left corner."""
    INSIDE_TOP_RIGHT = "inside_top_right"
    """Inside the box, in its top-right corner."""
    INSIDE_CENTER = "inside_center"
    """Centered on the box."""
    INSIDE_BOTTOM_LEFT = "inside_bottom_left"
    """Inside the box, in its bottom-left corner."""
    INSIDE_BOTTOM_RIGHT = "inside_bottom_right"
    """Inside the box, in its bottom-right corner."""
    BELOW_LEFT = "below_left"
    """Below the box, left edges aligned."""
    BELOW_CENTER = "below_center"
    """Below the box, centered."""
    BELOW_RIGHT = "below_right"
    """Below the box, right edges aligned."""

    @property
    def anchor_fractions(self) -> tuple[float, float]:
        """
        Point of the box the plate is placed at, as fractions of the box width and height.
        """
        match self:
            case LabelPosition.ABOVE_LEFT | LabelPosition.INSIDE_TOP_LEFT:
                return (0.0, 0.0)
            case LabelPosition.ABOVE_CENTER:
                return (0.5, 0.0)
            case LabelPosition.ABOVE_RIGHT | LabelPosition.INSIDE_TOP_RIGHT:
                return (1.0, 0.0)
            case LabelPosition.INSIDE_CENTER:
                return (0.5, 0.5)
            case LabelPosition.INSIDE_BOTTOM_LEFT | LabelPosition.BELOW_LEFT:
                return (0.0, 1.0)
            case LabelPosition.BELOW_CENTER:
                return (0.5, 1.0)
            case LabelPosition.INSIDE_BOTTOM_RIGHT | LabelPosition.BELOW_RIGHT:
                return (1.0, 1.0)

    @property
    def horizontal(self) -> HorizontalAlignment:
        """
        Part of the plate placed at the anchor point horizontally.
        """
        match self:
            case (
                LabelPosition.ABOVE_LEFT
                | LabelPosition.INSIDE_TOP_LEFT
                | LabelPosition.INSIDE_BOTTOM_LEFT
                | LabelPosition.BELOW_LEFT
            ):
                return HorizontalAlignment.LEFT
            case LabelPosition.ABOVE_CENTER | LabelPosition.INSIDE_CENTER | LabelPosition.BELOW_CENTER:
                return HorizontalAlignment.CENTER
            case (
                LabelPosition.ABOVE_RIGHT
                | LabelPosition.INSIDE_TOP_RIGHT
                | LabelPosition.INSIDE_BOTTOM_RIGHT
                | LabelPosition.BELOW_RIGHT
            ):
                return HorizontalAlignment.RIGHT

    @property
    def vertical(self) -> VerticalAlignment:
        """
        Part of the plate placed at the anchor point vertically.
        """
        match self:
            case (
                LabelPosition.ABOVE_LEFT
                | LabelPosition.ABOVE_CENTER
                | LabelPosition.ABOVE_RIGHT
                | LabelPosition.INSIDE_BOTTOM_LEFT
                | LabelPosition.INSIDE_BOTTOM_RIGHT
            ):
                return VerticalAlignment.BOTTOM
            case LabelPosition.INSIDE_CENTER:
                return VerticalAlignment.MIDDLE
            case (
                LabelPosition.INSIDE_TOP_LEFT
                | LabelPosition.INSIDE_TOP_RIGHT
                | LabelPosition.BELOW_LEFT
                | LabelPosition.BELOW_CENTER
                | LabelPosition.BELOW_RIGHT
            ):
                return VerticalAlignment.TOP
