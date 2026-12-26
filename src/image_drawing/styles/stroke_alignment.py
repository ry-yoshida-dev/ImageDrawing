from enum import Enum


class StrokeAlignment(Enum):
    """
    Side of a box edge its outline is drawn on.
    """

    CENTER = "center"
    """Centered on the edge; an even thickness puts the extra pixel outside."""
    INSIDE = "inside"
    """Within the box, so the outline never leaves the box."""
    OUTSIDE = "outside"
    """Around the box, so the outline never hides the boxed pixels."""
