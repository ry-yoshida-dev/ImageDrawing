# text_rasterizers

## Overview

Implementations of `TextRasterizer`.

## Components

| Component | Description |
| --------- | ----------- |
| [freetype.py](./freetype.py) | `FreeTypeTextRasterizer`: TrueType or OpenType fonts through Pillow, Pillow's bundled font by default. |
| [hershey.py](./hershey.py) | `HersheyTextRasterizer`: OpenCV stroke fonts for ASCII, with an optional fallback for other text. |
