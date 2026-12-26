from enum import Enum

import cv2


class HersheyFontFace(Enum):
    """
    Stroke fonts built into OpenCV; they cover printable ASCII only.
    """

    SIMPLEX = "simplex"
    PLAIN = "plain"
    DUPLEX = "duplex"
    COMPLEX = "complex"
    TRIPLEX = "triplex"
    COMPLEX_SMALL = "complex_small"
    SCRIPT_SIMPLEX = "script_simplex"
    SCRIPT_COMPLEX = "script_complex"

    @property
    def flag(self) -> int:
        """
        OpenCV ``fontFace`` flag.
        """
        match self:
            case HersheyFontFace.SIMPLEX:
                return cv2.FONT_HERSHEY_SIMPLEX
            case HersheyFontFace.PLAIN:
                return cv2.FONT_HERSHEY_PLAIN
            case HersheyFontFace.DUPLEX:
                return cv2.FONT_HERSHEY_DUPLEX
            case HersheyFontFace.COMPLEX:
                return cv2.FONT_HERSHEY_COMPLEX
            case HersheyFontFace.TRIPLEX:
                return cv2.FONT_HERSHEY_TRIPLEX
            case HersheyFontFace.COMPLEX_SMALL:
                return cv2.FONT_HERSHEY_COMPLEX_SMALL
            case HersheyFontFace.SCRIPT_SIMPLEX:
                return cv2.FONT_HERSHEY_SCRIPT_SIMPLEX
            case HersheyFontFace.SCRIPT_COMPLEX:
                return cv2.FONT_HERSHEY_SCRIPT_COMPLEX
