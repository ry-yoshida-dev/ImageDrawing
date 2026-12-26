from enum import Enum


class BoxShape(Enum):
    """
    Outline drawn around a box.
    """

    RECTANGLE = "rectangle"
    """The full outline."""
    CORNERS = "corners"
    """Only the four corners, as brackets, which frame the box without hiding the image along its edges."""
