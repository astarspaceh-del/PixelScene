"""Native-sized, surface-aware ink and poster colours.

No files, random state, rescaling or image models. The only inputs are the
registered geometry/lighting buffers and the common finished RGB plate.
"""

from __future__ import annotations

import math

import numpy as np

# Reuse identical swatches at both ends of the ramps. The middle steps are
# deliberately uneven. A single lightness index per ramp chooses an exact RGB.
_RAMP_HEX = (
    "131421 212033 323549 454d65 56617a 718396 95a8b1 bbcdd0 dce7dd fff5d5",  # slate
    "131421 271c29 392b37 4c3947 67525a 896d61 ab8971 d0aa85 f0d3a6 fff5d5",  # stone
    "131421 271c29 392b37 5c3540 85403e b4563e d87847 eea660 f0d3a6 fff5d5",  # brick
    "131421 1b2030 192f39 23464b 2c605c 438374 62ad92 a0d1ad dce7dd fff5d5",  # jade
    "131421 212033 253852 355877 4a7c9b 6ba6be 95a8b1 bbcdd0 dce7dd fff5d5",  # glass
    "131421 271c29 392b37 5c3540 945137 c47a45 f29d44 ffcd79 ffe8a7 fff5d5",  # brass
    "131421 212033 343a3c 52594b 757850 a6a264 c8c680 d0cfab f0d3a6 fff5d5",  # leaves
)
RAMPS = np.array([[list(bytes.fromhex(c)) for c in row.split()] for row in _RAMP_HEX], np.uint8)
SLATE, STONE, RED, JADE, BLUE, GOLD, OLIVE = range(len(RAMPS))


def _y(rgb):
    return np.asarray(rgb, np.float32) @ np.array((0.2126, 0.7152, 0.0722), np.float32)


def _family(v):
    # Use stable material names for common surfaces, albedo as the default on
    # unfamiliar objects. Glass can actually be amber in the lit shop window.
    r, g, b = np.moveaxis(v.albedo.astype(np.int16), -1, 0)
    family = np.full(g.shape, SLATE, np.int8)
    family[(r - b > 11) & (r >= g)] = STONE
    family[(r - g > 27) & (b >= g - 20)] = RED
    family[(g - r > 6) & (g >= b - 4)] = JADE
    family[(g - b > 20) & (r < g + 10)] = OLIVE
    family[(b - g > 13) & (b - r > 27)] = BLUE
    family[(g - b > 26) & (r - g > 23)] = GOLD
    names = (
        (
            "snow ice snowleaf bark_frost iron zinc roof_dark curb road cobble paving flagstone concrete",
            SLATE,
        ),
        ("stone marble trim keystone lintel plaster coping clapboard beam board post wood", STONE),
        ("brick brickside red wine berry copper cedar", RED),
        ("patina green emerald bottlegreen plaque diner_sign", JADE),
        ("bottleblue mail", BLUE),
        ("brass gild bottleamber light entry cafe", GOLD),
        ("brush leaf mulch", OLIVE),
    )
    for group, code in names:
        family[v.mask(*group.split())] = code
    # Preserve painted-over snow and warm reflections crossing base materials.
    family[(b > r + 3) & (b > 150) & (g > 136) & (b - g < 23)] = SLATE
    R, G, B = np.moveaxis(v.lit.astype(np.int16), -1, 0)
    family[(v.warm > 0.13) & (R - B > 26) & (family == SLATE)] = STONE
    family[(R - B > 68) & (G - B > 29) & (R > 138)] = GOLD
    family[v.mask("linen", "cream", "canvas")] = STONE
    return family


def _offset(a, dy, dx):
    """Neighbour value, replicated at canvas boundaries."""
    b = np.roll(a, (-dy, -dx), (0, 1))
    if dy == 1:
        b[-1] = a[-1]
    if dy == -1:
        b[0] = a[0]
    if dx == 1:
        b[:, -1] = a[:, -1]
    if dx == -1:
        b[:, 0] = a[:, 0]
    return b


