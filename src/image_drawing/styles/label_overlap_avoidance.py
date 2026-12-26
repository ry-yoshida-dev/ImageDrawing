from enum import Enum


class LabelOverlapAvoidance(Enum):
    """
    How labels are kept from covering each other.

    Every strategy is deterministic: the same labels in the same order always get the same places.
    """

    NONE = "none"
    """Each label takes its first position that fits inside the image, whatever it covers."""
    GREEDY = "greedy"
    """Labels are placed one by one in priority order, each where it covers the least of the labels placed before."""
    ITERATED = "iterated"
    """Greedy placement, then passes moving each label to where it covers the least of all others while that helps."""
