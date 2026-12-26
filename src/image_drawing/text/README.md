# text

## Overview

Rasterization of single-line labels into coverage masks, independent of the drawing backend.

## Components

| Component | Description |
| --------- | ----------- |
| [text_rasterizer.py](./text_rasterizer.py) | `TextRasterizer`: abstract rasterizer validating the text, and the same font at other sizes, cached per size. |
| [text_rasterizers/](./text_rasterizers/README.md) | FreeType and Hershey implementations. |
| [text_rasterizer_config.py](./text_rasterizer_config.py) | `TextRasterizerConfig`: builds a FreeType or Hershey rasterizer from YAML or Hydra configs. |
| [text_rasterizer_kind.py](./text_rasterizer_kind.py) | `TextRasterizerKind`: which rasterizer a config builds. |
| [text_bitmap.py](./text_bitmap.py) | `TextBitmap`: fill and outline coverage of one line of text. |
| [hershey_font_face.py](./hershey_font_face.py) | `HersheyFontFace`: OpenCV's Hershey font faces. |
