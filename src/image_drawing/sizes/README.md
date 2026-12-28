# sizes

## Overview

Drawing sizes that follow the image or the drawn boxes, so that drawings look alike at every resolution. They give the pixel sizes that styles and the per-item arguments of `Canvas` take, and build from YAML or Hydra sections directly.

## Components

| Component | Description |
| --------- | ----------- |
| [scaled_length.py](./scaled_length.py) | `ScaledLength`: a size as a ratio of a reference length, clamped to a pixel range. |
| [reference_length.py](./reference_length.py) | `ReferenceLength`: the image or per-box length a size is proportional to. |
