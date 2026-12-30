# 示例美术临摹自《人格解体》，仅供研究，禁止商用。脚本商用范围见仓库根目录 LICENSE.md。
"""金穗磨坊 / The Golden Sheaf. Static sprite at 1 px per world unit.
All positions in modelling space, x right, y back, z up.
Use --omit sails to detach the assembly and keep the fixed bearing.
ROTOR is the axle centre. PITCH sets the angle of the first spar.
"""

import itertools
from math import atan, cos, pi, radians, sin, sqrt, tau
from random import Random

from pixelscene import Scene

ROTOR = (0, -66, 217)
LEAN = radians(12)
PITCH = atan(3 / 5)


def palette(s):
    colors = {
        "ink": "302235",
        "iron": "413247",
        "ironlit": "826373",
        "pine": "123f44",
        "turq": "14756e",
        "sea": "229787",
        "mint": "81c59a",
        "ox": "622737",
        "russet": "982e2b",
        "red": "d6402b",
        "berry": "f35231",
        "poppy": "ff7340",
        "gold": "f3bc4e",
        "lemon": "ffe589",
        "ivory": "ffefb7",
        "cream": "ffdda0",
        "linen": "ffecc3",
        "twill": "efbc77",
        "umber": "4e2930",
        "bark": "72352d",
        "nut": "97492c",
        "fir": "bc6939",
        "hickory": "de8a43",
        "edge": "ffbf63",
        "grout": "6c4c4c",
        "clay": "bf7150",
        "blush": "d68e60",
        "pale": "eebe85",
        "rock": "957465",
        "flag": "bc9980",
        "cap": "e3c292",
        "silt": "a76c43",
        "dust": "e2a258",
        "track": "e9b568",
        "sod": "42512d",
        "moss": "77932e",
        "grass": "9bb936",
        "lightgrass": "bdd03c",
        "pear": "d9d948",
        "shade": "245138",
        "deep": "163e35",
        "green": "397533",
        "leaf": "6a9f30",
        "sunleaf": "afc937",
        "pea": "d6df54",
        "straw": "eba132",
        "wheat": "ffce4b",
        "bronze": "ac6325",
        "white": "fff6d7",
    }
    for k, v in colors.items():
        s.material(k, v)
    for m, c, tex in [
        ("plaster", "ffe7b8", "plaster"),
        ("lime", "f7d9a8", "plaster"),
        ("stone", "ac8571", "brick"),
        ("fieldstone", "877073", "brick"),
        ("soil", "905534", "plaster"),
        ("meadow", "96b333", "plaster"),
        ("timber", "613038", "wood"),
        ("oak", "b86336", "wood"),
        ("door", "1a8676", "wood"),
        ("roof", "bd3729", "tile"),
    ]:
        s.material(m, c, tex)
    s.material("husk", "ffc141", emission=0.38)
    s.material("kernel", "ffe56f", emission=0.45)
    s.material("ash", "ffca74", emission=0.32)
    s.material("willow", "cb7532", emission=0.28)
    s.material("amber", "ffae43", "glass", 0.82)
    s.material("sun", "fff59e", emission=1)
    s.material("lit", "ffe16d", emission=0.95)


def at(a, r, z, u=0):
    """Outward radius r, tangential displacement u. Zero angle faces the path."""
    return (r * sin(a) + u * cos(a), -r * cos(a) + u * sin(a), z)


def strip(p, m, a, b, r, t, z, h):
    p.prism(m, [at(a, r, z), at(b, r, z), at(b, t, z), at(a, t, z)], (0, 0, h))


def disk(p, m, z, h, r, t=None, n=24):
    p.beam(m, (0, 0, z), (0, 0, z + h), r, t, n)


def panel(p, m, a, r, x, z, w, h, d=2, slope=0):
    p.prism(
        m,
        [
            at(a, r, z, x),
            at(a, r, z, x + w),
            at(a, r - h * slope, z + h, x + w),
            at(a, r - h * slope, z + h, x),
        ],
        at(a, d, 0),
    )


