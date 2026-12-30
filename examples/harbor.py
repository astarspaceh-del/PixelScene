# 示例美术临摹自《人格解体》，仅供研究，禁止商用。脚本商用范围见仓库根目录 LICENSE.md。
"""The Last Ferry — a postal stop on an island quay."""

from math import cos, pi, sin
from random import Random

from examples.cart import add_cart
from pixelscene import Scene


def palette(s):
    colors = {
        "iron": "25304a",
        "steel": "64748a",
        "gold": "eaa44b",
        "rope": "e5b974",
        "wine": "962f37",
        "red": "e44c35",
        "cream": "f6daa0",
        "paper": "fff1c6",
        "teal": "166366",
        "leather": "9e5532",
        "mint": "4fa98e",
        "jade": "237875",
        "leaf": "4d8653",
        "lime": "99b846",
        "pine": "214d4a",
        "coral": "ff8660",
        "grout": "484357",
        "lightstone": "c5b19a",
        "foam": "9ae2ca",
    }
    for name, color in colors.items():
        s.material(name, color)
    for name, color, pattern in [
        ("wood", "ae6540", "wood"),
        ("oak", "d79658", "wood"),
        ("trim", "58343a", "wood"),
        ("shingle", "bc4a32", "tile"),
        ("copper", "35857b", "tile"),
        ("stone", "998684", "brick"),
        ("plaster", "e5ad72", "plaster"),
        ("pavers", "b39b87", "brick"),
        ("sea", "267b8e", "water"),
    ]:
        s.material(name, color, pattern)
    s.material("honey", "ffae45", "glass", 0.84)
    s.material("glow", "ffe98a", emission=1)
    s.material("glaze", "619eac", "glass", 0.2)


def quay(p):
    p.box("stone", (-168, -87, -24), (168, 87, -2))
    p.box("pavers", (-168, -87, -2), (168, 87, 0))
    for x in range(-168, 168, 21):
        p.box("lightstone", (x, -88, -5), (x + 20.6, -80, 1))
    for x in (-169, 161):
        for y in range(-80, 84, 18):
            p.box("lightstone", (x, y, -5), (x + 8, y + 17.5, 1))
    for x in (-155, -68, 64, 155):
        for z, r, mat in [(0, 6, "trim"), (7, 6.5, "rope"), (10, 6, "wood")]:
            p.beam(mat, (x, -85, z - 5 if not z else z), (x, -85, z + 7 if z != 7 else 10), r)
        p.beam("oak", (x, -85, 17), (x, -85, 18), 5)
    for x in (-155, 64):

        def point(i, x=x):
            return (x + 87 * i / 12, -85, 11 - 9 * sin(pi * i / 12))

        for i in range(12):
            p.beam("rope", point(i), point(i + 1), 1.1, sides=5)


def terrace(p):
    p.box("stone", (-116, 0, 0), (116, 97, 14))
    p.box("lightstone", (-118, -2, 14), (118, 98, 17))
    for i in range(5):
        y = -45 + i * 9
        top = 3.4 * (i + 1)
        p.box("stone", (12, y, 0), (91, y + 9, top))
        p.box("lightstone", (11, y - 0.6, top - 1.9), (92, y + 9, top))
        for x in (7, 92):
            p.box("stone", (x, y, 0), (x + 5, y + 9, top + 4))
            p.box("cream", (x - 0.5, y, top + 3), (x + 5.5, y + 9, top + 5))


def roof_slope(p, mat, a, b, width, thickness):
    x, y, z = a
    X, Y, Z = b
    p.prism(mat, [a, (x + width, y, z), (X + width, Y, Z), b], (0, 0, -thickness))


