# Changelog

All notable changes are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/); before 1.0.0, a minor version may break
the API.

## [0.2.0] - 2026-12-26

### Added

- `Canvas.draw_box_labels` and `Canvas.draw_labels` take `text_sizes=` (one text size per label) and `paddings=`
  (one (horizontal, vertical) plate padding per label). Labels of every size are rasterized with
  `style.rasterizer.resized(size)` and placed together in one layout pass, so priorities hold across sizes.
- `TextRasterizer.resized(size)` returns the same font at another size, cached per rasterizer and size with its font
  loaded, and `TextRasterizer.nominal_size` gives the size it takes (FreeType em height, Hershey capital height;
  a Hershey fallback is resized in proportion).
- `Canvas.draw_boxes` takes `thicknesses=` (one outline width per box, like the other shapes; 0 leaves a box
  unoutlined) and `opacities=`
  (one weight per box multiplying `style.opacity` and `style.fill_opacity`; each run of consecutive boxes of equal
  weight is one layer, drawn in item order).
- `BoxShape` (`RECTANGLE`, `CORNERS`) and `BoxStyle.shape` / `BoxStyle.corner_length` draw corner brackets instead of
  full outlines, pixel-exact in every backend and for every stroke alignment.
- `StrokeAlignment.outward(thicknesses)` gives how far each outline reaches beyond its box, and
  `BoxStyle.outer_bounds(boxes, thicknesses=...)` the bounds of the drawn outlines, to place labels flush with them.

### Changed

- `BoxOutline.bands` (in `image_drawing.layout`) takes one thickness per box as an array, plus the box shape and
  corner length, instead of one scalar thickness.
- `TextRasterizer` subclasses must implement `nominal_size` and `_resized`.