def tower(p):
    disk(p, "fieldstone", 0, 7, 65, 64)
    disk(p, "stone", 7, 16, 63, 61)
    disk(p, "rock", 22, 3, 62, 61)
    disk(p, "cap", 25, 2, 62, 61)
    disk(p, "lime", 26, 62, 60, 50)
    disk(p, "plaster", 87, 114, 50, 34)
    for z, r, h, m in [
        (72, 54, 4, "timber"),
        (76, 54, 2, "fir"),
        (86, 52, 8, "bark"),
        (94, 51, 3, "oak"),
        (97, 50, 2, "pale"),
        (182, 38, 3, "nut"),
        (185, 38, 8, "door"),
        (192, 40, 6, "timber"),
        (198, 42, 4, "gold"),
    ]:
        disk(p, m, z, h, r, r - 0.4)
    # Small islands of exposed earthen brick, kept clear of the openings.
    rng = Random(4)
    for deg, z, count in [
        (-35, 31, 3),
        (37, 66, 2),
        (74, 29, 3),
        (-81, 56, 2),
        (-34, 112, 2),
        (43, 103, 3),
        (32, 161, 2),
        (-62, 160, 3),
        (78, 138, 1),
        (-13, 173, 2),
        (88, 117, 1),
    ]:
        for j in range(count):
            q = z + j * 3.8
            r = 60 - (q - 26) * 10 / 62 if q < 87 else 50 - (q - 87) * 16 / 114
            for k in range(1 + (j == 0)):
                a = radians(deg) + (0.5 * (j % 2) + k - 0.5) * 8 / r
                panel(
                    p,
                    rng.choice(("clay", "blush", "pale", "pale")),
                    a,
                    r - 1,
                    -3.6,
                    q,
                    7.1,
                    3,
                    1.35,
                    0.143,
                )
    for i in range(12):
        a = (i + 0.5) * tau / 12
        p.beam("timber", at(a, 38, 182), at(a, 47, 196), 1.85, 2.6, 6)


def gallery(p):
    """Z=0 is the walking surface. Both the deck and its handrail are hollow rings."""
    n = 24
    for i in range(n):
        a, b = (i - 0.5) * tau / n, (i + 0.5) * tau / n
        for j in range(3):
            k, end = a + (b - a) * j / 3, a + (b - a) * (j + 1) / 3
            strip(p, ("oak", "hickory", "fir")[(i + j) % 3], k, end, 48, 84, -4, 4)
        for r, inner, z, h, mat in [
            (84, 78, -8, 5, "timber"),
            (85, 81, -4, 3, "nut"),
            (85, 80, -1.5, 1.7, "hickory"),
            (83, 80, 5, 2.5, "nut"),
            (83, 80, 16, 2.5, "bark"),
            (84, 79, 18, 2.5, "hickory"),
        ]:
            strip(p, mat, a, b, inner, r, z, h)
        for m, z, h, r in [("bark", -6, 26, 2.25), ("oak", 18.5, 4, 2.8), ("edge", 22, 1.6, 2.85)]:
            p.beam(m, at(a, 81.5, z), at(a, 81.5, z + h), r, sides=6)
        if i % 2 == 1:
            mid = (a + b) / 2
            p.beam("timber", at(mid, 50, -6), at(mid, 84, -6), 3.4, sides=6)
            p.beam("timber", at(mid, 54, -32), at(mid, 80, -7), 3.2, 3.8, 6)
            p.beam("fir", at(mid, 55, -29, 2.5), at(mid, 78, -6, 2.5), 1.1, sides=5)
            p.beam("bark", at(mid, 55, -34), at(mid, 55, -18), 4.4, sides=6)


