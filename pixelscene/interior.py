"""Reusable lobby parts. +Y recedes, +Z is height. Origin is floor centre
unless noted. All routines append geometry to the caller's movable Part.
"""

from math import ceil, cos, pi, sin
from random import Random


def palette(scene):
    for key, value in {
        "oak": "995f42 wood",
        "dark": "503339 wood",
        "walnut": "6b4035 wood",
        "plaster": "bc9368 plaster",
        "stone": "998478 brick",
        "tile": "8a7867",
        "inlay": "594953",
        "velvet": "983439",
        "edge": "da9254",
        "brass": "c78b46",
        "ivory": "e2cda0",
        "iron": "312d40",
        "leaf": "41725d",
        "jade": "679259",
        "pine": "234849",
        "cloth": "256061",
        "cushion": "43817b",
        "glass": "659bc1 glass",
        "coal": "281d2d",
        "pot": "ae5940",
        "paper": "d8bc85",
    }.items():
        scene.material(key, *value.split())
    scene.material("lamp", "ffdf87", emission=1)
    scene.material("ember", "f46627", emission=0.94)
    scene.material("sky", "83b4db", "glass", emission=0.63)


def wall(p, width=120, height=112, depth=8, panels=4):
    """Front face on y=0, centred on x=0."""
    x = width / 2
    p.box("plaster", (-x, 0, 0), (x, depth, height))
    for z, h, d, mat in [
        (0, 8, 5, "dark"),
        (8, 29, 2, "walnut"),
        (37, 3, 5, "oak"),
        (40, 1.7, 4, "brass"),
        (height - 9, 6, 6, "dark"),
        (height - 4, 4, 8, "oak"),
    ]:
        p.box(mat, (-x, -d, z), (x, 0, z + h))
    for j in range(panels):
        a = -x + j * width / panels
        p.box("dark", (a, -4, 7), (a + 3, -2, 37))


def post(p, height=110, width=11):
    a = width / 2
    p.box("walnut", (-a, -a, 0), (a, a, height))
    p.box("oak", (-a * 0.52, -a - 1, 4), (a * 0.52, -a, height - 6))
    for z, h, k, m in [
        (0, 9, 1.42, "dark"),
        (9, 3, 1.21, "brass"),
        (height - 14, 3, 1.25, "brass"),
        (height - 11, 7, 1.46, "oak"),
        (height - 4, 4, 1.68, "dark"),
    ]:
        p.box(m, (-a * k, -a * k, z), (a * k, a * k, z + h))


def rail(p, start, end, height=28, spacing=11):
    """Inclined or horizontal railing. Endpoints are at floor height."""
    x, y, z = start
    u, v, w = end
    count = max(1, ceil(((u - x) ** 2 + (v - y) ** 2) ** 0.5 / spacing))
    for j in range(count + 1):
        t = j / count
        a, b, c = x + (u - x) * t, y + (v - y) * t, z + (w - z) * t
        r = 3.4 if j in (0, count) else 1.4
        p.beam("dark", (a, b, c), (a, b, c + height), r, sides=6)
        p.beam("oak", (a, b, c + 6), (a, b, c + height - 6), r * 1.42, r * 0.72, sides=6)
        if j in (0, count):
            p.oval("brass", (a, b, c + height + 3), (4, 4, 4))
    for h, m, r in [(3, "walnut", 2.1), (height, "oak", 2.8), (height + 2, "brass", 1.2)]:
        p.beam(m, (x, y, z + h), (u, v, w + h), r)


def stairs(p, width=86, rise=110, run=117, steps=13, carpet=True, rails=True):
    """Starts at foot centre. The top tread ends at (0,run,rise)."""
    if steps < 1 or min(width, rise, run) <= 0:
        raise ValueError("Stairs need positive dimensions and step count")
    a = width / 2
    for j in range(steps):
        y = run * j / steps
        Y = run * (j + 1) / steps
        z = rise * (j + 1) / steps
        p.box("walnut", (-a, y, 0), (a, Y, z))
        p.box("oak", (-a, y - 0.9, z - 1.8), (a, Y, z + 0.2))
        if carpet:
            for x, X, m in [
                (-a * 0.7, a * 0.7, "velvet"),
                (-a * 0.73, -a * 0.7, "edge"),
                (a * 0.7, a * 0.73, "edge"),
            ]:
                p.box(m, (x, y - 1, z - rise / steps), (X, Y, z + 0.64))
            p.box("dark", (-a * 0.7, y - 1.16, z - 2.15), (a * 0.7, y - 1, z - 0.88))
    if rails:
        for x in (-a + 2, a - 2):
            rail(p, (x, 0, rise / steps), (x, run, rise), spacing=run / steps)


def door(p, width=48, height=82):
    a = width / 2
    p.box("coal", (-a, -2, 0), (a, 0, height))
    p.box("walnut", (-a + 4, -4, 1), (a - 4, -2, height - 4))
    for x in (-a, a):
        p.box("dark", (x - 3, -7, 0), (x + 3, 0, height + 3))
        p.box("oak", (x - 1, -8, 1), (x + 1, -7, height))
    for z, Z in [(8, 0.34 * height), (0.4 * height, height - 9)]:
        p.box("oak", (-a + 8, -5, z), (a - 8, -4, Z))
        p.box("dark", (-a + 10, -6, z + 2), (a - 10, -5, Z - 2))
    p.box("oak", (-a - 6, -9, height), (a + 6, 0, height + 5))
    p.box("brass", (-a - 3, -8, height - 2), (a + 3, -5, height))
    p.oval("brass", (a - 7, -8, height * 0.48), (2.7, 2.7, 2.7))


