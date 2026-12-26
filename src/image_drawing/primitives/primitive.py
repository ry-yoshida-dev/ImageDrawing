from .disc import DiscPrimitive
from .polygon import PolygonPrimitive
from .polyline import PolylinePrimitive
from .rectangle import RectanglePrimitive
from .ring import RingPrimitive
from .segment import SegmentPrimitive

type Primitive = (
    DiscPrimitive | RingPrimitive | SegmentPrimitive | PolylinePrimitive | PolygonPrimitive | RectanglePrimitive
)
"""Batch of shapes of one kind that a drawer rasterizes."""