def office(p):
    p.box("plaster", (-103, 0, 0), (101, 66, 81))
    for x in (-103, 6, 97):
        p.box("trim", (x, -3, 0), (x + 6, 2, 81))
        p.box("oak", (x + 1, -4, 3), (x + 4, -3, 79))
    for z, mat, h in [(0, "stone", 11), (10, "trim", 4), (70, "wood", 6), (75, "trim", 6)]:
        p.box(mat, (-104, -3, z), (103, 0, z + h))
    roof_slope(p, "shingle", (-112, -12, 86), (-112, 37, 113), 221, 6)
    roof_slope(p, "wine", (-112, 79, 86), (-112, 37, 113), 221, 6)
    p.beam("wine", (-113, 37, 113), (110, 37, 113), 3)
    for x in (-111, -56, -1, 54, 108):
        p.beam("red", (x, -12, 86), (x, 37, 113), 1.6)
    for z, h, mat in [(77, 4, "trim"), (81, 2, "gold"), (83, 4, "wine")]:
        p.box(mat, (-113, -14, z), (110, -11, z + h))
    for x in (-111, 105):
        p.box("gold", (x, -15, 78), (x + 5, -11, 87))
    # Chimney and a brass-capped flue
    p.box("stone", (-91, 31, 105), (-72, 49, 132))
    for z, mat in [(129, "trim"), (133, "lightstone"), (136, "iron")]:
        p.box(mat, (-93, 29, z), (-70, 51, z + 4))
    p.box("grout", (-89, 33, 140), (-74, 47, 140.3))


def counter(p):
    p.box("trim", (-47, -7, 5), (47, 0, 62))
    for j in range(3):
        x = -42 + j * 29
        p.box("honey", (x, -8, 22), (x + 26, -7, 56))
        for u in (x - 1, x + 12, x + 25):
            p.box("wood", (u, -10, 21), (u + 2, -8, 57))
        p.box("trim", (x, -10, 43), (x + 26, -8, 45))
        p.box("teal", (x, -8, 7), (x + 26, -7, 17))
        p.box("jade", (x + 2, -9, 9), (x + 24, -8, 15))
    for x in (-48, 44):
        p.box("teal", (x, -13, 0), (x + 5, 0, 65))
        p.box("mint", (x + 1, -14, 8), (x + 3, -13, 60))
    p.box("wood", (-50, -17, 17), (50, -6, 21))
    p.box("gold", (-50, -18, 20), (50, -7, 22))
    for i, mat in enumerate(("teal", "cream", "red", "wood", "rope", "iron")):
        x = i * 6 - 35
        p.box(mat, (x, -14, 22), (x + 5, -10, 29 + i % 3 * 2))
        p.box("paper", (x, -14.5, 24), (x + 5, -14, 25))
    for i in range(4):
        p.box(("paper", "red")[i % 2], (16, -15, 22 + 2 * i), (32 - i, -10, 24 + 2 * i))
    for i in range(13):
        x = -52 + i * 8
        mat = "jade" if i % 2 == 0 else "paper"
        roof_slope(p, mat, (x, -27, 60), (x, -1, 73), 8, 3)
        p.box(mat, (x, -28, 55), (x + 8, -26, 60))
        p.oval(mat, (x + 4, -27, 55), (4, 1, 3))


def lantern(p, x, y, z):
    p.beam("iron", (x, y, z - 8), (x, y, z - 6), 3, 5)
    p.beam("glow", (x, y, z - 6), (x, y, z + 5), 4, 6)
    p.beam("iron", (x, y, z + 5), (x, y, z + 10), 8, 2)
    p.oval("gold", (x, y, z + 11), (2, 2, 2))
    for u in (-1, 1):
        p.beam("iron", (x + u * 3, y - 2, z - 6), (x + u * 5, y - 3, z + 5), 0.9)


