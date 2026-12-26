# ImageDrawing

## Overview

`image_drawing` overlays inference results on images through one interface: points, line segments, polylines, boxes,
text labels on plates, polygons, binary masks and whole-image blends, each batched with a typed style and optional
per-item colors, radii, thicknesses or opacities. Boxes are full outlines or corner brackets. Two backends draw with the same geometry, so switching between them changes
only anti-aliasing details; labels, boxes and masks come out identical. Drawing cost follows the drawn area, not the
image size: translucent calls and layers copy and mix only the pixel blocks their shapes touch.

Box labels pick one of several positions around their box (above, inside, below; left or right) so that they stay
inside the image and clear of each other and of labels drawn earlier, in priority order (`LabelOverlapAvoidance`:
`NONE`, `GREEDY` or `ITERATED`), and can choose dark or light text per plate by WCAG contrast. Labels of one call
may have their own text size and plate padding each; they share one font, resized and cached per size, and are placed
together in one priority order.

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
from color.container import Hex

from image_drawing import (
    BoxStyle,
    Canvas,
    ChannelOrder,
    LabelStyle,
    LineStyle,
    OpenCVDrawer,
    PointStyle,
    StrokeAlignment,
)

canvas = Canvas.open(frame, channel_order=ChannelOrder.BGR, drawer=OpenCVDrawer())
box_style = BoxStyle(alignment=StrokeAlignment.OUTSIDE, fill_opacity=0.15)
canvas.draw_boxes(boxes_xyxy, box_style, colors=class_colors, thicknesses=line_widths, opacities=scores)
labels = LabelStyle(contrast_text_color=ReadableTextColor())
canvas.draw_box_labels(
    texts,
    box_style.outer_bounds(boxes_xyxy, thicknesses=line_widths),  # plates flush with the outlines
    labels,
    plate_colors=class_colors,
    priorities=scores,
    text_sizes=font_sizes,  # one size per label, placed in one pass
    paddings=np.stack([font_sizes * 2 // 5, font_sizes // 5], axis=1),
)
with canvas.layer(opacity=0.8) as skeleton:
    skeleton.draw_segments(keypoints[edges[:, 0]], keypoints[edges[:, 1]], LineStyle(thickness=3), colors=side_colors)
    skeleton.draw_points(keypoints, PointStyle(radius=4, border_color=Hex(value="#ffffff"), border_thickness=1))
drawing = canvas.render()  # a new BGR array; frame is unchanged
```

PIL images work the same way and render back to PIL images: `Canvas.open(pil_image).draw_points(points).render()`.

The point, line, box, polygon and mask styles build from YAML or Hydra sections directly with `DataclassInitializer` or
`DictConfigHandler`; colors are written as `{value: '#rrggbb'}`. The label style, text rasterizer and backend, which
choose among implementations, build through `LabelStyleConfig`, `TextRasterizerConfig` and `DrawerConfig`.

```yaml
drawing:
  drawer: {backend: opencv, opencv: {block_size: 32}}
  boxes: {thickness: 3, fill_opacity: 0.15}
  label:
    rasterizer: {size: 20, font_path: /fonts/NotoSansCJK-Bold.ttc}
    plate: {opacity: 0.85}
    is_text_color_by_contrast: true
    contrast_text_color: {dark: {value: '#101010'}, minimum_light_contrast: 4.5}
    box_placement:
      avoidance: iterated
      # A rank per position, the lowest preferred; null rules a position out, unlisted ones keep their defaults.
      ranks: {inside_top_left: 1, above_left: 2, above_right: null, inside_top_right: null,
              below_left: null, inside_bottom_left: null, below_right: null, inside_bottom_right: null}
```

```python
handler = DictConfigHandler(cfg)
drawer = handler.build_dataclass(DrawerConfig, "drawing.drawer").build()
box_style = handler.build_dataclass(BoxStyle, "drawing.boxes")
label_style = handler.build_dataclass(LabelStyleConfig, "drawing.label").build()
```
