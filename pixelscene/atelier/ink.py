"""I | Ink and gouache. Native-grid painting on a fixed visibility pass.

The called function neither reads pictures nor keeps global state. Shapes below
are hand-drafted nibs in native pixel units. No brush or object is imported.
"""

from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageFilter


def near(a, y, x):
    """Value at (y + dy, x + dx). Extend boundary pixels, never wrap."""
    from .filters import shift

    if y:
        a = shift(a, -y, 0)
    if x:
        a = shift(a, -x, 1)
    return a


def choose(i, j, key):
    """Stable integer between 0 and 255 per tile, not a per-pixel grain."""
    h = (i * 3163 + j * 1523 + key * 983) % 65521
    return ((h * (h % 631) + 713 * (h // 19)) % 65521) // 256


def luminance(c):
    return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]


def boundaries(v, lit, y, x):
    """Pick the owner of each visible cut. Avoid a dark halo on the far side."""
    depth = (
        math.cos(math.radians(v.info["angle"])) * v.world[..., 1]
        - math.sin(math.radians(v.info["angle"])) * v.world[..., 2]
    )
    level = luminance(lit)
    mid = np.asarray(
        Image.fromarray(np.rint(level).astype("uint8")).filter(ImageFilter.MedianFilter(5)), "f4"
    )
    # A line already in deep contrast with its surroundings needs less ink.
    pressure = np.clip(1.06 - (mid - level) / 185, 0.61, 1.0)
    edge = np.zeros_like(level)
    shine = np.zeros_like(level)
    for dy, dx in ((0, -1), (-1, 0), (0, 1), (1, 0)):
        top = dy + dx < 0
        gap = near(depth, dy, dx) - depth
        other = near(v.parts, dy, dx) != v.parts
        join = near(v.mat_ids, dy, dx) != v.mat_ids
        face = np.sum(v.n * near(v.n, dy, dx), axis=-1)
        dy_light = near(level, dy, dx) - level
        fore = (gap > 4.7) | (other & (gap > 2.2)) | ~near(v.present, dy, dx)
        fold = (face < 0.54) & (np.abs(gap) <= 4.7)
        # Low-contrast coplanar joins use a fixed orientation as a tie-break.
        owner = (dy_light > 10.0) | ((np.abs(dy_light) <= 10) & ~np.bool_(top))
        seam = (join | fold) & owner & (np.abs(gap) <= np.where(other, 2.2, 4.7))
        edge[fore] = np.maximum(edge[fore], 0.83 if top else 0.98)
        tone = np.where(join & other, 0.79, np.where(join, 0.60, 0.37))
        if top:
            tone *= 0.77
            shoulder = (join | fold | fore) & (gap >= -1.85) & (v.light > 0.12)
            shine = np.maximum(shine, np.where(shoulder, 1.0, 0.0).astype("f4"))
        edge[seam] = np.maximum(edge[seam], tone[seam])
    # Occasionally lift the nib just inside upper bevels.
    lead = np.maximum(near(shine, 0, -1), near(shine, -1, 0))
    return edge * pressure, lead > 0


def isolated(c):
    """A single new dark or bright point, compared against all four neighbours."""
    g = luminance(c)
    cross = [near(g, j, i) for j, i in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    return (g - np.maximum.reduce(cross)).clip(min=0) + (g - np.minimum.reduce(cross)).clip(max=0)


def vertical_run(mask):
    """Number of visible pixels on the same material above and below each pixel."""
    y = np.arange(mask.shape[0], dtype="i4")[:, None]
    last = np.maximum.accumulate(np.where(mask, -1, y), axis=0)
    first = np.minimum.accumulate(np.where(mask, len(y), y)[::-1], axis=0)[::-1]
    return y - last - 1, first - y - 1


def snow_brush(v, snow, x, y, mark):
    """Carve a second irregular drift into the lowest edge of broad snow faces."""
    head, tail = vertical_run(snow)
    base = y + tail
    broad = snow & (head + tail > 14) & (tail < 10)
    # A foreground object interrupting the snow does not create a second eave.
    theta = math.radians(v.info["angle"])
    depth = math.cos(theta) * v.world[..., 1] - math.sin(theta) * v.world[..., 2]
    next_surface = near(depth, 1, 0) - depth
    lip_y = np.arange(len(y))[:, None] + np.maximum(tail, 0)
    exposed = np.take_along_axis(next_surface, lip_y, axis=0) > -3.7
    broad &= exposed
    u = x + 7 * (base // 23)
    q = choose(u // 42, base // 23, 25)
    a = u % 42
    a = np.where(q < 110, 41 - a, a)
    # Two swept tapered ends and a small return flick, drawn as a profile.
    heights = np.array(
        [
            1,
            1,
            1,
            2,
            2,
            2,
            2,
            4,
            4,
            4,
            5,
            5,
            5,
            5,
            6,
            6,
            6,
            6,
            6,
            5,
            5,
            5,
            4,
            4,
            4,
            4,
            3,
            3,
            2,
            2,
            2,
            3,
            3,
            3,
            3,
            3,
            2,
            2,
            2,
            1,
            1,
            1,
        ],
        "i4",
    )
    ridge = np.where(q < 208, heights[a], 1)
    ridge += ((q > 85) & (q < 167)).astype("i4")
    mark(broad & (tail < ridge), -32, (1.19, 0.85, 0.26))
    mark(broad & (tail == ridge) & (a > 5) & (a < 28), 31, (0.91, 1.0, 1.14))
    mark(broad & (tail == ridge - 2) & (a >= 13) & (a <= 18), -19, (0.92, 0.87, 0.54))
    mark(broad & (tail == ridge + 3) & (a >= 18) & (a <= 25) & (q < 122), -18, (1.12, 0.92, 0.53))


# A chipped bond, brushed dry plaster, a wood knot and three tapered slashes.
# Dots are transparent. '+' is exposed grain, 'x' a deep incision.
NIBS = {
    "flake": [
        ".........xxx.....",
        ".....xxxx...xx...",
        "..xxx..+++...x...",
        ".xx.++.......x...",
        "..+.........++...",
    ],
    "dry": [
        "....+++.......",
        ".+++++...++...",
        ".......xx.....",
        "......x...xxx.",
    ],
    "knot": [
        "......xxx.........",
        "...xxx+++xx.......",
        ".xx..+xx...xxxxx..",
        "....xx++xx........",
        ".......++++.......",
    ],
    "cut": [
        ".....x..x.....",
        "....x..x..x...",
        "...x..x..x....",
        "..x..x..x.....",
        "....x.........",
    ],
    "chalk": [
        "........+++................",
        "...+++++............++++...",
        ".++............+++++.......",
        "......xxxx+................",
    ],
}


def stencil(u, w, key, nib, period, density, down=False):
    """Fit a small drawing within a cell. Clip the mask later, in target space."""
    if down:
        u, w = w, u
    nx, ny = period
    matrix = np.asarray([[{"x": -1, ".": 0, "+": 1}[p] for p in row] for row in NIBS[nib]], "f4")
    h, b = matrix.shape
    hrow = w // ny
    u = u + ((hrow * 13) % nx)
    q = choose(u // nx, hrow, key)
    a = u % nx - (q % max(1, nx - b))
    c = w % ny - ((q // 7) % max(1, ny - h))
    take = (a >= 0) & (a < b) & (c >= 0) & (c < h) & (q < density)
    ink = np.zeros_like(u, dtype="f4")
    ink[take] = matrix[c[take], a[take]]
    return ink


def render(v, rgb, *, drawing=True, pigment=True, details=True, audit=None):
    """Separate switches expose the contribution of each operation for review."""
    assert rgb.shape == (*v.present.shape, 3) and rgb.dtype == np.uint8
    keep = v.ink | ~v.present
    mat = v.mask
    y, x = np.indices(v.present.shape, dtype="i4")
    x -= v.crop[0]
    y -= v.crop[1]
    s = np.floor(v.s - v.crop[1]).astype("i4")
    z = np.floor(v.z).astype("i4")
    lit = v.lit.astype("f4")
    y0 = luminance(lit)
    surface = v.albedo.astype("f4")
    ambient = np.clip(v.ao, 0, 1)
    daylight = np.clip(v.light, 0, 1)
    rear = np.array([False] + [("rear" in k or "distant" in k) for k in v.tags])[v.parts]
    flanks = np.array([False] + [k.startswith("flank_") for k in v.tags])[v.parts]
    paving = mat("paving", "curb", "road", "cobble", "flagstone")
    snow = mat("snow", "ice", "bark_frost")
    veg = mat("brush", "snowleaf", "twig", "leaf", "needles", "berry")
    glass = mat("pane", "mistpane", "linen", "entry", "bayglass", "cafe", "freight", "glaze")
    roofs = mat("patina", "roof_dark", "zinc", "copper", "ridge")
    brass = mat("brass", "gild", "goblet")
    metal = brass | mat("iron", "mail", "edge", "zinc", "copper")
    bottles = mat("bottlegreen", "bottleblue", "bottleamber")
    light = mat("light", "ice") | bottles
    brick = mat("brick", "brickside", "masonry")
    ashlar = mat(
        "keystone",
        "concrete",
        "coping",
        "ledge",
        "stone",
        "wall",
        "lintel",
        "trim",
        "cream",
        "marble",
    )
    siding = mat("cedar", "clapboard", "board_side")
    wood = mat(
        "darkwood",
        "board",
        "post",
        "beam",
        "frame",
        "pine",
        "slat",
        "loading",
        "red",
        "shutter",
        "green",
        "emerald",
        "wine",
        "bark",
    )
    shade = (v.sun > 0.1) & (v.shadow < 0.50)
    wear = np.clip(0.20 + 0.68 * ambient + 0.21 * daylight, 0.32, 1.0)
    wear[rear] *= 0.12
    wear[flanks] *= 0.34
    wear[(v.floor & ashlar) | (v.sun > 0.12) & (v.shadow > 0.01) & (v.shadow < 0.99)] *= 0.49
    # Architectural wash. Pivot around the lit value rather than the albedo
    # so the continuous cast shadow and the local lamps keep their value order.
    paint = lit.copy() if drawing else rgb.astype("f4")
    paint[rear] = rgb[rear]
    if pigment:
        y1 = luminance(paint)
        sat = np.full_like(y0, 0.22)
        sat[veg | paving | snow | rear] = 0.04
        sat[brass | glass | bottles] = 0.08
        paint += sat[..., None] * (paint - y1[..., None])
        # A warm stock and a violet-black pigment for low-value darks.
        wash = np.interp(y1, [0, 24, 54, 102, 153, 211, 255], [11, 19, 48, 110, 172, 230, 253])
        wash = wash.astype("f4")
        mid = np.where(paving | rear, 0.39, 0.94).astype("f4")
        mid[flanks] *= 0.53
        paint += ((wash - y1) * mid)[..., None]
        dark = np.clip((96 - y1) / 84, 0.0, 1.0) * mid
        paint += dark[..., None] * np.array([5, 2, 11], "f4")
        # Tint broad light planes with the material hue, leaving small props alone.
        chalk = np.clip((y1 - 90) / 90, 0.0, 1.0) * mid
        paint += chalk[..., None] * np.array([9, 4, -6], "f4")
        # Snow is painted in wide sweeps. Thin atmospheric shapes along the
        # leeward edges come from the existing cast and occlusion buffers.
        snow_sky = snow & (v.n[..., 2] > 0.43)
        pool = np.clip((daylight - 0.24) * 1.4 + (ambient - 0.8) * 0.8, 0.0, 1.0)
        snow_wash = np.array([-17, -2, 14], "f4") + pool[..., None] * np.array([25, 13, -5], "f4")
        paint[snow_sky] += snow_wash[snow_sky] * (1 - 0.65 * flanks[snow_sky, None])
        # Broken cream-lit panes and the varnished wood beneath them.
        paint[glass & ~flanks] += [4, 2, -6]
        paint[mat("emerald", "green", "patina")] += [0, 8, 5]
        paint[paving & ~mat("road")] += [4, 1, -3]
        paint[brick & ~flanks] += [8, 0, -1]
    edge, lead = boundaries(v, lit, y, x)
    # Nib pressure varies by support. Hard cuts carry most of the line.
    edge[paving & v.floor] *= 0.40
    edge[glass] *= 0.38
    edge[veg] *= 0.42
    edge[flanks] *= 0.84
    edge[snow] *= 0.58
    edge[brass] *= 0.67
    edge[light] *= 0.21
    if details:
        change = np.zeros_like(paint)

        def mark(m, value, tint=(1.0, 0.94, 0.80)):
            val = value if np.isscalar(value) else value[m]
            change[m] += (wear[m] * val)[:, None] * np.asarray(tint, "f4")

        # Flat motifs use integer projected surface coordinates. Tall vertical
        # walls follow structural height, horizontal and pitched faces use depth.
        face_u = np.where(np.abs(v.n[..., 0]) > 0.77, s, x)
        face_v = np.where(v.n[..., 2] > 0.60, s, -z)
        scuff = choose(x // 7, y // 3, 27)
        chips = stencil(face_u, face_v, 36, "flake", (39, 19), 143)
        brush = stencil(face_u, face_v, 18, "dry", (29, 12), 138)
        mark((ashlar | brick) & ~v.floor, chips * 32)
        mark(ashlar, brush * 24)
        mark(brick, brush * 19)
        # Mortar only at occasional corners of existing brick rows.
        course = z // 8
        u = face_u + (course % 2) * 9
        block = choose(u // 18, course, 7)
        mark(brick & (z % 8 == 6) & (u % 18 < 7) & (block < 98), 33)
        mark(brick & (z % 8 < 3) & (u % 18 == 1) & (block < 98), -23)
        # Wood grain changes direction on thin uprights.
        grain = stencil(face_u, face_v, 9, "knot", (35, 10), 163)
        standing = stencil(face_u, face_v, 52, "knot", (31, 9), 147, down=True)
        mark(siding, grain * 25)
        mark(wood, standing * 23)
        # Painted rails catch gold along a short section of the upper moulding.
        rails = mat("emerald", "green", "shutter", "post", "darkwood", "wine", "board")
        cap, foot = vertical_run(rails)
        long = rails & (cap + foot > 4) & (cap + foot < 23)
        cut = choose(x // 14, (y - cap) // 5, 63)
        mark(long & (cap == 1) & (cut > 86), 42, (1.18, 1.0, 0.58))
        mark(long & (foot == 1) & (cut > 58), -18)
        # Indicate cracks at the exposed lips of a few shingles.
        row = (s + 1) // 9
        u = x + (row % 2) * 7
        shingle = choose(u // 15, row, 49)
        bright = (shingle < 164) & (u % 15 >= 1) & (u % 15 <= 5 + (shingle % 7))
        mark(roofs & ((s + 1) % 9 == 2) & bright, 33, (0.94, 1.0, 1.06))
        mark(roofs & ((s + 1) % 9 == 3) & bright & (u % 15 <= 2), 26)
        mark(roofs & ((s + 1) % 9 == 7) & (u % 15 >= 9) & (shingle > 152), -26)
        # Selected hatch groups inside shadow, away from the open road.
        cross = stencil(x, y, 81, "cut", (19, 10), 198)
        hatching = (
            (shade | (ambient < 0.69))
            & ~v.floor
            & (roofs | wood | ashlar | brick | siding | mat("canvas"))
        )
        mark(hatching, cross * 22)
        # Cast shadows are continuous. Short groups of diagonal lines live
        # exclusively on the shaded side, including the floor of the alley.
        bright_floor = ((daylight > 0.13) & paving).astype("uint8")
        margin = np.asarray(Image.fromarray(bright_floor).filter(ImageFilter.MaxFilter(13))) > 0
        elbow = (x + y) % 4 == 0
        mark(paving & shade & margin & elbow & (scuff < 201), -13, (1.21, 0.91, 0.68))
        # Broken reflections belong to the visible panes, never the mullions.
        band = (x - y - (y // 3)) % 73
        mark(glass & (band < 11), 30, (0.89, 0.99, 1.16))
        mark(glass & (band == 1) & (scuff < 198), 24, (0.90, 0.98, 1.25))
        mark(glass & (band >= 14) & (band < 16), 33, (0.92, 0.96, 1.20))
        mark(glass & (band > 39) & (band < 66), -18, (0.75, 0.87, 1.0))
        sill = glass & ~near(glass, 1, 0)
        mark(glass & near(sill, 2, 0) & (scuff < 168), 20, (0.92, 1.0, 1.07))
        top, bottom = vertical_run(glass)
        wide = glass & (top + bottom > 9)
        mark(wide & (top <= 2), -29, (1.17, 0.96, 0.67))
        mark(wide & (top == 3) & ((x + y) % 3 == 0), -14, (1.12, 0.98, 0.74))
        mark(wide & (band == 0) & (top > 2), 48, (1.0, 1.0, 1.15))
        # A milky reflected edge taking the shape of the sash.
        mark(wide & near(~glass, 0, -1) & (bottom > 1) & (top > 3), 42, (0.82, 1.0, 1.22))
        # Small speculars are hand-limited in length. Dark contact shadows stay.
        spark = (scuff < 163) & (ambient > 0.57)
        mark(bottles & ~near(bottles, 0, -1), 52, (0.85, 1.0, 1.1))
        mark(bottles & ~near(bottles, 0, 1), -32, (1.2, 1.0, 0.86))
        mark(bottles & ~near(bottles, 1, 0), -36)
        top, bottom = vertical_run(bottles)
        mark(bottles & (top == 1) & (bottom > 2), 51, (1.0, 1.0, 1.09))
        mark(brass & ~near(brass, -1, 0) & spark, 58, (1.1, 1.0, 0.76))
        mark(metal & lead & spark, 26, (1.0, 1.0, 0.95))
        mark((wood | ashlar | siding | roofs | mat("canvas")) & lead & spark, 29)
        # Pavement and snow need resting areas between densely engraved surfaces.
        slash = stencil(x, y, 57, "chalk", (63, 16), 116)
        mark(snow, slash * 25, (0.9, 1.0, 1.2))
        snow_brush(v, snow, x, y, mark)
        mark(paving & (daylight > 0.32), slash * 15)
        mark(snow & ~near(snow, 1, 0) & (scuff < 157), -19, (1.27, 0.95, 0.50))
        mark(veg & lead & (scuff < 115), 19)
        paint += np.clip(change, -41, 68)
        if audit is not None:
            audit["strokes"] = (np.max(np.abs(change), axis=-1) >= 1) & ~keep
    if drawing:
        # Preserve a small share of shallow occlusion lines from the common pass.
        edge = np.maximum(edge, np.asarray(v.edge, "f4") * 0.24)
        edge[rear] = 0
        # Mix only on the near object's side, with a weak echo of its pigment.
        color = np.array([18, 15, 28], "f4") + 0.046 * surface
        color[snow] += [17, 25, 29]
        color[veg] += [6, 9, 2]
        color[rear] += [15, 18, 20]
        color[glass] += [12, 8, 4]
        paint += (color - paint) * edge[..., None]
        if audit is not None:
            audit["dark"] = (edge > 0.55) & ~keep
    # Cap only *new* isolated spikes. Lettering and pre-existing highlights
    # retain their original value and one-pixel line segments stay crisp.
    paint[keep] = rgb[keep]
    single = isolated(np.clip(paint, 0, 255))
    candidate = (np.abs(single) > 24) & (np.abs(isolated(rgb.astype("f4"))) < 24) & ~keep
    candidate &= ~light
    paint[candidate] -= (single[candidate] - np.sign(single[candidate]) * 17)[:, None]
    out = np.clip(np.rint(paint), 0, 255).astype("uint8")
    out[keep] = rgb[keep]
    return out


def apply(v, rgb):
    """Return a new uint8 RGB image, preserving original lettering and background."""
    return render(v, rgb)
