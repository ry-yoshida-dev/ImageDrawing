# raster

## Overview

Pixel-level helpers shared by the canvas and the backends.

## Components

| Component | Description |
| --------- | ----------- |
| [pixel_rounder.py](./pixel_rounder.py) | `PixelRounder`: rounding to pixel indices, halves upward. |
| [pixel_region.py](./pixel_region.py) | `PixelRegion`: blocks of pixels a drawing touches. |
| [tile_grid.py](./tile_grid.py) | `TileGrid`: square tiles over an image, selected by regions and merged into few regions. |
| [pixel_transform.py](./pixel_transform.py) | `PixelTransform`: mapping into offset, supersampled layers that keeps pixel centers. |
| [alpha_compositor.py](./alpha_compositor.py) | `AlphaCompositor`: blending layers, colored masks and per-pixel colors into buffers. |
| [mask_contour_extractor.py](./mask_contour_extractor.py) | `MaskContourExtractor`: boundaries of binary masks as closed polylines. |
