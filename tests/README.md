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
| [test_raster.py](./test_raster.py) | Pixel rounding, regions, transforms, box outline bands, compositing and stroke outlines. |
