from enum import Enum


class HorizontalAlignment(Enum):
    """
    Which part of a label sits at the anchor horizontally.
    """

    LEFT = "left"
    """Left edge at the anchor, so the label extends to the right."""
    CENTER = "center"
    """Centered on the anchor."""
    RIGHT = "right"
    """Right edge at the anchor, so the label extends to the left."""