_DIRS = ((0, -1), (0, 1), (-1, 0), (1, 0))


def _links(v, family, tone):
    # Only exchange tone over graph links on the same continuous patch.
    # Parallel but separated planes and the two sides of a cast shadow cannot vote.
    a = math.radians(v.info["angle"])
    depth = v.world[..., 1] * math.cos(a) - v.world[..., 2] * math.sin(a)
    valid = v.present & ~v.ink & (v.edge < 0.24)
    links = []
    silhouette = np.zeros_like(valid)
    for d in _DIRS:
        far = _offset(depth, *d) - depth
        silhouette |= ((far > 5) | ~_offset(v.present, *d)) & v.present
        dot = np.einsum("ijk,ijk->ij", v.n, _offset(v.n, *d))
        same = valid & _offset(valid, *d) & (np.abs(far) < 3.9)
        same &= (v.ids == _offset(v.ids, *d)) & (family == _offset(family, *d))
        same &= (dot > 0.987) & (np.abs(tone - _offset(tone, *d)) < 16)
        same &= np.abs(v.light - _offset(v.light, *d)) < 0.09
        links.append(same)
    return links, silhouette


def _group(tone, links):
    # Short cuts are less costly than stippled pixels in a large plane.
    for _ in range(2):
        score = 2.0 * tone
        weight = np.full_like(tone, 2.0)
        for d, ok in zip(_DIRS, links):
            score += _offset(tone, *d) * ok
            weight += ok
        tone = score / weight
    return tone


