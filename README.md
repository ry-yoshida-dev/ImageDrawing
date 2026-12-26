# ImageDrawing

## Overview

`image_drawing` overlays inference results on images through one interface: points, line segments, polylines, boxes,
text labels on plates, polygons, binary masks and whole-image blends, each batched with a typed style and optional
per-item colors, radii or thicknesses. Two backends draw with the same geometry, so switching between them changes
only anti-aliasing details; labels, boxes and masks come out identical. Drawing cost follows the drawn area, not the
image size: translucent calls and layers copy and mix only the pixel blocks their shapes touch.

Box labels pick one of several positions around their box (above, inside, below; left or right) so that they stay
inside the image and clear of each other and of labels drawn earlier, in priority order (`LabelOverlapAvoidance`:
`NONE`, `GREEDY` or `ITERATED`), and can choose dark or light text per plate by WCAG contrast.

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
from color import ReadableTextColor
from color.container import RGB_INT

from image_drawing import BoxStyle, Canvas, ChannelOrder, LabelStyle, LineStyle, OpenCVDrawer, PointStyle

canvas = Canvas.open(frame, channel_order=ChannelOrder.BGR, drawer=OpenCVDrawer())
canvas.draw_boxes(boxes_xyxy, BoxStyle(thickness=2, fill_opacity=0.15), colors=class_colors)
labels = LabelStyle(contrast_text_color=ReadableTextColor())
canvas.draw_box_labels(texts, boxes_xyxy, labels, plate_colors=class_colors, priorities=scores)
with canvas.layer(opacity=0.8) as skeleton:
    skeleton.draw_segments(keypoints[edges[:, 0]], keypoints[edges[:, 1]], LineStyle(thickness=3), colors=side_colors)
    skeleton.draw_points(keypoints, PointStyle(radius=4, border_color=RGB_INT(value=(255, 255, 255))))
drawing = canvas.render()  # a new BGR array; frame is unchanged
```

PIL images work the same way and render back to PIL images: `Canvas.open(pil_image).draw_points(points).render()`.

Styles, label placement and the backend can also come from YAML or Hydra configs: the dataclasses in
[`image_drawing.configs`](src/image_drawing/configs/README.md) hold plain values (hex colors, enum values, numbers),
build with `DataclassInitializer` or `DictConfigHandler`, and turn into the runtime objects with `build()`.
