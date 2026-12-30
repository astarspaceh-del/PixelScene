# 示例美术临摹自《人格解体》，仅供研究，禁止商用。脚本商用范围见仓库根目录 LICENSE.md。
"""Lemon terrace. Local coordinates keep both planters portable."""

from math import cos, sin, tau

from pixelscene import Scene


def palette(s):
    for name, rgb, texture in [
        ("limewash", "e8b993", "plaster"),
        ("flag", "c4afaa", "brick"),
        ("foot", "77617a", "brick"),
        ("walnut", "603443", "wood"),
        ("oak", "ab5c3c", "wood"),
        ("shutter", "27817f", "wood"),
        ("roof", "2a666e", "tile"),
    ]:
        s.material(name, rgb, texture)
    for name, rgb in {
        "brass": "fbb756",
        "ivory": "ffebbd",
        "mint": "56beac",
        "soil": "472836",
        "clay": "ed6437",
        "blue": "269cae",
        "olive": "88b83c",
        "green": "42a75d",
        "pine": "13694c",
        "peach": "ff7060",
        "sun": "ffe156",
    }.items():
        s.material(name, rgb)
    s.material("amber", "ffb747", "glass", emission=0.88)
    s.material("cream", "ffde82", "glass", emission=0.92)


def architecture(s):
    floor = s.part("terrace", (80, 6, 0), "house")
    floor.box("foot", (-72, 0, -9), (72, 79, -2))
    floor.box("flag", (-72, 0, -2), (72, 79, 0))
    for i in range(-4, 4):
        floor.box("ivory", (18 * i, -1, -3), (18 * i + 17.5, 5, 0.7))
    for x in [-69, 69]:
        for y in [4, 39, 71]:
            floor.box("shutter", (x - 3, y - 3, 0), (x + 3, y + 3, 17))
            floor.box("brass", (x - 4, y - 4, 17), (x + 4, y + 4, 20))
        for z in [6, 14]:
            floor.box("shutter", (x - 1, 4, z), (x + 1, 71, z + 2))
    wall = s.part("wall", (80, 75, 0), "house")
    wall.box("limewash", (-71, 0, 0), (71, 9, 48))
    wall.box("foot", (-71, -1, 0), (71, 0, 8))
    for x in [-70, -48, 48, 70]:
        wall.box("walnut", (x - 2, -2, 0), (x + 2, 1, 47))
    wall.box("walnut", (-72, -4, 43), (72, 9, 47))
    wall.box("roof", (-74, -6, 47), (74, 10, 50))
    wall.box("mint", (-74, -7, 46), (74, -5, 48))
    window = s.part("window", (80, 75, 0), "house")
    window.box("walnut", (-29, -3, 10), (29, 0, 42))
    for i, x in enumerate([-26, -12, 2, 16]):
        for z, h in [(14, 14), (30, 9)]:
            window.box("amber" if i in (0, 3) else "cream", (x, -4, z), (x + 11, -3, z + h))
    for x in [-44, 30]:
        window.box("shutter", (x, -3, 12), (x + 14, -1, 41))
        for z in [14, 19, 24, 29, 34, 39]:
            window.box("mint", (x + 1, -4, z), (x + 13, -3, z + 1.5))
    window.box("oak", (-32, -11, 9), (32, 0, 13))
    window.box("brass", (-32, -11, 12), (32, 0, 14))


def planter(p, radius, height, color):
    for low, high, a, b, mat in [
        (0, height, 0.69, 0.98, color),
        (2, 4, 0.77, 0.78, "ivory"),
        (height - 5, height - 3, 1, 1, "ivory"),
        (height - 3, height, 1.08, 1.08, color),
        (height, height + 0.4, 0.89, 0.89, "soil"),
    ]:
        p.beam(mat, (0, 0, low), (0, 0, high), radius * a, radius * b, 12)


def lemon(p):
    planter(p, 13, 19, "clay")
    p.beam("oak", (0, 0, 18), (1, 0, 47), 2.3, 1.5)
    for x, y, z, mat, radius in [
        (-12, 3, 40, "green", 9),
        (12, 1, 41, "olive", 8),
        (-7, 3, 51, "olive", 10),
        (7, 2, 52, "green", 10),
        (1, 0, 59, "olive", 8),
        (1, -4, 43, "pine", 9),
        (-10, -5, 48, "green", 8),
        (7, -5, 50, "green", 7),
    ]:
        p.beam("oak", (0, 0, 31), (x, y, z), 1.3, 0.8)
        p.oval(mat, (x, y, z), (radius, radius * 0.9, radius), 7, 4)
    for x, y, z in [(-13, -7, 42), (-5, -11, 49), (8, -10, 46), (14, -4, 39), (3, -6, 56)]:
        p.oval("sun", (x, y, z), (3.1, 3.1, 3.8), 6, 3)


def daisies(p):
    planter(p, 12, 12, "blue")
    for i in range(9):
        a = i * tau / 9
        x, y = 10 * cos(a), 9 * sin(a)
        z = 21 + (3 if i % 2 else 0) + y * 0.3
        p.beam("green", (0, 0, 12), (x, y, z), 1.3)
        p.oval("olive" if i % 2 else "green", (x, y, z - 4), (6, 5, 5), 6, 3)
        p.oval("ivory" if i % 3 else "peach", (x, y - 1, z + 1), (4, 4, 3.3), 6, 3)
        p.oval("brass", (x, y - 3, z + 3), (1.7, 1.8, 1.5), 5, 3)


def build():
    s = Scene((160, 104), base=97, elevation=32)
    palette(s)
    architecture(s)
    lemon(s.part("lemon", (55, 34, 0), "garden"))
    daisies(s.part("daisies", (106, 27, 0), "garden"))
    return s