def crown(p):
    # Separate flared eave courses with staggered radial seams.
    disk(p, "timber", -6, 6, 49, 51)
    disk(p, "gold", -3, 2, 51.5)
    disk(p, "ox", -1, 3, 52)
    disk(p, "russet", 0, 60, 43, 3)
    rng = Random(40)
    courses = [
        (0, 53),
        (6, 44),
        (13, 38),
        (20, 34),
        (28, 30),
        (36, 26),
        (44, 21),
        (51, 15),
        (57, 8),
        (60, 3),
    ]
    for j, ((z, r), (h, t)) in enumerate(itertools.pairwise(courses)):
        n = (32, 28, 24, 24, 20, 20, 16, 12, 8)[j]
        for i in range(n):
            a, b = (i + j * 0.5) * tau / n, (i + j * 0.5 + 1) * tau / n
            mat = rng.choice(("red", "red", "berry", "russet", "berry", "red"))
            p.prism(
                mat,
                [at(a, r, z), at(b, r, z), at(b, t - 2, h + 0.4), at(a, t - 2, h + 0.4)],
                (0, 0, -2.2),
            )
            if (i * 3 + j) % 5 != 2:
                p.prism(
                    "poppy" if mat != "russet" else "red",
                    [
                        at(a, r, z + 0.1),
                        at(b, r, z + 0.1),
                        at(b, r - 0.9, z + 1.1),
                        at(a, r - 0.9, z + 1.1),
                    ],
                    (0, 0, -0.9),
                )
    disk(p, "iron", 57, 6, 9, 3, 12)
    disk(p, "gold", 61, 4, 5, 3, 10)
    disk(p, "iron", 63, 20, 1.25, n=8)
    p.oval("gold", (0, 0, 83), (3, 3, 3))

    # A notched, windblown streamer.
    def stripe(i, x, t, z, h, y, tip):
        def pt(k, b):
            return (x + (t - x) * k, y + (tip - y) * k, z + (h - z) * k - b)

        for m, b, d in [("gold", 0, 2), ("red", 2, 9), ("gold", 9, 11)]:
            if i == 2 and b == 2:
                for start, end in [(2, 5.5), (5.5, 9)]:
                    u, tip = (1, 0.34) if start == 2 else (0.34, 1)
                    p.prism(m, [pt(0, start), pt(u, start), pt(tip, end), pt(0, end)], (0, 1, 0))
            else:
                p.prism(m, [pt(0, b), pt(1, b), pt(1, d), pt(0, d)], (0, 1, 0))

    for i, panel in enumerate(
        [(1, 13, 81, 84, 0, 2), (13, 23, 84, 81, 2, 1), (23, 34, 81, 82, 1, -2)]
    ):
        stripe(i, *panel)


def bearing(p):
    # Companion part on the roof side of the removable iron coupling.
    p.box("timber", (-16, -4, -20), (16, 25, 9))
    p.prism("turq", [(-16, -4, 8), (16, -4, 8), (0, -4, 25)], (0, 25, 0))
    for sg in [-1, 1]:
        p.prism("roof", [(0, -9, 28), (sg * 22, -9, 7), (sg * 22, 24, 7), (0, 24, 28)], (0, 0, -4))
        p.beam("ivory", (0, -10, 26), (sg * 21, -10, 6), 1.65, sides=6)
        p.beam("fir", (sg * 14, -5, -17), (sg * 14, -5, 8), 2)
    p.box("oak", (-19, -7, -20), (19, 18, -15))
    for m, r, d in [
        ("umber", 13, 7),
        ("gold", 11, 8),
        ("iron", 9, 10),
        ("ironlit", 6, 12),
        ("ink", 4, 13),
    ]:
        p.beam(m, (0, -3, 0.6), (0, -d, d * 0.21), r, sides=16)


def rotor(p):
    """One assembly. Four identical frames with eight bays and three columns each."""
    ca, sa = cos(LEAN), sin(LEAN)

    def axial(x, t, d):
        return (x, t * sa - d * ca, t * ca + d * sa)

    for i in range(4):
        a = PITCH + i * pi / 2

        def pt(u, v, d, a=a):
            t = u * sin(a) + v * cos(a)
            return axial(u * cos(a) - v * sin(a), t, d)

        def bar(m, x, y, X, Y, d, h):
            p.prism(m, [pt(x, y, d), pt(X, y, d), pt(X, Y, d), pt(x, Y, d)], (0, -ca * h, sa * h))

        bar("umber", 0, -6, 129, 2, -3, 5)
        bar("oak", 9, -5, 129, 1, 2, 2)
        bar("ash", 10, -5, 128, -3, 4, 0.7)
        for u in [15, 29, 120, 126]:
            bar("iron", u, -6.4, u + 2.6, 2.5, 1, 4)
        # Partly reefed linen, two ranks of open lattice and a vermilion hem.
        bar("linen", 33, 1, 128, 11, -2, 1.1)
        bar("linen", 103.5, 10, 128, 31, -2, 1.1)
        bar("red", 116, 1, 128, 31, -0.7, 0.5)
        for v in [11, 21, 31]:
            w = 1.55 if v == 31 else 1.15
            bar("bark", 32, v - w, 129, v + w, -1, 2.6)
            bar("ash" if v == 31 else "willow", 32, v - w, 129, v + 0.2, 1.6, 0.8)
        for j in range(9):
            u = 33 + 11.8 * j
            w = 1.65 if j in (0, 8) else 1.18
            bar("nut", u - w, 0, u + w, 32.6, 0.35, 2.5)
            bar("ash" if j in (0, 8) else "willow", u - w, 1, u + 0.25, 32.6, 2.85, 0.6)
        for u in (34, 127):
            bar("gold", u - 1.5, -3.3, u + 1.5, -0.2, 4.2, 1)
            bar("lemon", u - 1.5, 29, u + 1, 31.8, 3.5, 1)
    for m, d, h, r, t in [
        ("iron", -15, 18, 6, 6),
        ("umber", 2, 4, 15, 15),
        ("gold", 6, 2, 14, 13),
        ("turq", 8, 3, 12, 11),
        ("ink", 11, 2, 8, 8),
        ("gold", 13, 3, 7, 5),
        ("lemon", 16, 1, 4, 4),
    ]:
        p.beam(m, axial(0, 0, d), axial(0, 0, d + h), r, t, 16)
    p.oval("white", (-2, -16.8, 5.9), (1.8, 1, 1.5), 6, 3)
    for i in range(8):
        a = i * pi / 4
        p.oval("ivory", axial(9.7 * cos(a), 9.7 * sin(a), 11), (1.1, 1.1, 1.1), 6, 3)


