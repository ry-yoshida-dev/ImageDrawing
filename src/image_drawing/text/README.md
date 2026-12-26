# text

## Overview

Rasterization of single-line labels into coverage masks, independent of the drawing backend.

## Components

| Component | Description |
| --------- | ----------- |
| [freetype_rasterizer.py](./freetype_rasterizer.py) | `FreeTypeTextRasterizer`: TrueType or OpenType fonts through Pillow, Pillow's bundled font by default, and the same font at other sizes, cached per size. |
| [text_bitmap.py](./text_bitmap.py) | `TextBitmap`: fill and outline coverage of one line of text. |
