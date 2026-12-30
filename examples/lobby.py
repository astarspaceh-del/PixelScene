"""Winter reading hotel. The first layout deliberately compresses the gallery."""

from pixelscene import Scene
from pixelscene import interior as kit


def hotel(compact=False):
    s = Scene((480, 320), base=319, elevation=35)
    kit.palette(s)
    s.material("ink", "28334b")
    s.material("distant", "496586", emission=0.38)

    def part(name, x, y, z=0, group="hall"):
        return s.part(name, (x, y, z), group)

    back = 234
    landing = 110
    front = 206 if compact else 154
    foot = 55
    x = 240 if compact else 288
    floor = part("floor", 0, 0)
    floor.box("inlay", (-5, -8, -5), (485, back, 0))
    for i in range(20):
        for j in range(10):
            floor.box(
                "tile" if (i + j) % 2 else "stone",
                (24 * i, 24 * j, 0),
                (24 * i + 23.8, 24 * j + 23.8, 0.25),
            )
    rug = part("runner", x, foot)
    rug.box("velvet", (-33, -75, 0.3), (33, 0, 0.87))
    for a in [-31, 29]:
        rug.box("edge", (a, -75, 0.86), (a + 2, 0, 1))
    kit.wall(part("lower", 240, back), 480, 110, panels=16)
    kit.wall(part("upper", 240, back, 110), 480, 142, panels=16)
    deck = part("balcony", 0, front, landing)
    deck.box("dark", (0, 0, -14), (480, back - front, -2))
    deck.box("oak", (0, -2, -3), (480, back - front, 0))
    deck.box("brass", (0, -3, -8), (480, 0, -6))
    kit.stairs(part("steps", x, foot), rise=landing, run=front - foot, steps=13)
    for i, (a, b) in enumerate([(4, x - 45), (x + 45, 476)]):
        kit.rail(part("rail" + str(i), 0, front, landing), (a, 0, 0), (b, 0, 0))
    for i, u in enumerate((10, x - 52, x + 52, 470)):
        kit.post(part("post" + str(i), u, front + 5), height=landing - 12)
    for i, u in enumerate((50, 142, 338, 430) if compact else (48, 143, 411)):
        door = part("door" + str(i), u, back - 5, landing)
        kit.door(door)
        if not compact:
            door.box("brass", (-9, -7, 53), (9, -6, 62))
            door.box("iron", (-8, -8, 54), (8, -7, 61))
            for j in range(i + 1):
                dx = 4 * j - 2 * i
                door.box("ivory", (dx - 1, -9, 55), (dx + 1, -8, 60))
    kit.window(part("moon", x, back - 5, landing + 22), width=71, height=88)
    kit.counter(part("desk", 100, 87, 0, "reception"), width=119)
    keys = part("keys", 100, back - 6 if compact else front + 14, 25 if compact else 0, "reception")
    if not compact:
        keys.box("walnut", (-58, 0, 0), (58, 11, 96))
        keys.box("oak", (-62, -11, 80), (62, 11, 85))
        keys.box("oak", (-58, -8, 0), (58, 0, 24))
    lift = 0 if compact else 19
    keys.box("dark", (-46, -6, lift), (46, 0, 62 + lift))
    for i in range(9):
        for j in range(5):
            a, b = i * 10 - 44, j * 11 + 4 + lift
            keys.box("oak", (a, -7, b), (a + 8, -6, b + 9))
            if (i + 3 * j) % 5:
                keys.box("brass", (a + 3, -9, b + 3), (a + 5, -7, b + 6))
    fire = part("fire", 401, back - 15 if compact else front + 2, 0, "lounge")
    if not compact:
        fire.box("stone", (-32, 9, 0), (32, 28, 100))
    kit.hearth(fire)
    fire.beam("dark", (0, 3, 77), (0, -13, 77), 14, sides=24)
    fire.beam("brass", (0, -13, 77), (0, -14, 77), 12, sides=24)
    fire.beam("ivory", (0, -14, 77), (0, -15, 77), 10, sides=24)
    for dx, dz in ((-7, 3), (3, 6)):
        fire.beam("iron", (0, -16, 77), (dx, -16, 77 + dz), 1.1)
    kit.sofa(part("sofa", 404, 80, 0, "lounge"))
    kit.plant(part("fern", 183, 88, 0, "reception"))
    kit.plant(part("ivy", 28, 57), seed=17, height=63)
    kit.chandelier(part("pendant", 175 if compact else 95, 120, 242 if compact else 293))
    if not compact:
        details(s)
        for j, u in enumerate((7, 196, 359, 473)):
            kit.post(part("pier" + str(j), u, back - 8, landing), height=139)
        lamp = part("bell_light", 65, 87, 39, "reception")
        lamp.beam("brass", (0, 0, 0), (0, 0, 2), 7)
        lamp.beam("brass", (0, 0, 2), (0, 0, 20), 1.9)
        lamp.beam("lamp", (0, 0, 17), (0, 0, 28), 10, 5, sides=12)
        lamp.oval("brass", (0, 0, 29), (2, 2, 2))
        for j, u in enumerate((228, 348)):
            kit.plant(part("fern_top" + str(j), u, front + 31, landing), seed=91 + j, height=41)
        table = part("table", 403, 29, 0, "lounge")
        for u in (-23, 23):
            for v in (-9, 9):
                table.beam("oak", (u, v, 0), (u, v, 17), 2.4, 1.6)
        table.box("dark", (-28, -13, 16), (28, 13, 20))
        table.box("oak", (-26, -12, 20), (26, 12, 21))
        table.box("paper", (-17, -5, 21), (-3, 5, 22))
        table.beam("ivory", (11, 1, 21), (11, 1, 28), 3, 4)
    return s


def details(s):
    # Keep the walking lane quiet. Use a contrasting woven border in the seating bay.
    rug = s.part("lounge_rug", (404, 54, 0.28), "lounge")
    for inset, mat in [(0, "dark"), (3, "edge"), (5, "velvet"), (8, "brass"), (9, "cloth")]:
        rug.box(mat, (-64 + inset, -51 + inset, 0), (64 - inset, 51 - inset, 0.22 + inset * 0.046))
    for u in (-45, 45):
        for y in (-29, 0, 29):
            rug.prism(
                "edge", [(u - 4, y, 1), (u, y - 6, 1), (u + 4, y, 1), (u, y + 6, 1)], (0, 0, 0.2)
            )
    view = s.parts["moon"]
    for j in range(11):
        a = -33 + j * 6
        h = 19 + (j * 17) % 25
        view.box("distant", (a, -2.6, 0), (a + 6, -2, h))
        view.prism("ink", [(a, -2.7, h), (a + 6, -2.7, h), (a + 3, -2.7, h + 6)], (0, 0.25, 0))
        if j % 3:
            view.box("lamp", (a + 2, -2.9, h - 7), (a + 4, -2.6, h - 4))
    view.beam("lamp", (11, -2.1, 59), (11, -2.8, 59), 8, sides=18)
    stairs = s.parts["steps"]
    for j in range(13):
        y, z = j * 99 / 13, (j + 1) * 110 / 13
        for sign in (-1, 1):
            u = sign * 26
            stairs.box("brass", (u - 1, y - 1.3, z - 3), (u + 1, y + 6, z + 0.87))
    for k in (0, 1, 2):
        x = 17 + k * 6
        s.parts["desk"].box(("velvet", "dark", "cloth")[k], (x, 1, 39), (x + 5, 11, 49 + k * 2))


def build():
    return hotel()