def entrance(p):
    # The spring line of the arched fanlight is 32 above the sill.
    p.box("timber", (-21, 0, 0), (21, 20, 33))
    for m, rad, d in [("timber", 21, 0), ("ox", 17, -1), ("gold", 15, -2), ("amber", 13, -3)]:
        p.beam(m, (0, 18, 32), (0, d, 32), rad, sides=28)
    for j in range(11):
        a, b = j * pi / 11 + 0.012, (j + 1) * pi / 11 - 0.012
        r = 24 if j == 5 else 21
        p.prism(
            ("pale", "cap", "flag")[j % 3] if j != 5 else "ivory",
            [(k * cos(q), -4, 32 + k * sin(q)) for q, k in [(a, 17), (a, r), (b, r), (b, 17)]],
            (0, 5, 0),
        )
    for j in range(1, 6):
        a = j * pi / 6
        p.beam("nut", (0, -4, 32), (13 * cos(a), -4, 32 + 13 * sin(a)), 0.87, sides=5)
    p.oval("lit", (0, -4, 32), (4, 1.8, 4))
    p.box("pine", (-16, -4, 0), (16, 0, 32))
    p.box("nut", (-16, -5, 31), (16, -3, 33.5))
    p.box("gold", (-16, -5.5, 32), (16, -4, 33))
    for i in range(6):
        x = i * 5 - 15
        p.box("sea" if i in (0, 2, 5) else "door", (x, -5, 1), (x + 4.6, -4, 30))
    for sg in (-1, 1):
        x = 19 * sg
        for j in range(4):
            p.box(("flag", "pale")[j % 2], (x - 2.5, -4, 8 * j), (x + 2.5, 1, 8 * j + 7.6))
        for z in [5, 25]:
            p.box("pine", (sg * 8 - 6, -6, z), (sg * 8 + 6, -5, z + 2.7))
            p.box("iron", (sg * 11 - 4, -7, z + 0.4), (sg * 11 + 4, -6, z + 2))
            p.oval("gold", (sg * 9, -7, z + 1), (1, 1, 1))
        p.box("mint", (sg * 14 - 1, -5.3, 1), (sg * 14 + 1, -5, 30))
    p.box("pine", (-1, -6, 0), (1, -5, 30))
    p.beam("iron", (5, -5, 15), (5, -7, 15), 3)
    p.oval("gold", (5, -8, 15), (2, 2, 2))
    p.box("iron", (-17, -6, 0), (17, 2, 1.8))


def stairs(p):
    for i in range(3):
        t = 3 * (i + 1)
        w = 26 - i
        y = i * 9
        p.box("rock", (-w, y, 0), (w, y + 10, t))
        p.box("cap", (-w - 1, y - 0.4, t - 1.6), (w + 1, y + 10, t + 0.1))
        for x in (-12, 8):
            p.box("flag", (x + i * 3, y, t + 0.1), (x + 1 + i * 3, y + 9, t + 0.25))