def _chips(u, w):
    """Short stepped-ended palette knife marks, one candidate per staggered cell."""
    j = np.floor_divide(w, 6)
    x = u + (j * 11 % 19)
    i = np.floor_divide(x, 19)
    h = (i * 4187 + j * 9277 + 51) % 65521
    h = (h * (32 + h % 8191) + 337) % 65521
    t = w % 6 - 1 - (h % 3)
    length = 4 + h // 211 % 7
    left = 1 + h // 13 % 6
    a = x % 19 - left
    inside = (t >= 0) & (t <= h // 37 % 3)
    inside &= (a >= t) & (a < length - (t == 0))
    return np.where(inside & (h % 11 < 5), np.where(h % 2, 1.0, -1.0), 0.0).astype("f4")


def _marks(v, links, silhouette):
    # The marks are anchored to surface units. Side walls use their y
    # direction, while posts turn the marks upright along the wood fibres.
    side = np.abs(v.n[..., 0]) > 0.72
    u = np.floor(np.where(side, v.s, v.x)).astype(np.int32)
    w = np.floor(np.where(v.n[..., 2] > 0.58, v.s, v.z)).astype(np.int32)
    up = v.mask("post", "board", "pine", "green", "shutter", "beam", "bark")
    cut = _chips(np.where(up, w, u), np.where(up, u, w))
    room = sum(ok.astype("u1") for ok in links)
    stone = v.mask("brick", "stone", "masonry", "coping", "marble", "trim", "concrete")
    floor = v.mask("snow", "ice", "cobble", "paving", "flagstone", "road")
    active = (up | stone | floor) & (room >= 3)
    height = np.where(floor, 11.0, 15.0).astype("f4")
    mark = cut * active * height
    # A narrow highlight immediately inside an existing outline. Never place
    # the highlight itself on the silhouette or on a protected inscription.
    lip = (v.edge > 0.25) | silhouette
    h = _offset(lip, -1, 0)
    k = _offset(lip, 0, -1)
    facing = (h & (_offset(h, 0, -1) | _offset(h, 0, 1))) | (
        k & (_offset(k, -1, 0) | _offset(k, 1, 0))
    )
    crest = facing & ~lip & (room >= 3) & (v.light > 0.17) & (v.ao > 0.77)
    mark += crest * (16 + 10 * v.light)
    for d in _DIRS:
        barrier = (_offset(v.ids, *d) == v.ids) & (np.abs(v.light - _offset(v.light, *d)) > 0.13)
        mark[barrier] = 0
    return mark


def _index(family, tone):
    levels = _y(RAMPS)
    mid = (levels[:, 1:] + levels[:, :-1]) * 0.5
    out = np.zeros(tone.shape, "u1")
    for row, line in enumerate(mid):
        sel = family == row
        out[sel] = np.searchsorted(line, tone[sel])
    return out


def _join(index, tone, family, links):
    # Remove low-certainty single pixels via a three-neighbour vote.
    delta = [(_offset(index, *d).astype("i2") - index) * ok for d, ok in zip(_DIRS, links)]
    lone = ~np.logical_or.reduce([(x == 0) & ok for x, ok in zip(delta, links)])
    votes = np.where(lone, 2, 3)
    rise = sum((x == 1).astype("u1") for x in delta) >= votes
    fall = sum((x == -1).astype("u1") for x in delta) >= votes
    proposed = index + rise.astype("u1") - fall.astype("u1")
    mid = (_y(RAMPS)[family, index] + _y(RAMPS)[family, proposed]) / 2
    return np.where(np.abs(tone - mid) < 9, proposed, index)


def _reserve_shadow(v, tone):
    """Make room for partial and deep cast shadows in a short ramp."""
    diffuse = ~v.mask(
        "light",
        "entry",
        "pane",
        "linen",
        "mistpane",
        "bayglass",
        "cafe",
        "freight",
        "brass",
        "gild",
        "glaze",
        "bottlegreen",
        "bottleblue",
        "bottleamber",
        "cream",
        "goblet",
        "wine",
    )
    eligible = diffuse * np.clip((v.sun - 0.03) * 5, 0, 1) * np.clip((178 - tone) / 65, 0, 1)
    return (v.shadow - 0.39) * eligible * 12


def _cut_snow(v, tone):
    # A long mass above the fascia. Reserve the brightest step for the tips
    # of broken snow, leaving the roof interior quiet and the eaves legible.
    snow = v.mask("snow") & (v.n[..., 2] > 0.52)
    snowlight = np.clip((v.light - 0.3) * 2, 0, 1)
    tone[snow] -= 6.5 * snowlight[snow]
    return tone


def render(v, rgb, *, quantize_only=False):
    """Pass quantize_only=True for a same-palette control, with no new marks."""
    family = _family(v)
    if quantize_only:
        index = _index(family, _y(rgb))
    else:
        tone = _y(v.lit)
        links, silhouette = _links(v, family, tone)
        tone = _group(tone, links)
        tone = np.interp(
            tone, (0, 35, 60, 92, 130, 170, 220, 255), (12, 31, 54, 85, 131, 184, 227, 249)
        ).astype("f4")
        tone += _reserve_shadow(v, tone)
        tone = _cut_snow(v, tone)
        tone += _marks(v, links, silhouette)
        # Reinforce contacts on the near side of a break only. Geometry owns
        # the line, so the marks cannot expand a mullion into the neighbouring pane.
        edge = np.minimum(1.0, v.edge * 1.18 + silhouette * 0.09)
        edge *= np.where(v.mask("light", "ice", "gild"), 0.64, 1.0)
        tone += (15.0 - tone) * edge
        # Keep the atmospheric falloff already present in the common plate.
        residual = _y(rgb) - (v.edge * 14.2 + (1 - v.edge) * _y(v.lit))
        tone += np.where(np.abs(residual) > 1.5, residual, 0.0)
        dark_edge = (v.edge > 0.36) & (tone < 34) & (v.warm < 0.12)
        tone[dark_edge] = 20
        index = _index(family, tone)
        index = _join(index, tone, family, links)
    result = RAMPS[family, index]
    hold = v.ink | ~v.present
    result[hold] = rgb[hold]
    return result


def apply(v, rgb):
    """Return a new uint8 RGB plate without mutating the shared buffers."""
    return render(v, rgb)
