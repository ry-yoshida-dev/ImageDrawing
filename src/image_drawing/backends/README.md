# backends

## Overview

Rendering backends that rasterize shape batches into a NumPy image with shared geometry rules.

## Components

| Component | Description |
| --------- | ----------- |
| [drawer.py](./drawer.py) | `Drawer`: abstract backend; validates the target, finds the touched pixels and documents the geometry rules. |
| [drawers/](./drawers/README.md) | Pillow and OpenCV implementations. |
| [stroke_outline_builder.py](./stroke_outline_builder.py) | `StrokeOutlineBuilder`: capsule and circle polygons for strokes filled as polygons. |