def lantern(p):
    p.beam("iron", (0, 10, 13), (0, -13, 13), 1.4)
    p.beam("iron", (0, 9, 4), (0, -8, 13), 1.15)
    p.box("iron", (-1.5, 3, 3), (1.5, 11, 14))
    p.beam("iron", (0, -12, 13), (0, -12, 8), 1)
    for m, z, h, r, t in [("iron", -7, 2, 3, 5), ("amber", -5, 10, 4, 4.5), ("pine", 5, 5, 7, 1.5)]:
        p.beam(m, (0, -12, z), (0, -12, z + h), r, t, 6)
    for k in (-3, 3):
        p.beam("iron", (k, -14, -6), (k, -14, 5), 0.8, sides=5)
    p.box("sun", (-1.5, -16.5, -3), (1.5, -16, 3))
    p.box("iron", (-1, -15, 8), (1, -13, 14))


def opening(p, a, w, h, loft=False):
    def box(m, x, z, W, H, d, e):
        panel(p, m, a, d, x, z, W, H, e, 0.143)

    # Recessed joinery, a pair of blue-green shutters and a sloping drip board.
    box("timber", -w, 0, 2 * w, h, -5, 8)
    box("nut", -w + 1, 1, 2 * w - 2, h - 2, 3, 1)
    y = 10 if loft else 2
    box("amber", -w + 3, y, 2 * w - 6, h - 3 - y, 4, 1)
    box("lit", -w + 3, y + 2, 2 * w - 6, 3, 5, 0.25)
    box("bark", -1, y, 2, h - 3 - y, 5, 1.3)
    for z in [y, (h + y) / 2 - 2, h - 4]:
        box("bark", -w + 2, z, 2 * w - 4, 1.8, 5, 1.5)
    for sg in (-1, 1):
        if loft:
            box("door", sg * w * 0.5 - w * 0.36, 1, w * 0.72, 8, 4, 2)
        x = sg * (w + 3.8)
        box("pine", x - 3.4, 1, 6.8, h - 2, -4, 6)
        box("turq", x - 2.8, 2, 5.6, h - 4, 2, 1)
        for z in (4, h - 6):
            box("sea", x - 3, z, 6, 2, 3, 1)
    box("bark", -w - 3, -2, w * 2 + 6, 3, -2, 10)
    box("edge", -w - 3, 0.5, w * 2 + 6, 1.2, 1, 7)
    box("bark", -w - 2, h, w * 2 + 4, 3, -3, 10)
    box("red", -w - 3, h + 2, w * 2 + 6, 2, -2, 10)
    if loft:
        p.prism(
            "turq",
            [at(a, -3, h + 4, -w - 4), at(a, -3, h + 4, w + 4), at(a, -5, h + 16)],
            at(a, 10, 0),
        )
        for k in (-1, 1):
            p.beam("nut", at(a, 6, h + 4, k * (w + 6)), at(a, 5, h + 18), 2.8, sides=6)
            p.beam("cream", at(a, 8, h + 4, k * (w + 6)), at(a, 7, h + 18), 1.2, sides=6)
        p.beam("gold", at(a, 4, h + 9), at(a, 7, h + 9), 3, sides=8)


def ivy(p, seed, spans):
    rng = Random(seed)
    for x0, z0, t in spans:
        for j in range(t):
            x = x0 + 3 * sin(j * 1.5) + rng.uniform(-2, 2)
            z = z0 - j * 3
            r = 4.7 - j * 0.17
            p.oval(rng.choice(("deep", "shade", "green")), (x, 0, z), (r, 3, r * 0.9), 6, 3)
            p.oval(
                rng.choice(("leaf", "sunleaf", "leaf")),
                (x - 1, -2, z + 1),
                (r * 0.72, 2, r * 0.63),
                5,
                3,
            )
            if rng.random() < 0.45:
                p.oval(
                    rng.choice(("berry", "gold", "poppy")), (x + 1, -4, z), (1.7, 1.6, 1.8), 6, 3
                )


