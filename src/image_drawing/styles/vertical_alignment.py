from enum import Enum


class VerticalAlignment(Enum):
    """
    Which part of a label sits at the anchor vertically.
    """

    TOP = "top"
    """Top edge at the anchor, so the label hangs below it."""
    MIDDLE = "middle"
    """Centered on the anchor."""
    BOTTOM = "bottom"
    """Bottom edge at the anchor, so the label stands above it."""