def window(p, width=65, height=78, columns=3):
    a = width / 2
    p.box("sky", (-a, -2, 0), (a, 0, height))
    for j in range(columns + 1):
        x = -a + j * width / columns
        r = 3 if j in (0, columns) else 1.5
        p.box("dark", (x - r, -6, 0), (x + r, -2, height))
    for z in (0, height * 0.41, height * 0.81, height):
        p.box("dark", (-a, -6, z - 1.35), (a, -2, z + 1.35))
    p.box("oak", (-a - 6, -10, -5), (a + 6, 1, 0))
    p.box("brass", (-a - 5, -8, height + 1), (a + 5, -1, height + 4))
    for sign in (-1, 1):
        for j in range(3):
            x = (a + 4 * j) * sign
            p.beam("velvet", (x, -8, 1), (x, -8, height + 2), 3.7, 4.6)
            p.beam("edge", (x, -8, 25), (x, -8, 28), 4.1)


def sofa(p, seats=3):
    a = seats * 14 + 5
    for x in (-a + 5, a - 5):
        for y in (-12, 12):
            p.beam("dark", (x, y, 0), (x, y, 8), 2.8)
    p.box("dark", (-a, -16, 6), (a, 16, 13))
    p.box("cloth", (-a, 9, 12), (a, 17, 40))
    for i in range(seats):
        x = 28 * (i - (seats - 1) / 2)
        p.box("cloth", (x - 13, -16, 12), (x + 13, 10, 18))
        p.oval("cushion", (x, -3, 18), (14.3, 14.8, 4.5), 12, 6)
        p.oval("cloth", (x, 9, 31), (15, 7, 13.6), 12, 6)
        for u in (-6, 6):
            p.oval("brass", (x + u, 2, 31), (1.35, 1.35, 1.35))
    for x in (-a, a):
        p.box("cloth", (x - 4, -16, 10), (x + 4, 16, 27))
        p.beam("cushion", (x, -16, 27), (x, 14, 27), 5)
        p.oval("brass", (x, -17, 27), (2, 1, 2))


def hearth(p, width=82):
    a = width / 2
    p.box("stone", (-a, -12, 0), (a, 9, 61))
    p.box("coal", (-a + 11, -13, 4), (a - 11, -12, 45))
    for x in (-a + 6, a - 6):
        p.box("ivory", (x - 6, -20, 0), (x + 6, -12, 53))
        p.box("brass", (x - 2, -21, 5), (x + 2, -20, 51))
    for z, h, m in [(0, 5, "stone"), (48, 6, "ivory"), (54, 3, "brass"), (57, 6, "dark")]:
        p.box(m, (-a - 5, -23, z), (a + 5, 10, z + h))
    for i in range(-3, 4):
        x = i * 7
        top = 19 + (i * 19) % 16
        p.beam("ember", (x, -17, 7), (x + 3, -16, top), 5, 0.35)
        p.beam("lamp", (x, -19, 7), (x - 1, -18, top * 0.7), 3, 0.1)
        p.beam("iron", (x, -22, 5), (x, -22, 15), 1)
    p.beam("iron", (-27, -22, 14), (27, -22, 14), 1.4)


def chandelier(p, radius=28, drop=42, arms=6):
    """Ceiling pivot. Bulbs sit near local z = 9-drop."""
    p.beam("iron", (0, 0, 0), (0, 0, -drop), 1.6)
    p.oval("brass", (0, 0, -drop), (6, 6, 9))
    for i in range(arms):
        a = 2 * pi * (i + 0.16) / arms
        x, y = radius * cos(a), radius * sin(a)
        p.beam("brass", (0, 0, -drop), (x, y, 3 - drop), 1.5)
        p.beam("iron", (x, y, 3 - drop), (x, y, 7 - drop), 2.6)
        p.oval("lamp", (x, y, 11 - drop), (3.5, 3.5, 6.5))


def counter(p, width=108):
    a = width / 2
    p.box("walnut", (-a, -13, 0), (a, 12, 35))
    for z, h, m in [(0, 5, "dark"), (29, 2, "brass"), (34, 5, "oak")]:
        p.box(m, (-a - 3, -17, z), (a + 3, 15, z + h))
    for i in range(4):
        x = -a + i * width / 4
        p.box("oak", (x + 2, -14, 6), (x + width / 4 - 2, -13, 28))
        p.box("dark", (x + 4, -15, 8), (x + width / 4 - 4, -14, 26))
    p.box("paper", (-13, -8, 39), (8, 6, 40))
    p.beam("brass", (a - 14, -6, 39), (a - 14, -6, 41), 6)
    p.oval("brass", (a - 14, -6, 41), (4, 4, 4))


def plant(p, seed=4, height=46):
    rng = Random(seed)
    p.beam("pot", (0, 0, 0), (0, 0, 17), 7, 11)
    p.beam("brass", (0, 0, 14), (0, 0, 17), 11.8)
    p.beam("dark", (0, 0, 17), (0, 0, 18), 9)
    for i in range(15):
        a = 2 * pi * i / 15
        r = rng.uniform(9, 20)
        z = rng.uniform(height * 0.56, height)
        pos = (r * cos(a), r * sin(a), z)
        p.beam(("pine", "leaf", "jade")[i % 3], (0, 0, 17), pos, 2.4, 4.2, sides=5)
        p.beam(
            ("pine", "leaf", "jade")[i % 3],
            pos,
            (pos[0] * 1.19, pos[1] * 1.19, z + 7),
            4.2,
            0.2,
            sides=5,
        )