def meadow(p):
    rng = Random(716)
    n = 56
    shape = [rng.uniform(0.955, 1.035) for i in range(n)]

    def rim(i, z, r=1):
        a = i * tau / n
        return (151 * r * shape[i % n] * sin(a), -122 * r * shape[i % n] * cos(a), z)

    for i in range(n):
        for m, z, h, r in [
            (rng.choice(("bark", "grout", "soil")), -13, 6, 0.96),
            (rng.choice(("silt", "soil", "soil")), -9, 7, 0.99),
            (rng.choice(("moss", "leaf", "sod")), -4, 3.9, 1),
            ("meadow", -0.5, 0.5, 1.002),
        ]:
            p.prism(m, [(0, 0, z), rim(i, z, r), rim(i + 1, z, r)], (0, 0, h))
        for j in range(3):
            x, y, _ = rim(i, 0, rng.uniform(0.95, 1.005))
            x += rng.uniform(-4, 4)
            p.oval(
                rng.choice(("grass", "lightgrass", "leaf")),
                (x, y, -1.5),
                (rng.uniform(3, 7), 5, 3),
                6,
                3,
            )
    for i in range(115):
        a = rng.random() * tau
        r = rng.uniform(0.52, 0.93)
        x, y = 147 * sin(a) * r, 118 * cos(a) * r
        p.oval(
            rng.choice(("moss", "grass", "lightgrass", "grass")),
            (x, y, 0.05),
            (rng.uniform(3, 10), rng.uniform(3, 8), 0.32),
            7,
            3,
        )


def path(p):
    rows = [(0, 0, 21), (-3, -10, 23), (-15, -21, 24), (-30, -28, 22), (-36, -32.8, 17)]
    for (x, y, w), (u, v, t) in itertools.pairwise(rows):
        p.prism(
            "track",
            [(x - w, y, 0.5), (x + w, y, 0.5), (u + t, v, 0.5), (u - t, v, 0.5)],
            (0, 0, -1),
        )
    rng = Random(37)
    for j, (x, y, w) in enumerate(rows[:-1]):
        for i in range(4):
            r = rng.uniform(4, 7)
            p.oval(
                rng.choice(("pale", "dust", "cap", "flag")),
                (x + i * 11 - 18, y - 3, 0.6),
                (r, 5, 1.25),
                7,
                4,
            )


def fence(p):
    for i in range(4):
        x, y = 17 * i, i * 6
        if i < 3:
            for z in [6, 13]:
                p.beam("bark", (x, y, z), (x + 17, y + 6, z), 2.3, sides=5)
                p.beam("hickory", (x, y, z + 1.6), (x + 17, y + 6, z + 1.6), 1.15, sides=5)
        p.box("oak", (x - 2, y - 2, 0), (x + 2, y + 2, 18))
        p.box("edge", (x - 2, y - 2, 18), (x + 2, y + 2, 19))
        p.oval("iron", (x, y - 2, 13), (1, 1, 1), 5, 3)


def field(p):
    rng = Random(227)
    for j in range(7):
        for i in range(9):
            x, y = i * 7 - j * 1.6 + rng.uniform(-2, 2), -j * 9 + 0.8 * i
            z = rng.uniform(18, 25) - j * 0.8
            p.beam("bronze", (x, y, 0), (x + 2, y, z), 3, 2.6, 5)
            for k in (-1, 1):
                h = z + rng.uniform(-3, 4)
                a = (x + 2 * k, y + k, 0)
                b = (x + 2 * k + 2, y + k, h)
                c = (x + 2 * k + 5, y + k, h + 9)
                p.beam("straw", a, b, 1.2, sides=4)
                p.beam(rng.choice(("gold", "husk", "husk", "kernel")), b, c, 2.45, 1, 6)
                p.beam(
                    "kernel",
                    (c[0] - 1, c[1] - 0.3, c[2] - 1),
                    (c[0] + 1, c[1], c[2] + 3),
                    1.22,
                    0.4,
                    4,
                )
                p.beam("wheat", (a[0], a[1], 5), (x + k * 6, y - 3, h), 1.5, 0.2, 4)


