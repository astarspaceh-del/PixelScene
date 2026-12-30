"""Depth cuts, silhouette line weights and light-facing rims."""

import math

import numpy as np

from .filters import shift


def outlines(v):
    # Thin rims go onto the front object. A separate depth break prevents
    # line duplication on the two sides of a seam.
    shape = v.ids.shape
    out = np.zeros(shape, "f4")
    theta = math.radians(v.info["angle"])
    dep = v.world[..., 1] * math.cos(theta) - v.world[..., 2] * math.sin(theta)
    foliage = v.mask("leaf", "brush", "needles", "snowleaf")
    for axis, sgn in [(0, -1), (1, -1), (0, 1), (1, 1)]:
        delta = shift(dep, sgn, axis) - dep
        different = v.mat_ids != shift(v.mat_ids, sgn, axis)
        other = v.parts != shift(v.parts, sgn, axis)
        edge = (shift(v.n, sgn, axis) * v.n).sum(2)
        # Continuous surfaces along Y change optical depth by up to ~2px.
        out = np.maximum(out, np.where((delta > 4.1) | (other & (delta > 1.5)), 0.83, 0))
        out = np.maximum(
            out, np.where((sgn < 0) & different & ~other & (np.abs(delta) < 4), 0.59, 0)
        )
        out = np.maximum(out, np.where((edge < 0.57) & (delta > 0) & ~foliage, 0.47, 0))
    out[foliage] *= 0.31
    out[v.mask("snow")] *= 0.68
    out[v.mask("light", "ice")] *= 0.37
    return out


def outline(b, back):
    # One inner pixel on silhouette breaks, with a shallow light-facing lip.
    theta = np.deg2rad(b.info["angle"])
    z = b.world[..., 1] * np.cos(theta) - b.world[..., 2] * np.sin(theta)
    edge = np.zeros_like(z)
    rim = edge.copy()
    for axis, s in [(0, -1), (1, -1), (0, 1), (1, 1)]:
        delta = shift(z, s, axis) - z
        diff = b.mat_ids != shift(b.mat_ids, s, axis)
        split = (b.n * shift(b.n, s, axis)).sum(axis=2) < 0.55
        edge = np.maximum(edge, np.where(delta > 4.2, 0.81, 0))
        edge = np.maximum(edge, np.where((s < 0) & diff & (delta >= -1.6), 0.38, 0))
        edge = np.maximum(edge, np.where((s < 0) & split & (delta > -0.1), 0.39, 0))
        rim = np.maximum(rim, np.where((s > 0) & diff & (delta > 0), 1.0, 0.0))
    edge[back] *= 0.55
    edge[b.mask("rope", "iron", "gilt", "copper", "parquet")] *= 0.66
    edge[b.mask("amber", "flame", "aqua", "window")] *= 0.15
    return edge, rim
