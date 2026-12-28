import math

import numpy as np
from array_type import Float64Array


class StrokeOutlineBuilder:
    """
    Polygons enclosing strokes, for backends that fill strokes instead of drawing them with thick lines.
    """

    @staticmethod
    def capsules(starts: Float64Array, ends: Float64Array, half_widths: Float64Array) -> Float64Array:
        """
        Convex outlines of segments with round caps.

        Parameters
        ----------
        starts : Float64Array
            First endpoints, shape (N, 2) as (x, y).
        ends : Float64Array
            Second endpoints, shape (N, 2) as (x, y).
        half_widths : Float64Array
            Non-negative distance from the segment to the outline, shape (N,).

        Returns
        -------
        Float64Array
            Vertices of each outline in order, shape (N, 2 * K, 2); a zero-length segment gives a circle.
        """
        widest: float = float(half_widths.max()) if half_widths.size > 0 else 0.0
        # An even number of cap edges puts a vertex on the segment's axis, so a cap reaches its full length.
        cap_vertex_count: int = 2 * min(max(math.ceil(math.pi * widest / 2.0), 2), 45) + 1
        directions: Float64Array = ends - starts
        angles: Float64Array = np.arctan2(directions[:, 1], directions[:, 0])
        sweep: Float64Array = np.linspace(-math.pi / 2.0, math.pi / 2.0, cap_vertex_count)
        end_angles: Float64Array = angles[:, np.newaxis] + sweep[np.newaxis, :]
        start_angles: Float64Array = end_angles + math.pi
        radius: Float64Array = half_widths[:, np.newaxis, np.newaxis]
        end_cap: Float64Array = ends[:, np.newaxis, :] + radius * np.stack(
            [np.cos(end_angles), np.sin(end_angles)], axis=-1
        )
        start_cap: Float64Array = starts[:, np.newaxis, :] + radius * np.stack(
            [np.cos(start_angles), np.sin(start_angles)], axis=-1
        )
        return np.concatenate([end_cap, start_cap], axis=1)

    @staticmethod
    def circle(center: Float64Array, radius: float) -> Float64Array:
        """
        Regular polygon approximating a circle with edges about one pixel long.

        Parameters
        ----------
        center : Float64Array
            Center, shape (2,) as (x, y).
        radius : float
            Non-negative radius in pixels.

        Returns
        -------
        Float64Array
            Vertices in order, shape (K, 2).
        """
        vertex_count: int = min(max(math.ceil(2.0 * math.pi * radius), 12), 1440)
        angles: Float64Array = np.linspace(0.0, 2.0 * math.pi, vertex_count, endpoint=False)
        offsets: Float64Array = radius * np.stack([np.cos(angles), np.sin(angles)], axis=-1)
        return center[np.newaxis, :] + offsets
