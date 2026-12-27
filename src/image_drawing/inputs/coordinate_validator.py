import numpy as np
import numpy.typing as npt
from array_type import BoolArray, Float64Array, Int64Array


class CoordinateValidator:
    """
    Validation of caller coordinates and per-item sizes.

    Missing coordinates are NaN and make their item skipped; infinite coordinates are errors.
    """

    @staticmethod
    def points(values: npt.ArrayLike, name: str) -> Float64Array:
        """
        Points as an (N, 2) array.

        Parameters
        ----------
        values : numpy.typing.ArrayLike
            Points as (x, y), shape (N, 2); NaN marks a missing point.
        name : str
            Argument name for error messages.

        Returns
        -------
        Float64Array
            The points, shape (N, 2).

        Raises
        ------
        ValueError
            If the shape is not (N, 2) or a coordinate is infinite.
        """
        return CoordinateValidator.rows(values, 2, name)

    @staticmethod
    def rows(values: npt.ArrayLike, width: int, name: str) -> Float64Array:
        """
        Fixed-width rows of coordinates.

        Parameters
        ----------
        values : numpy.typing.ArrayLike
            Coordinates, shape (N, width); NaN marks a missing value.
        width : int
            Values per row.
        name : str
            Argument name for error messages.

        Returns
        -------
        Float64Array
            The coordinates, shape (N, width); an empty input gives shape (0, width).

        Raises
        ------
        ValueError
            If the shape is not (N, width) or a coordinate is infinite.
        """
        array: Float64Array = np.asarray(values, dtype=np.float64)
        if array.size == 0:
            return np.zeros((0, width), dtype=np.float64)
        if array.ndim != 2 or array.shape[1] != width:
            raise ValueError(f"{name} must have shape (N, {width}). got {array.shape}")
        if bool(np.isinf(array).any()):
            raise ValueError(f"{name} must not hold infinite values.")
        return array

    @staticmethod
    def is_complete(*arrays: Float64Array) -> BoolArray:
        """
        Rows free of NaN in every array.

        Parameters
        ----------
        *arrays : Float64Array
            Arrays with the same number of rows, each of shape (N, ...).

        Returns
        -------
        BoolArray
            Whether each row is complete, shape (N,).
        """
        is_complete: BoolArray = np.ones(arrays[0].shape[0], dtype=np.bool_)
        for array in arrays:
            is_complete &= ~np.isnan(array).any(axis=tuple(range(1, array.ndim)))
        return is_complete

    @staticmethod
    def radii(values: npt.ArrayLike | None, default: float, count: int) -> Float64Array:
        """
        One non-negative radius per item.

        Parameters
        ----------
        values : numpy.typing.ArrayLike | None
            Radii in pixels, shape (N,), or None to give every item ``default``.
        default : float
            Radius used when ``values`` is None.
        count : int
            Number of items, N.

        Returns
        -------
        Float64Array
            The radii, shape (N,).

        Raises
        ------
        ValueError
            If the shape is not (N,) or a radius is negative or not finite.
        """
        if values is None:
            return np.full(count, default, dtype=np.float64)
        radii: Float64Array = np.asarray(values, dtype=np.float64)
        if radii.shape != (count,):
            raise ValueError(f"radii must have shape ({count},). got {radii.shape}")
        if not bool(np.isfinite(radii).all()) or bool((radii < 0.0).any()):
            raise ValueError("radii must be finite and non-negative.")
        return radii

    @staticmethod
    def thicknesses(
        values: npt.ArrayLike | None, default: int, count: int, *, is_zero_allowed: bool = False
    ) -> Int64Array:
        """
        One positive integer thickness per item, or non-negative where zero means not drawn.

        Parameters
        ----------
        values : numpy.typing.ArrayLike | None
            Thicknesses in pixels, shape (N,), or None to give every item ``default``.
        default : int
            Thickness used when ``values`` is None.
        count : int
            Number of items, N.
        is_zero_allowed : bool, optional
            Whether a thickness may be 0.

        Returns
        -------
        Int64Array
            The thicknesses, shape (N,).

        Raises
        ------
        TypeError
            If the values are not integers.
        ValueError
            If the shape is not (N,) or a thickness is not positive, or negative when zero is allowed.
        """
        if values is None:
            return np.full(count, default, dtype=np.int64)
        array: npt.NDArray[np.generic] = np.asarray(values)
        if array.shape != (count,):
            raise ValueError(f"thicknesses must have shape ({count},). got {array.shape}")
        if count > 0 and not np.issubdtype(array.dtype, np.integer):
            raise TypeError(f"thicknesses must be integers. got {array.dtype}")
        thicknesses: Int64Array = array.astype(np.int64)
        if bool((thicknesses < (0 if is_zero_allowed else 1)).any()):
            raise ValueError(
                "thicknesses must not be negative." if is_zero_allowed else "thicknesses must be positive."
            )
        return thicknesses

    @staticmethod
    def opacities(values: npt.ArrayLike | None, count: int) -> Float64Array:
        """
        One opacity weight per item.

        Parameters
        ----------
        values : numpy.typing.ArrayLike | None
            Weights in ``[0, 1]``, shape (N,), or None to give every item 1.
        count : int
            Number of items, N.

        Returns
        -------
        Float64Array
            The weights, shape (N,).

        Raises
        ------
        ValueError
            If the shape is not (N,) or a weight is outside ``[0, 1]``.
        """
        if values is None:
            return np.ones(count, dtype=np.float64)
        weights: Float64Array = np.asarray(values, dtype=np.float64)
        if weights.shape != (count,):
            raise ValueError(f"opacities must have shape ({count},). got {weights.shape}")
        if not bool(((weights >= 0.0) & (weights <= 1.0)).all()):
            raise ValueError("opacities must be in [0, 1].")
        return weights
