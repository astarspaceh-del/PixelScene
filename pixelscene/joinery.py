"""Reusable three-dimensional joinery, door lettering and seeded foliage."""

from math import cos, pi, sin
from random import Random

from .architecture import Draft

PALETTE = {
    "dark": ("2c2429", "darkwood"),
    "walnut": ("654135", "beam"),
    "wood": ("885940", "plank"),
    "pine": ("ad7952", "cedar"),
    "oak": ("926044", "timber"),
    "moss": ("294442", "green"),
    "paint": ("38605d", "enamel"),
    "verdigris": ("468176", "verdigris"),
    "ink": ("191c29", "iron"),
    "iron": ("494452", "iron"),
    "brass": ("b77a38", "gilt"),
    "fine": ("deb771", "brass"),
    "stone": ("8e7e6f", "limestone"),
    "mortar": ("706568", "stone"),
    "plinth": ("786568", "marble"),
    "facing": ("ac9b85", "marble"),
    "paper": ("d3b78a", "paper"),
    "carpet": ("923335", "carpet"),
    "velvet": ("6c2537", "velvet"),
    "fold": ("ac3d3c", "velvet"),
    "wall": ("866153", "damask"),
    "floor": ("876e5d", "parquet_panel"),
    "slate": ("403541", "slate"),
    "leather": ("264b49", "leather"),
    "tuft": ("426663", "upholstery"),
    "fern": ("386249", "leaf"),
    "sprout": ("86904e", "leaf"),
    "needle": ("244437", "needles"),
    "earth": ("a35534", "terracotta"),
    "cool": ("778fa2", "pane"),
    "water": ("526579", "glass"),
    "gold": ("efc888", "letter"),
    "coal": ("241c28", "plain"),
    "inkblue": ("324460", "plain"),
    "red": ("943629", "velvet"),
}


def palette(s):
    for name, (rgb, finish) in PALETTE.items():
        s.material(name, rgb, finish="pane" if finish == "glass" else finish)
    for name, rgb, finish, k in [
        ("glass", "6391b4", "window", 0.71),
        ("amber", "df873c", "amber", 0.72),
        ("wick", "ffe6a0", "light", 1.0),
        ("fire", "ff742d", "flame", 0.95),
        ("shine", "e5b462", "gilt", 0.47),
    ]:
        s.material(name, rgb, emission=k, finish=finish)


def column(p, x, s, h, H, r=6):
    for a, b, t, m in [
        (h, h + 9, 1.4, "dark"),
        (h + 9, h + 12, 1.25, "brass"),
        (h + 12, H - 14, 0.89, "walnut"),
        (H - 14, H - 12, 1.09, "brass"),
        (H - 12, H - 5, 1.26, "wood"),
        (H - 5, H, 1.52, "dark"),
    ]:
        p.box(m, x - t * r, x + t * r, s - t * r * 0.58, s + t * r * 0.58, a, b)
    for u in (-0.63, 0, 0.63):
        p.box("wood", x + r * u - 1, x + r * u + 1, s + r * 0.49, s + r * 0.59, h + 15, H - 16)


def woodwork(p, a, b, s, h, H):
    p.box("wall", a, b, s - 12, s, h, H)
    for z, t, m, d in [
        (0, 7, "dark", 5),
        (7, 22, "walnut", 2),
        (28, 2, "brass", 3),
        (30, 3, "wood", 4),
    ]:
        p.box(m, a, b, s, s + d, h + z, h + z + t)
    for x in range(a, b - 3, 17):
        p.box("dark", x, x + 2, s + 2, s + 3, h + 6, h + 28)
    for z, t, m in [(H - 11, 4, "walnut"), (H - 7, 2, "fine"), (H - 5, 6, "wood")]:
        p.box(m, a, b, s, s + 5, z, z + t)


def panel_door(s, name, x, depth, z, label, height_scale=1):
    """Place a numbered panel door at its threshold. Width 60, nominal height 78."""
    p = Draft(s, name, x, depth, z, group="doors")
    p.box("dark", x - 24, x + 24, depth - 6, depth + 1, z, z + 74)
    p.box("moss", x - 19, x + 19, depth + 1, depth + 2, z, z + 70)
    for zz, h in [(5, 17), (28, 36)]:
        p.box("paint", x - 16, x + 16, depth + 2, depth + 3, z + zz, z + zz + h)
        p.box("moss", x - 14, x + 14, depth + 3, depth + 4, z + zz + 2, z + zz + h - 2)
    for u in (x - 23, x + 23):
        p.box("wood", u - 3, u + 3, depth - 2, depth + 5, z, z + 72)
        p.box("walnut", u - 1, u + 1, depth + 5, depth + 6, z + 7, z + 69)
        p.box("brass", u - 4, u + 4, depth - 2, depth + 7, z + 67, z + 71)
    p.box("dark", x - 30, x + 30, depth - 4, depth + 8, z + 72, z + 78)
    p.box("brass", x - 26, x + 26, depth + 4, depth + 9, z + 71, z + 73)
    p.box("brass", x - 12, x + 12, depth + 4, depth + 5, z + 43, z + 55)
    p.box("ink", x - 11, x + 11, depth + 5, depth + 6, z + 44, z + 54)
    p.mark("ink", x, depth + 6, z + 53, [["word", [0, 0], "#ffe2a4", str(label)]])
    p.bead("brass", x + 13, depth + 7, z + 26, 2.2, 1.64, 2.1)
    p.box("stone", x - 23, x + 23, depth + 1, depth + 13, z, z + 1.5)
    p.scale_height(height_scale)
    return p


def plant(s, name, x, d, z, seed, r=1):
    p = Draft(s, name, x, d, z, group="garden")
    rng = Random(seed)
    p.rod("earth", (x, d, z), (x, d, z + 19 * r), 8 * r, 13 * r, n=12)
    p.rod("brass", (x, d, z + 15 * r), (x, d, z + 18 * r), 13.6 * r, n=12)
    p.rod("dark", (x, d, z + 19 * r), (x, d, z + 20 * r), 11 * r, n=12)
    for j in range(16):
        a = j * pi * 0.764
        k = rng.uniform(9, 23) * r
        h = rng.uniform(10, 29) * r
        root = (x, d, z + 19 * r)
        mid = (x + cos(a) * k * 0.65, d + sin(a) * k * 0.36, z + 22 * r + h)
        tip = (x + cos(a) * k, d + sin(a) * k * 0.53, z + 18 * r + h - rng.uniform(-9, 10) * r)
        p.rod("needle", root, mid, r * 0.85, 0.34 * r, n=4)
        p.rod("fern", mid, tip, r * 1.2, 0.26 * r, n=4)
        for j2 in range(6):
            t = 0.2 + 0.135 * j2
            u = x + (mid[0] - x) * t
            v = d + (mid[1] - d) * t
            H = root[2] + (mid[2] - root[2]) * t
            m = rng.choice(["needle", "fern", "sprout"])
            p.rod(
                m, (u, v, H), (u + (-1) ** j2 * r * 5, v + 1.2, H + r * 4), 1.95 * r, 0.16 * r, n=4
            )

    return p
