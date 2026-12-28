# shapes

## Overview

Validated batches of one kind of shape, in canvas pixel coordinates and buffer channel order, that a `Drawer`
rasterizes, each knowing the pixels every item may touch.

## Components

| Component | Description |
| --------- | ----------- |
| [batch.py](./batch.py) | `ShapeBatch`: union of every batch type. |
| [disc.py](./disc.py) | `DiscBatch`: filled discs. |
| [ring.py](./ring.py) | `RingBatch`: circle outlines. |
| [segment.py](./segment.py) | `SegmentBatch`: line segments with round caps. |
| [polyline.py](./polyline.py) | `PolylineBatch`: open or closed polylines and their split into segments. |
| [polygon.py](./polygon.py) | `PolygonBatch`: filled polygons. |
| [rectangle.py](./rectangle.py) | `RectangleBatch`: filled rectangles with inclusive pixel bounds. |
