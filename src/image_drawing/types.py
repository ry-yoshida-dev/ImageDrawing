from collections.abc import Sequence

from array_type import UInt8Array
from color import ColorContainer, ColorType

type Colors = UInt8Array | Sequence[ColorContainer[ColorType]]
"""Per-item colors: RGB ``uint8`` array of shape (N, 3), or one color container per item."""
