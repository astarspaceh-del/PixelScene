"""Procedural surface response in part space. Glass glints share screen coordinates."""

import numpy as np

from .filters import shift


def hash2(a, b, seed=1):
    # Small breaks in the placement of individual boards.
    q = (
        np.asarray(np.floor(a), dtype=np.int64) * 17389
        + np.asarray(np.floor(b), dtype=np.int64) * 33871
        + seed * 701
    )
    q = ((q ^ (q >> 13)) * 16807 + 5) % 104729
    q = (q * 48271 + q * q) % 104729
    return q.astype("f4") / 104729


def field(a, b, seed):
    x = np.floor(a)
    y = np.floor(b)
    u = a - x
    v = b - y
    return ((1 - u) * hash2(x, y, seed) + u * hash2(x + 1, y, seed)) * (1 - v) + (
        (1 - u) * hash2(x, y + 1, seed) + u * hash2(x + 1, y + 1, seed)
    ) * v


def surface(v, c):
    X, Y = v.u, v.v
    x, s, z = np.floor(X), np.floor(v.s), np.floor(v.z)
    clr = v.mask

    def paint(m, value, weight=1.0):
        if not np.any(m):
            return
        if isinstance(value, np.ndarray) and value.ndim == 3:
            value = value[m]
        c[m] = c[m] * (1 - weight) + np.asarray(value) * weight

    def add(m, value):
        if np.isscalar(value):
            c[m] += value
        else:
            c[m] += value[m, None]

    # Brick is bond-dependent; mortar lies inside the wall polygon only.
    p = clr("brick", "brickside", "masonry")
    w = np.where(clr("brickside"), x - (s - 220) * 0.47, x)
    j = np.floor(z / 8)
    off = w + (j % 2) * 9
    i = np.floor(off / 18)
    l = hash2(i, j, 825)
    add(p, np.floor(l * 6 - 2.2) * 4)
    add(p & (z % 8 < 1), -15)
    add(p & (z % 8 == 7), 9)
    add(p & (off % 18 < 1), -20)
    add(p & (z % 8 == 6) & (off % 18 < 4) & (l > 0.73), 7)
    add(p & (off % 18 == 16) & (l < 0.24), -11)
    # Siding, loading doors, shutter panels and copper seams.
    grain = field(x / 17, z / 2, 91)
    p = clr("cedar", "clapboard", "board_side")
    u = np.where(clr("board_side"), x + 0.47 * (s - 220), x)
    row = np.floor(z / 10)
    seam = u + (row % 3) * 25
    add(p, np.floor(hash2(np.floor(seam / 72), row, 7) * 4 - 1.6) * 4)
    add(p, np.where(grain > 0.79, 7, np.where(grain < 0.19, -7, 0)))
    add(p & (z % 10 < 1), -30)
    add(p & (z % 10 == 1), 11)
    add(p & (z % 10 == 9), -11)
    add(p & (seam % 72 < 1.15), -18)
    add(p & (seam % 72 == 3) & (z % 10 == 3), -24)
    add(p & (seam % 72 == 4) & (z % 10 == 3), 16)
    p = clr(
        "loading", "frame", "green", "red", "darkwood", "pine", "post", "shutter", "board", "beam"
    )
    grain = field(x * 0.7, z / 19, 37)
    add(p, np.where(grain > 0.78, 10, np.where(grain < 0.23, -10, 0)))
    add(p & (grain > 0.84) & (z % 33 < 3), 7)
    p = clr("loading")
    add(p & (x % 7 == 1), -28)
    add(p & (x % 7 == 2), 12)
    add(p & (z < 12), -11)
    p = clr("zinc", "iron", "mail", "edge", "brass")
    add(p & (v.n[..., 0] < -0.18), 8)
    add(p & (v.n[..., 0] > 0.36), -8)
    add(p & (v.n[..., 2] > 0.57), 7)
    # Tapered shingles and glazed tiles follow the receding roof.
    p = clr("patina", "roof_dark", "zinc", "copper")
    j = np.floor((s + 1) / 9)
    ii = np.floor((x + 7 * (j % 2)) / 15)
    u = (x + 7 * (j % 2)) % 15
    add(p, 6 * np.floor(hash2(ii, j, 255) * 4 - 1.6))
    add(p & ((s + 1) % 9 < 1.8), -24)
    add(p & ((s + 1) % 9 >= 7), 10)
    add(p & (u < 1.2), -21)
    add(p & (u == 2) & ((s + 1) % 9 > 2), 9)
    # Warm but restrained values on windows. The reflected shapes use the
    # original screen orientation, so panes share a continuous glint.
    p = clr("pane", "mistpane", "linen", "bayglass", "cafe", "entry", "freight")
    stripe = (X - Y * 1.25) % 48
    add(p & (stripe < 5), 17)
    add(p & (stripe > 8) & (stripe < 10), 13)
    add(p & (stripe > 29) & (stripe < 42), -7)
    add(p & ((z % 64) < 9), -7)
    add(p & (v.n[..., 0] > 0.22), -19)
    add(p & shift(~p, 5, axis=0), -19)
    add(p & shift(~p, 2, axis=0), -13)
    add(p & shift(~p, 2, axis=1), -12)
    paint(clr("cafe"), (166, 123, 80), 0.24)
    # Pavement, cobbles, and a broken stone edge along the curb.
    p = clr("stone", "lintel", "concrete", "keystone", "ledge", "coping", "trim")
    density = field(x / 4, z / 2, 111)
    add(p & (density > 0.75), 8)
    add(p & (density < 0.25), -7)
    add(p & (v.n[..., 2] > 0.8), 8)
    p = clr("cobble", "flagstone", "curb", "road", "paving")
    xx = x
    row = np.floor((s + 6) / 9)
    u = (xx + 9 * (row % 2)) % 18
    a = (s + 6) % 9
    col = np.floor((xx + 9 * (row % 2)) / 18)
    brick = hash2(col, row, 191)
    film = field(x / 35, s / 22, 31) * 0.73 + field(x / 8, s / 7, 32) * 0.27
    stone = clr("cobble", "flagstone", "snow_cobble")
    add(stone, np.floor((brick - 0.46) * 6) * 3)
    rim = (a < 1.05) | (u < 1) | (np.minimum(a, 9 - a) + np.minimum(u, 18 - u) < 2.4)
    add(stone & rim, -31)
    add(stone & (a >= 1) & (a < 2) & ~rim, 8)
    add(stone & (u == 1) & ~rim, 7)
    add(stone & (film < 0.31), -7)
    add(stone & (film < 0.24), -6)
    add(stone & (film > 0.76), 11)
    add(stone & (film > 0.81), 6)
    paint(clr("curb") & (x % 16 == 0), (101, 102, 106), 0.5)
    # Shallow fall snow catches on walls, under the railing and in joints.
    hard = v.mask("snow_cobble")
    paint(stone & hard & (film > 0.55), (153, 163, 171), 0.54)
    paint(stone & hard & (film > 0.68), (186, 190, 189), 0.75)
    paint(stone & hard & (film > 0.79), (210, 214, 209), 0.92)
    melt = field(X / 16, Y / 8, 914) * 0.6 + field(X / 5, Y / 2, 902) * 0.4
    paint(clr("snow_curb") & (melt > 0.34), (147, 158, 166), 0.47)
    paint(clr("snow_curb") & (melt > 0.56), (175, 183, 185), 0.75)
    paint(clr("snow_road") & (melt > 0.76), (146, 156, 162), 0.6)
    add(clr("road") & ((s % 18) < 3), -8)
    # Snow facets and a few dark leeward breaks.
    p = clr("snow", "ice", "snowleaf")
    add(p & (melt > 0.69), 12)
    add(p & (melt < 0.33), -11)
    add(p & (v.n[..., 2] < 0.52), -16)
    add(clr("ice"), 24)
    # Irregular small foliage clusters retain the underlying branch depth.
    leaf = clr("leaf", "brush", "needles", "twig", "snowleaf")
    clump = field(X / 3, Y / 3, 48) * 0.55 + field(X / 7, Y / 4, 12) * 0.32 + hash2(X, Y, 4) * 0.13
    paint(clr("leaf"), (69, 82, 66), 0.67)
    paint(clr("leaf") & (clump > 0.65), (125, 112, 68), 0.77)
    paint(clr("twig"), (102, 66, 42), 0.64)
    add(leaf, np.floor((clump - 0.48) * 7) * 12)
    add(leaf & (clump > 0.7), 13)
    p = clr("bark", "bark_frost")
    add(p, np.where(grain > 0.72, 10, np.where(grain < 0.28, -9, 0)))
    paint(p & (hash2(X // 4, Y, 8) > 0.78), (40, 29, 35), 0.57)
    # Local ambient dirt. The image has one key shadow field from the ray pass.
    add(clr("brick", "cedar", "masonry", "clapboard") & (v.ao < 0.8), -7)
    return np.clip(c, 0, 255)


def glaze(lit, glass, x, y):
    stroke = (x - 0.86 * y + 3) % 51
    lit[glass] += np.array([6, 9, 14])
    for a, b, n in [(0, 6, 48), (8, 10, 30), (34, 41, 12)]:
        q = glass & (stroke >= a) & (stroke < b)
        lit[q] = lit[q] * (1 - n / 280) + np.array([0.78, 0.88, 1.04]) * n


def noise(a, b, k=0):
    r = (np.floor(a) * 239 + np.floor(b) * 327 + k * 901).astype(np.int64)
    r = ((r >> 15) ^ r) * 0x2C1B3C6D
    r = ((r >> 12) ^ r) * 0x297A2D39
    return ((r >> 15) ^ r) % 4096 / 4096 - 0.5


def pigments(b, p):
    x, d, y = b.u, b.s, -b.z
    top = b.n[..., 2] > 0.73
    u = x + d * 0.26
    v = np.where(top, d, y)
    material = b.mask
    tile = material("stone", "block", "tile", "limestone")
    band = np.floor(v / 9)
    ashlar = (u + band * 17 + 3 * noise(band, 7)) % 29
    gap = np.where(v % 9 < 1, -19, np.where(v % 9 < 2, 10, 0)) + np.where(ashlar < 1.1, -10, 0)
    gap = gap + noise(np.floor((u + band * 17) / 29), band) * 11
    striation = noise(x / 4, (y + 0.18 * x) / 2) * 9 + noise(x / 13, (y + 0.18 * x) / 6) * 15
    grain = np.where(v % 6 < 0.9, -16, noise(u / 9, v) * 12 + np.where(v % 6 < 1.7, 6, 0))
    metal = noise(x / 4, v / 2, 33) * 10 + noise(u / 6, v / 8, 18) * 7
    shade = np.select(
        [
            tile,
            material("basalt", "slate", "cleave", "silt"),
            material("plank", "timber", "tie", "parquet"),
            material("copper", "verdigris", "iron", "plate", "zinc"),
        ],
        [gap, striation, grain, metal],
        default=0,
    )
    weather = noise(u / 7, (v + 0.18 * u) / 4) + noise(u / 14, v / 10) * 0.55
    p[material("copper") & (weather > 0.39)] += [-40, 9, 20]
    p[tile & (weather < -0.4)] += [-10, -5, 0]
    p[material("basalt", "slate", "cleave") & (weather > 0.51)] += [3, 8, 9]
    p[material("amber")] += np.clip(1 - ((v % 26) / 25), 0, 0.93)[material("amber"), None] * [
        -37,
        -24,
        8,
    ]
    p[material("flag")] += (np.cos(x * 0.45) * 0.5 + 0.5)[material("flag"), None] * [40, 10, 4]
    return p + shade[..., None]
