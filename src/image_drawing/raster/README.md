# raster

## Overview

Pixel-level helpers shared by the canvas and the backends.

## Components

| Component | Description |
| --------- | ----------- |
| [pixel_grid.py](./pixel_grid.py) | `PixelGrid`: rounding to pixel indices, halves upward. |
| [pixel_region.py](./pixel_region.py) | `PixelRegion`: blocks of pixels a drawing touches. |
| [tile_grid.py](./tile_grid.py) | `TileGrid`: square tiles over an image, selected by regions or masks and merged into few regions. |
| [layer_buffer.py](./layer_buffer.py) | `LayerBuffer`: copy of an image made and mixed back tile by tile, only where drawing happens. |
| [pixel_transform.py](./pixel_transform.py) | `PixelTransform`: mapping into offset, supersampled layers that keeps pixel centers. |
| [alpha_compositor.py](./alpha_compositor.py) | `AlphaCompositor`: blending layers, colored masks and per-pixel colors into buffers. |
| [mask_contours.py](./mask_contours.py) | `MaskContours`: boundaries of binary masks as closed polylines. |
