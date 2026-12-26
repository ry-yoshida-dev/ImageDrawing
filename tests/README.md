# tests

## Overview

Unit tests run against both backends through the `drawer` fixture.

## Components

| Component | Description |
| --------- | ----------- |
| [conftest.py](./conftest.py) | `drawer` fixture over both backends, a textured test image and a blank-image helper. |
| [test_canvas_io.py](./test_canvas_io.py) | Array and PIL input and output, in-place drawing, input never mutated, channel orders and image validation. |
| [test_geometry_conventions.py](./test_geometry_conventions.py) | Box edges and outline alignment, stroke widths, disc radii, polygon coverage, masks and agreement between backends. |
| [test_opacity.py](./test_opacity.py) | Per-call opacity without double blending, layers and whole-image blends. |
| [test_labels.py](./test_labels.py) | Label placement at image borders, identical labels across backends, FreeType and Hershey text, Unicode and Japanese. |
| [test_validation.py](./test_validation.py) | Style and argument validation, NaN skipping, empty inputs and per-item sizes. |
| [test_box_items.py](./test_box_items.py) | Per-box thicknesses and opacities, corner brackets, outer bounds of outlines and outward stroke extents. |
| [test_label_sizes.py](./test_label_sizes.py) | Resized rasterizers and their cache, labels of mixed sizes and paddings placed in one pass, argument validation. |
| [test_raster.py](./test_raster.py) | Pixel rounding, regions, transforms, box outline bands, compositing and stroke outlines. |
| [test_region_limits.py](./test_region_limits.py) | Layers and block-limited drawing identical to whole-image copies, shapes inside their item regions, tiles. |
| [test_label_arrangement.py](./test_label_arrangement.py) | Box label positions, overlap avoidance, priorities, obstacles, bounds, determinism and contrast text colors. |
| [test_configs.py](./test_configs.py) | Building every style, drawer and label placement from plain dicts, OmegaConf and YAML through DataclassInitializer, with default parity and strict type errors. |
| [test_config_presets.py](./test_config_presets.py) | Every packaged YAML preset builds and equals the defaults. |
