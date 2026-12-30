"""L / Blue hour. Pure pixel transform for the phase 3 geometry buffers.

The keys are hand-picked sRGB colours, not samples from a reference image.
No spatial filters, image files, random state, world anchors or camera changes.
"""

from __future__ import annotations

import numpy as np


def _ramp(keys):
    """Map display luminance to painted stops, with plateaus around each stop."""
    row = np.asarray([list(bytes.fromhex(k)) for k in keys.split()], np.float32)
    knot = np.array([0, 18, 28, 39, 52, 68, 86, 107, 133, 162, 192, 224, 255])
    assert len(row) == len(knot)
    # A small continuous slope preserves shallow contact shadows near each stop.
    x = np.arange(256)
    lo = np.clip(np.searchsorted(knot, x, side="right") - 1, 0, len(knot) - 2)
    t = (x - knot[lo]) / (knot[lo + 1] - knot[lo])
    f = (0.34 * t + 0.66 * np.clip((t - 0.31) / 0.38, 0, 1))[:, None]
    return (row[lo] + (row[lo + 1] - row[lo]) * f).astype(np.float32)


# Each family has its own black, midtone spacing and highlight hue.
_UMBRA = _ramp(
    "090b19 111329 191c35 232746 303457 40466f 515c87 6776a0 8194b8 99b6cb b6d5df d1e6ec eaf6f6"
)
_SKY = _ramp(
    "0a0f1e 12182b 1b2339 24304a 2e415d 3c5570 4d708c 6186a7 819fbf a0bfd4 c2dbe3 dce8e9 f8f6df"
)
_PAVEMENT = _ramp(
    "0f0d20 161628 1e1f33 272b42 343857 434b67 555f7b 707c92 8d98a8 aab8c2 c2d4db dce7e9 f6f4df"
)
_EARTH = _ramp(
    "100c1e 19132a 261b33 39263f 50364c 6a4556 875665 a57072 c78b7f dfae92 f2cca7 fae3c1 fff4df"
)
_JADE = _ramp(
    "090f1f 10192b 12253a 163447 1a4955 1c6365 257e79 339b89 61b894 91d3a5 b4e2be d5f0d3 f2f7df"
)
_EMBER = _ramp(
    "160d21 27152b 371b33 52243c 783345 9c4147 c45746 e37245 f89851 ffbb65 ffda89 ffe9af fff7d7"
)
_Y = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)


def _span(x, a, b):
    return np.clip((x - a) / (b - a), 0.0, 1.0)


def _mix(a, b, t):
    return a + (b - a) * t[..., None]


def apply(v, rgb):
    """Return a new uint8 RGB plate. Preserve the protected artwork verbatim."""
    c = np.asarray(rgb, np.float32)
    lum = c @ _Y
    pigment = np.asarray(v.albedo, np.float32)
    r, g, b = np.moveaxis(pigment, 2, 0)
    # Self-lit glass takes colour from the interior. For reflected light,
    # the practical pass already contains falloff and visibility.
    source = v.mask("light", "entry", "glaze")
    windows = v.mask("cafe", "bayglass")
    paving = v.mask("cobble", "paving", "curb", "concrete", "road", "flagstone")
    # Sparse accents can carry gameplay information. A cobalt bottle and a
    # green bottle must remain distinguishable in front of the same lamp.
    colored = v.mask("bottleblue", "bottlegreen", "bottleamber", "wine", "brass", "gild", "berry")
    chroma = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)
    hold = np.maximum(0.62 * _span(chroma, 34.0, 86.0), 0.86 * colored)
    hold *= _span(lum, 13.0, 48.0) * ~(source | windows)
    spill = _span(v.warm, 0.018, 0.47) ** 0.83
    spill[paving] *= 0.56
    spill *= 1.0 - 0.55 * hold
    heat = np.maximum(spill, (source + 0.85 * windows) * _span(lum, 15.0, 75.0))
    key = _span(v.light, 0.035, 0.67)
    sky = _span(v.n[..., 2], 0.03, 0.95)
    closure = _span(1.0 - v.ao, 0.07, 0.86)

    # Depth is measured at the plan position, not the vertical screen
    # coordinate. A tall vertical wall receives a single depth correction.
    plane = (v.s - v.crop[1]) / (v.crop[3] - v.crop[1])
    rear = _span(0.46 - plane, 0.0, 0.46)
    near = _span(plane, 0.84, 1.11)
    far = rear * (1.0 - heat)
    y = lum * (0.90 + 0.075 * key - 0.13 * closure - 0.16 * near)
    y[paving] *= 0.85
    y += (64.0 - y) * 0.31 * far
    # Preserve ink inside a warm pool, including the occluded side of frames.
    y += heat * _span(lum, 21.0, 98.0) * (13.0 + 0.08 * lum)
    idx = np.clip(np.rint(y), 0, 255).astype(np.uint8)

    sun = _span(0.11 + 0.86 * key + 0.27 * sky - 0.32 * closure, 0.0, 1.0)
    out = _mix(_UMBRA[idx], _SKY[idx], sun)
    out = _mix(out, _PAVEMENT[idx], paving * (0.47 + 0.53 * key))
    # Material chroma belongs to the original pigment. Its local strength
    # depends on illumination, so the same cast shadow crosses unlike surfaces.
    earth = _span(r - b, 8.0, 50.0) * _span(r - g, 2.0, 31.0)
    jade = _span(g - r, 3.0, 29.0) * _span(g - b, -8.0, 14.0)
    weave = (0.51 + 0.45 * key) * (1.0 - 0.55 * far) * _span(lum, 17.0, 49.0)
    out = _mix(out, _EARTH[idx], earth * weave)
    out = _mix(out, _JADE[idx], jade * np.minimum(1.0, weave + 0.23))
    out = _mix(out, _EMBER[idx], heat)
    # Preserve chromatic variation in paint and small glass details.
    out += (c - lum[..., None]) * (0.39 * (1.0 - heat))[..., None]
    # Restore pigment chroma relative to the transformed luminance. Using
    # unlit RGB directly would flatten cast shadows on a coloured surface.
    accent = hold > 0
    y_out = out[accent] @ _Y
    tint = pigment[accent]
    y_in = tint @ _Y
    gain = np.minimum(1.30, 1.12 * y_out / (1.0 + y_in))
    color = y_out[:, None] + (tint - y_in[:, None]) * gain[:, None]
    out[accent] = _mix(out[accent], color, hold[accent])
    result = np.clip(np.rint(out), 0, 255).astype(np.uint8)
    keep = v.ink | ~v.present
    result[keep] = rgb[keep]
    return result