def porch(p):
    p.box("teal", (-39, 0, 0), (39, 29, 83))
    p.prism("jade", [(-39, 0, 83), (39, 0, 83), (0, 0, 122)], (0, 49, 0))
    for i in (-1, 1):
        for m, w, z in (("trim", 47, 127), ("copper", 47, 132)):
            p.prism(m, [(0, -9, z), (w * i, -9, z - w), (w * i, 51, z - w), (0, 51, z)], (0, 0, -5))
        p.beam("cream", (0, -10, 128), (46 * i, -10, 82), 2)
        p.beam("gold", (0, -10, 132), (46 * i, -10, 86), 1.5)
        x = i * 33
        p.box("trim", (x - 4, -5, 0), (x + 4, 1, 81))
        p.box("mint", (x - 2, -6, 7), (x + 2, -5, 74))
        for z in (0, 68, 78):
            p.box("gold" if z == 68 else "wood", (x - 5, -7, z), (x + 5, 1, z + 5))
    for z in (70, 79):
        p.box("trim", (-38, -5, z), (38, 0, z + 4))
    # Recessed red door with a tall lit fanlight
    p.box("trim", (-21, -3, 0), (21, 0, 68))
    p.box("wine", (-17, -4, 1), (17, -3, 62))
    p.box("red", (-15, -5, 4), (15, -4, 60))
    p.box("gold", (-13, -6, 27), (13, -5, 58))
    p.box("honey", (-11, -7, 29), (11, -6, 56))
    for z in (38, 49):
        p.box("trim", (-11, -8, z), (11, -7, z + 2))
    p.box("trim", (-1, -8, 29), (1, -7, 56))
    for x in (-12, 2):
        p.box("wine", (x, -6, 6), (x + 10, -5, 21))
        p.box("red", (x + 2, -7, 8), (x + 8, -6, 19))
    p.oval("gold", (12, -8, 25), (2.4, 2.4, 2.4))
    p.box("gold", (-7, -7, 22), (7, -6, 26))
    p.box("trim", (-6, -8, 23), (6, -7, 25))
    for radius, mat, y in ((17, "trim", -3), (15, "gold", -4), (13, "iron", -5), (11, "honey", -6)):
        p.beam(mat, (0, 0, 96), (0, y, 96), radius, sides=20)
    for i in (-1, 1):
        p.beam("trim", (0, -7, 96), (i * 11, -7, 96), 1)
        p.beam("trim", (0, -7, 96), (0, -7, 96 + i * 11), 1)
    for x in (-25, 25):
        p.beam("iron", (x, 0, 62), (x, -10, 62), 1.4)
        lantern(p, x, -10, 50)


def beacon(p):
    for a, b, r, t, mat in [
        (0, 6, 10, 9, "iron"),
        (6, 12, 8, 6, "steel"),
        (12, 28, 6, 4, "iron"),
        (28, 79, 3, 2, "iron"),
        (79, 85, 4, 3, "gold"),
    ]:
        p.beam(mat, (0, 0, a), (0, 0, b), r, t)
    p.beam("iron", (-4, 0, 81), (20, 0, 81), 2)
    p.beam("iron", (0, 0, 64), (15, 0, 81), 1.5)
    p.beam("gold", (18, 0, 77), (18, 0, 83), 1.5)
    lantern(p, 18, 0, 65)
    p.oval("gold", (0, 0, 87), (3, 3, 4))


def planter(p, seed):
    rng = Random(seed)
    p.beam("wine", (0, 0, 0), (0, 0, 17), 9, 14)
    p.beam("red", (0, 0, 14), (0, 0, 19), 15)
    p.beam("trim", (0, 0, 19), (0, 0, 20), 13)
    for i in range(26):
        a = i * 2.4
        r = rng.uniform(2, 15)
        x, y, z = r * cos(a), r * sin(a), 39 - r + rng.uniform(-3, 3)
        p.oval(("pine", "leaf", "lime")[i % 3], (x, y, z - 4), (6, 5, 7), 6, 3)
        if i % 3:
            p.oval(("coral", "red", "cream")[i % 3], (x, y, z + 2), (3.3, 3, 3), 6, 3)


