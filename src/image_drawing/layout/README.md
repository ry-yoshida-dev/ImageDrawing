# layout

## Overview

Placement computations shared by every backend.

## Components

| Component | Description |
| --------- | ----------- |
| [box_anchor.py](./box_anchor.py) | `BoxAnchor`: named points of boxes, for anchoring labels. |
| [box_outline.py](./box_outline.py) | `BoxOutline`: box outlines and corner brackets as filled rectangles, per-box thickness, for each stroke alignment. |
| [label_layout.py](./label_layout.py) | `LabelLayout`: plate positions around points or boxes, kept inside the image and clear of other labels. |
| [label_arranger.py](./label_arranger.py) | `LabelArranger`: chooses one candidate plate per label by overlap, shift into the image and preference. |
