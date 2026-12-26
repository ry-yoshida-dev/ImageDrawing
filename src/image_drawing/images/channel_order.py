from enum import Enum


class ChannelOrder(Enum):
    """
    Order of the three color channels of an image array.
    """

    RGB = "rgb"
    BGR = "bgr"