def insignia(p):
    # Enamel envelope and wing-shaped strips on a freestanding roof sign.
    for x in (-17, 17):
        p.box("iron", (x - 1, 0, 0), (x + 2, 4, 18))
    for i in (-1, 1):
        for j in range(3):
            z = 11 + j * 4
            p.beam("gold", (i * 15, 0, z), (i * (23 + j * 5), 0, z + 2), 1.7)
    p.box("trim", (-19, -2, 5), (19, 3, 28))
    p.box("gold", (-18, -3, 6), (18, -2, 27))
    p.box("teal", (-17, -4, 7), (17, -3, 26))
    p.box("cream", (-12, -5, 10), (12, -4, 23))
    for x in (-12, 12):
        p.beam("wine", (x, -6, 23), (0, -6, 15), 1)
        p.beam("leather", (x, -6, 10), (x * 0.3, -6, 17), 0.8)
    p.oval("red", (0, -7, 15), (2.5, 1, 2.5))


def postbox(p):
    p.beam("iron", (0, 0, 0), (0, 0, 5), 14, 13, sides=12)
    p.beam("wine", (0, 0, 5), (0, 0, 10), 12, 10, sides=12)
    p.beam("red", (0, 0, 10), (0, 0, 40), 10, sides=12)
    for z in (10, 33, 40):
        p.beam("gold", (0, 0, z), (0, 0, z + 1.5), 11, sides=12)
    p.beam("wine", (0, 0, 42), (0, 0, 45), 13, sides=12)
    p.beam("red", (0, 0, 45), (0, 0, 51), 13, 4, sides=12)
    p.oval("gold", (0, 0, 52), (2, 2, 3))
    p.box("iron", (-8, -11, 34), (8, -8, 39))
    p.box("gold", (-9, -12, 39), (9, -9, 41))
    p.box("wine", (-7, -10, 14), (7, -7, 30))
    p.box("paper", (-5, -11, 19), (5, -9, 27))
    for z in (21, 24):
        p.box("leather", (-4, -12, z), (4, -11, z + 1))


def mooring(p):
    for x in (-15, 15):
        p.beam("trim", (x, 0, 0), (x, 0, 32), 4.5)
        p.beam("oak", (x, 0, 32), (x, 0, 33), 4)
    for z in (10, 23):
        p.box("wood", (-20, -2, z), (20, 2, z + 5))

    def loop(i):
        return (12 * cos(i * pi / 8), -6, 18 + 12 * sin(i * pi / 8))

    for i in range(16):
        p.beam("paper" if i % 4 < 2 else "red", loop(i), loop(i + 1), 3.6)


def gull(p):
    for x in (-2, 2):
        p.beam("gold", (x, 0, 0), (x, 0, 5), 0.8)
    p.oval("paper", (0, 0, 7), (8, 4, 4))
    p.oval("steel", (1, -2, 8), (6, 3, 2.5))
    p.beam("iron", (4, 0, 8), (11, 0, 10), 2.6, 0.6)
    p.oval("paper", (-6, 0, 11), (4, 4, 4))
    p.beam("gold", (-8, 0, 10), (-14, 0, 10), 2, 0.4)
    p.oval("iron", (-7, -3.7, 12), (1, 1, 1))


def build():
    s = Scene((384, 240), base=242)
    palette(s)
    s.part("tide").box("sea", (0, -40, -14), (384, 450, -12))
    quay(s.part("quay", (192, 119, 0), "pier"))
    terrace(s.part("steps", (192, 104, 0), "pier"))
    office(s.part("office", (192, 133, 17), "post"))
    insignia(s.part("sign", (143, 121, 103), "post"))
    gull(s.part("roost", (273, 170, 133), "birds"))
    mooring(s.part("buoy", (47, 201, 0), "pier"))
    postbox(s.part("mailbox", (329, 81, 0), "delivery"))
    gull(s.part("lookout", (347, 34, 18), "birds"))
    counter(s.part("counter", (143, 133, 17), "post"))
    porch(s.part("porch", (243, 119, 17), "post"))
    planter(s.part("dahlias", (98, 114, 17), "garden"), 3)
    planter(s.part("poppies", (297, 114, 17), "garden"), 4)
    beacon(s.part("beacon", (54, 79, 0), "pier"))
    add_cart(s.part("cart", (165, 64, 0), "delivery"))
    return s
