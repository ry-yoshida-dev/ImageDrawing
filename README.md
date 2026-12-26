# ImageDrawing

## Overview

`image_drawing` overlays inference results on images through one interface: points, line segments, polylines, boxes,
text labels on plates, polygons, binary masks and whole-image blends, each batched with a typed style and optional
per-item colors, radii or thicknesses. Two backends draw with the same geometry, so switching between them changes
only anti-aliasing details; labels, boxes and masks come out identical.

| Backend | Anti-aliasing | Strength |
| --- | --- | --- |
| `PillowDrawer` (default) | Supersampling, configurable | Pure Pillow rasterization |
| `OpenCVDrawer` | Native, configurable line type | Speed |

Text is rasterized independently of the backend: `FreeTypeTextRasterizer` renders any script the font covers
(Japanese needs a CJK font file), and `HersheyTextRasterizer` uses OpenCV's ASCII-only stroke fonts, rejecting other
text unless a fallback rasterizer is set. Integer coordinates are pixel centers and both box edges are inclusive;
the full geometry rules are documented on [`Drawer`](src/image_drawing/backends/drawer.py).

## Installation

```bash
pip install git+https://github.com/ry-yoshida-dev/ImageDrawing.git
```

## Usage

```python
import numpy as np
from color.container import RGB_INT

from image_drawing import BoxAnchor, BoxStyle, Canvas, ChannelOrder, LabelStyle, LineStyle, OpenCVDrawer, PointStyle

canvas = Canvas.open(frame, channel_order=ChannelOrder.BGR, drawer=OpenCVDrawer())
canvas.draw_boxes(boxes_xyxy, BoxStyle(thickness=2, fill_opacity=0.15), colors=class_colors)
canvas.draw_labels(["person 0.92"], BoxAnchor.TOP_LEFT.points(boxes_xyxy), LabelStyle(), plate_colors=class_colors)
with canvas.layer(opacity=0.8) as skeleton:
    skeleton.draw_segments(keypoints[edges[:, 0]], keypoints[edges[:, 1]], LineStyle(thickness=3), colors=side_colors)
    skeleton.draw_points(keypoints, PointStyle(radius=4, border_color=RGB_INT(value=(255, 255, 255))))
drawing = canvas.render()  # a new BGR array; frame is unchanged
```

PIL images work the same way and render back to PIL images: `Canvas.open(pil_image).draw_points(points).render()`.
