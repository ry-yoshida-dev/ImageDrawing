from enum import Enum

import cv2


class OpenCVLineType(Enum):
    """
    Edge rendering of the OpenCV backend.
    """

    ANTIALIASED = "antialiased"
    EIGHT_CONNECTED = "eight_connected"
    FOUR_CONNECTED = "four_connected"

    @property
    def flag(self) -> int:
        """
        OpenCV ``lineType`` flag.
        """
        match self:
            case OpenCVLineType.ANTIALIASED:
                return cv2.LINE_AA
            case OpenCVLineType.EIGHT_CONNECTED:
                return cv2.LINE_8
            case OpenCVLineType.FOUR_CONNECTED:
                return cv2.LINE_4

    @property
    def fill_overreach(self) -> float:
        """
        How far, in pixels, OpenCV's polygon fill reaches beyond the true polygon edge.

        OpenCV fills every pixel whose center lies on or inside a polygon, which reaches half a pixel out; its
        anti-aliased fill adds a fringe that, measured on OpenCV 5.1, reaches about 0.69 pixels out. Strokes drawn
        as polygons are shrunk by this amount so that their width matches the stroke thickness.
        """
        match self:
            case OpenCVLineType.ANTIALIASED:
                return 0.69
            case OpenCVLineType.EIGHT_CONNECTED | OpenCVLineType.FOUR_CONNECTED:
                return 0.5
