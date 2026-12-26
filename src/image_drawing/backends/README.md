# backends

## Overview

Rendering backends that rasterize shape batches into a NumPy image with shared geometry rules.

## Components

| Component | Description |
| --------- | ----------- |
| [drawer.py](./drawer.py) | `Drawer`: abstract backend; validates the target, finds the touched pixels and documents the geometry rules. |
| [drawers/](./drawers/README.md) | Pillow and OpenCV implementations. |
| [opencv_line_type.py](./opencv_line_type.py) | `OpenCVLineType`: edge rendering of the OpenCV backend and its measured fill overreach. |
| [stroke_outline.py](./stroke_outline.py) | `StrokeOutline`: capsule and circle polygons for strokes filled as polygons. |
