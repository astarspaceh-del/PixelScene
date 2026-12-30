"""Deterministic, separable, four-sigma Gaussian. Reflect at the frame boundary."""

import numpy as np


def gaussian_filter(image, sigma):
    radius = int(4 * sigma + 0.5)
    w = np.exp(-0.5 / (sigma * sigma) * np.arange(-radius, radius + 1) ** 2)
    w /= w.sum()
    a = np.asarray(image, dtype=np.float32)
    for axis in (0, 1):
        src = np.swapaxes(a, 0, axis).astype(np.float64)
        h = len(src)
        src = np.pad(src, ((radius, radius), (0, 0)), mode="symmetric")
        result = src[radius : radius + h] * w[radius]
        for j in range(radius):
            result += (src[j : j + h] + src[2 * radius - j : 2 * radius - j + h]) * w[j]
        a = np.swapaxes(result.astype(np.float32), 0, axis)
    return a


def shift(a, amount, axis):
    """Like roll, but repeat the border instead of sampling the opposite wall."""
    size = a.shape[axis]
    return np.take(a, np.clip(np.arange(size) - amount, 0, size - 1), axis=axis)
