from .disc import DiscBatch
from .polygon import PolygonBatch
from .polyline import PolylineBatch
from .rectangle import RectangleBatch
from .ring import RingBatch
from .segment import SegmentBatch

type ShapeBatch = DiscBatch | RingBatch | SegmentBatch | PolylineBatch | PolygonBatch | RectangleBatch
"""Batch of shapes of one kind that a drawer rasterizes."""
