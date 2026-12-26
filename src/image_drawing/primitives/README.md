# primitives

## Overview

Validated batches of one kind of shape, in canvas pixel coordinates and buffer channel order, that a `Drawer`
rasterizes, each knowing the pixels every item may touch.

## Components

| Component | Description |
| --------- | ----------- |
| [primitive.py](./primitive.py) | `Primitive`: union of every batch type. |
| [disc.py](./disc.py) | `DiscPrimitive`: filled discs. |
| [ring.py](./ring.py) | `RingPrimitive`: circle outlines. |
| [segment.py](./segment.py) | `SegmentPrimitive`: line segments with round caps. |
| [polyline.py](./polyline.py) | `PolylinePrimitive`: open or closed polylines and their split into segments. |
| [polygon.py](./polygon.py) | `PolygonPrimitive`: filled polygons. |
| [rectangle.py](./rectangle.py) | `RectanglePrimitive`: filled rectangles with inclusive pixel bounds. |