def apple(p):
    rng = Random(75)
    p.beam("bark", (0, 0, 0), (-4, 0, 32), 7, 4, 7)
    p.beam("nut", (-3, -3, 4), (-6, -2, 32), 2, 1.7, 5)
    for x, y, z, r in [
        (-19, 5, 33, 14),
        (15, 8, 38, 17),
        (-10, 2, 50, 16),
        (4, 7, 60, 16),
        (-18, -3, 44, 14),
        (3, -6, 40, 17),
        (16, -2, 50, 13),
        (-5, -2, 57, 12),
        (4, -12, 33, 11),
        (-9, -10, 41, 8),
    ]:
        p.beam("bark", (-3, 0, 14), (x, y, z), 3, 1.7, 6)
        p.oval("shade", (x, y, z - 3), (r, r, r * 0.84), 8, 5)
        p.oval("green", (x - 2, y - 1, z + 1), (r * 0.94, r, r * 0.86), 8, 5)
        for j in range(15):
            a = j * 2.4
            t = rng.random() * r * 0.97
            X, Y, Z = x + t * cos(a), y + t * sin(a), z + sqrt(r * r - t * t) * 0.91
            m = (
                rng.choice(("leaf", "sunleaf", "leaf", "green"))
                if X < x + 4
                else rng.choice(("green", "leaf"))
            )
            q = rng.uniform(3.2, 6)
            p.oval(m, (X, Y, Z), (q, q, q * 0.79), 6, 4)
            if j % 3 == 1:
                p.oval(
                    "sunleaf" if m == "green" else "pea",
                    (X - 2, Y - 1, Z + q * 0.58),
                    (q * 0.6, q * 0.6, q * 0.45),
                    6,
                    3,
                )
        for j in range(3):
            u, v, w = x + rng.uniform(-r * 0.7, r * 0.7), y - r * 0.9, z + rng.uniform(-4, 7)
            p.oval("red", (u, v, w), (2.8, 2.8, 3.1), 7, 4)
            p.oval("poppy", (u - 1, v - 1.4, w + 1.6), (1.4, 1, 1.4), 5, 3)


