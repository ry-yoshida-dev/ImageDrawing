# image_drawing

## Overview

A `Canvas` over a NumPy or PIL image, drawing batched shapes and labels through a switchable backend and rendering
back to the input's kind of image.

## Components

| Component | Description |
| --------- | ----------- |
| [canvas.py](./canvas.py) | `Canvas`: opens an image, validates and batches every `draw_*` call, composites text and masks, and renders. |
| [drawing_backend.py](./drawing_backend.py) | `DrawingBackend`: picks a backend by name and creates its default drawer. |
| [drawer_config.py](./drawer_config.py) | `DrawerConfig`: backend choice and the settings of each backend, for YAML and Hydra configs. |
| [types.py](./types.py) | `Colors`: per-item colors as an RGB array or color containers. |
| [backends/](./backends/README.md) | `Drawer` and its Pillow and OpenCV implementations rasterizing shape batches. |
| [images/](./images/README.md) | `ChannelOrder` and the adapters between caller images and the drawing buffer. |
| [styles/](./styles/README.md) | Frozen style dataclasses, the enums they use, and the label style config. |
| [sizes/](./sizes/README.md) | Drawing sizes as ratios of the image or of each box. |
| [text/](./text/README.md) | Text rasterizer turning labels into coverage masks. |
| [layout/](./layout/README.md) | Box outline bands and label plate placement with overlap avoidance. |
| [shapes/](./shapes/README.md) | Validated shape batches a drawer rasterizes. |
| [raster/](./raster/README.md) | Pixel rounding, regions, tiles, alpha compositing and mask contours. |
| [config/](./config/README.md) | YAML presets of every style, the text rasterizer and every backend at their defaults. |
| [inputs/](./inputs/README.md) | Validation of caller colors, coordinates and per-item sizes. |