def border(p, seed, width):
    rng = Random(seed)
    for j in range(width // 2):
        x, y = rng.uniform(-width * 0.5, width * 0.5), rng.uniform(-8, 8)
        r = rng.uniform(4, 8)
        p.oval("green", (x, y, r * 0.34), (r, r, r * 0.83), 7, 4)
        for k in (-1, 1):
            u, v, w = x + rng.uniform(-3, 3), y + rng.uniform(-4, 4), r + rng.uniform(-2, 6)
            p.beam(
                rng.choice(("leaf", "sunleaf", "pea")), (x, y, 2), (u + k * 4, v, w), 2.5, 0.4, 5
            )
        if j % 3:
            h = w + 2
            p.oval(
                rng.choice(("berry", "red", "white", "ivory", "poppy")),
                (u, v, h),
                (2.7, 2.4, 2.6),
                6,
                3,
            )
            p.oval("lemon", (u, v - 1, h + 1.8), (1.25, 1.25, 1.1), 5, 3)


def barrel(p):
    disk(p, "oak", 0, 12, 9, 11, 14)
    disk(p, "oak", 12, 12, 11, 9, 14)
    for z, r in [(2, 10), (6, 10.7), (17, 10.9), (22, 10.1)]:
        disk(p, "iron", z, 2, r, n=14)
    disk(p, "edge", 24, 1.5, 9.5, n=14)
    disk(p, "nut", 25.5, 0.2, 8, n=14)
    for x in [-4, 0, 4]:
        p.box("bark", (x, -6, 25.7), (x + 0.7, 6, 25.9))


def sacks(p):
    for x, y, r, h in [(0, 0, 10, 23), (13, -9, 9, 18)]:
        p.oval("twill", (x, y, h * 0.43), (r, r, h * 0.62), 10, 5)
        p.beam("linen", (x, y, 3), (x, y, h * 0.79), r * 0.84, r * 0.94, 10)
        p.beam("cream", (x, y, h * 0.79), (x - 2, y, h + 1), r * 0.94, r * 0.39, 9)
        p.beam("nut", (x - 2, y, h), (x - 2, y, h + 2), 4, sides=8)
        p.beam("twill", (x - 2, y, h + 2), (x - 1, y, h + 6), 3, 6, 8)
        for z in (5, 8):
            p.beam("russet", (x, y, z), (x, y, z + 1.6), r * 1.025, sides=10)
        p.beam("turq", (x, y - 3, 12), (x, y - r - 1, 12), 3.5, sides=6)
        p.beam("gold", (x, y - r, 12), (x, y - r - 1.5, 12), 1.7, sides=6)


def sheaf(p):
    # Enamelled sheaf of wheat on a hanging board, viewed between the two rails.
    for x in (-9, 9):
        p.beam("iron", (x, 3, 16), (x, 0, 9), 1.35, sides=5)
    for m, r, h, y in [("umber", 14, 11, 1), ("gold", 13, 10, -1), ("pine", 12, 9, -2)]:
        p.prism(
            m,
            [
                (x, y, z)
                for x, z in (
                    (-r, -h + 4),
                    (-r + 4, -h),
                    (r - 4, -h),
                    (r, -h + 4),
                    (r, h - 4),
                    (r - 4, h),
                    (-r + 4, h),
                    (-r, h - 4),
                )
            ],
            (0, 2, 0),
        )
    for i in [-1, 0, 1]:
        p.beam("twill", (i * 2, -3, -7), (i * 4, -3, 2), 0.9, sides=5)
        p.beam("gold", (i * 3, -3, -1), (i * 6, -3, 6 - abs(i)), 2.1, 0.6, 6)
        p.oval("lemon", (i * 5 - 1, -4, 4 - abs(i)), (1.3, 1, 2), 5, 3)
    p.box("berry", (-4, -5, -4), (4, -3, -2))


def grass_detail(p):
    rng = Random(525)
    for i in range(150):
        a, r = rng.uniform(0, tau), rng.uniform(0.65, 0.965)
        x, y = 144 * r * sin(a), 111 * r * cos(a)
        if -66 < x < 30 and y < -78:
            continue
        for k in range(3):
            h = rng.uniform(2, 6)
            u = x + k * 2
            p.beam(
                rng.choice(("lightgrass", "leaf", "pea", "pear")),
                (u, y, 0),
                (u + 2 * (k - 1), y + 0.5, h),
                1.25,
                0.18,
                4,
            )
        if i % 3 == 1:
            p.oval(
                rng.choice(("white", "wheat", "white", "lemon")),
                (x, y - 1, h),
                (1.45, 1.4, 1.4),
                5,
                3,
            )
    for x, y, r in [
        (-123, -52, 6),
        (-112, -61, 4),
        (-119, -65, 3),
        (28, -97, 5),
        (34, -95, 3),
        (92, -68, 6),
        (103, -65, 4),
        (-58, -95, 5),
        (-63, -96, 3),
        (-87, -41, 4),
    ]:
        p.oval("flag", (x, y, 1), (r, r * 0.7, r * 0.7), 7, 4)


def build():
    s = Scene((336, 368), base=297, elevation=24, offset=168)
    palette(s)
    # Terrain and crops, placed relative to the centre of the stone footing.
    ground = "orchard"
    meadow(s.part("meadow", (0, 0, 0), ground))
    grass_detail(s.part("tufts", (0, 0, 0), ground))
    path(s.part("path", (0, -82, 0), ground))
    fence(s.part("fence", (82, -48, 0), ground))
    field(s.part("wheat", (85, 21, 0), ground))
    apple(s.part("apple", (-115, 11, 0), ground))
    for name, x, y, w, k in [
        ("hedge", -103, -19, 61, 5),
        ("poppies", -71, -76, 57, 2),
        ("daisies", 60, -85, 46, 9),
        ("verge", 113, -51, 42, 7),
    ]:
        border(s.part(name, (x, y, 0), ground), k, w)

    # Permanent structure, entrance and the gallery at z = 88.
    tower(s.part("tower", (0, 0, 0), "mill"))
    for name, deg, r, z, w, h in [
        ("west", -54, 59, 32, 10, 25),
        ("east", 54, 59, 32, 10, 25),
        ("loft", 0, 49, 94, 12, 36),
        ("left", -60, 46, 109, 8, 21),
        ("right", 60, 46, 109, 8, 21),
    ]:
        opening(s.part(name, at(radians(deg), r, z), "mill"), radians(deg), w, h, name == "loft")
    stairs(s.part("steps", (0, -94, 0), "mill"))
    entrance(s.part("gate", (0, -65, 9), "mill"))
    lantern(s.part("lamp", (-27, -53, 43), "mill"))
    gallery(s.part("gallery", (0, 0, 88), "mill"))
    sheaf(s.part("sheaf", (0, -86, 93), "mill"))
    ivy(s.part("vine", (-43, -74, 92), "mill"), 45, [(-7, 4, 5), (0, 7, 10), (5, 3, 5), (9, 3, 3)])

    crown(s.part("roof", (0, 0, 198), "mill"))
    bearing(s.part("bearing", (0, -44, 212.3), "mill"))
    barrel(s.part("barrel", (-75, -44, 0), "harvest"))
    sacks(s.part("grain", (65, -54, 0), "harvest"))

    rotor(s.part("sails", ROTOR, "rotor"))
    return s
