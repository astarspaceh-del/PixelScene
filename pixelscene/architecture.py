"""Plan orthographic scenes in projected lengths, then convert to real 3D.
X is right, S is floor position down the screen, and H is projected height.
Geometry and light positions use the same projection. No camera-plane sprites.
"""

from math import cos, pi, radians, sin

import numpy as np


class Draft:
    """A local component. Coordinates passed to drawing methods are in the shared plan."""

    def __init__(self, scene, name, x, s, h=0, group="architecture"):
        self.anchor = (x, s, h)
        c = scene.camera
        angle = radians(c["elevation"])
        self.units = np.array([1, -1 / sin(angle), 1 / cos(angle)]) / c["scale"]
        origin = np.subtract(self.anchor, (c["offset"], c["base"], 0)) * self.units
        self.p = scene.part(name, tuple(float(q) for q in origin), group)

    def pos(self, x, s, h):
        return [float(v) for v in (np.subtract((x, s, h), self.anchor) * self.units)]

    def box(self, m, x, X, s, S, z, Z):
        self.p.box(m, self.pos(x, S, z), self.pos(X, s, Z))

    def platform(self, m, plan, z, Z):
        """Extrude a convex floor plan between two projected elevations."""
        self.p.prism(m, [self.pos(x, s, z) for x, s in plan], (0, 0, (Z - z) * self.units[2]))

    def panel(self, m, profile, s, S):
        self.p.prism(m, [self.pos(x, s, z) for x, z in profile], (0, (S - s) * self.units[1], 0))

    def rod(self, m, a, b, r, end=None, n=8):
        self.p.beam(
            m,
            self.pos(*a),
            self.pos(*b),
            r * self.units[0],
            None if end is None else end * self.units[0],
            n,
        )

    def bead(self, m, x, s, z, rx, rs, rz, n=8):
        self.p.oval(m, self.pos(x, s, z), np.array([rx, rs, rz]) * abs(self.units), n, 4)

    def mark(self, m, x, s, h, strokes):
        self.p.decal(m, self.pos(x, s, h), strokes)

    def scale_height(self, factor):
        """Scale about the part anchor, including the anchor of every painted accent."""
        if factor <= 0:
            raise ValueError("Height factor must be positive")
        self.p.triangles = [np.asarray(t) * [1, 1, factor] for t in self.p.triangles]
        for d in self.p.decals:
            d["anchor"][2] *= factor

    def arch(self, m, x, s, h, rx, rh, width, depth, count=28):
        def point(angle, w):
            return x + (rx + w) * cos(angle), h + (rh + w) * sin(angle)

        for j in range(count):
            a, b = pi * j / count, pi * (j + 1) / count
            self.panel(
                m, [point(a, 0), point(b, 0), point(b, width), point(a, width)], s, s + depth
            )


def turned_post(p, x, s, z, h, wood, brass):
    """Lathed baluster with a stepped plinth, waist, capital and polished cap."""
    sections = [
        (0, 3.6),
        (0.12, 3.6),
        (0.18, 2.4),
        (0.32, 2.85),
        (0.5, 1.65),
        (0.76, 1.56),
        (0.83, 2.8),
        (0.92, 2.7),
        (1, 3.5),
    ]
    for i, ((a, r), (b, t)) in enumerate(zip(sections[:-1], sections[1:])):
        p.rod(brass if i in (1, 6) else wood, (x, s, z + a * h), (x, s, z + b * h), r, t)
    p.bead(brass, x, s, z + h + 1, 3.4, 2.2, 2.6)


def balustrade(p, points, wood, metal, trim, height=23, stride=5):
    """Follow an open or curved landing with continuous rails and occasional finials."""
    for i, (x, s, z) in enumerate(points):
        if i % stride == 0 or i == len(points) - 1:
            turned_post(p, x, s, z, height + 1, wood, trim)
        else:
            p.rod(metal, (x, s, z), (x, s, z + height), 1.1, n=5)
            p.bead(trim, x, s, z + height * 0.5, 1.7, 1.1, 2.5, n=5)
        if not i:
            continue
        a, b, c = points[i - 1]
        for h, r, m in [(3, 1.58, wood), (height - 2, 2.25, wood), (height, 1.17, trim)]:
            p.rod(m, (a, b, c + h), (x, s, z + h), r)


def quarter_stair(
    p,
    corner_x,
    foot_s,
    radius,
    width,
    rise,
    steps,
    deck,
    wood,
    trim,
    metal,
    runner,
    compression=0.55,
):
    """Quarter turn from a forward-facing foot to a lateral upper landing.
    Return centreline samples as (x,s,h) for checking the landing connection.
    """
    if not (radius > width / 2 > 0 and rise > 0 and steps >= 3 and compression > 0):
        raise ValueError("Invalid turn dimensions")

    def point(i, r):
        a = i * pi / (steps * 2)
        return corner_x - r * cos(a), foot_s - r * compression * sin(a)

    def wedge(i, low, high):
        return [point(i, low), point(i, high), point(i + 1, high), point(i + 1, low)]

    w = width / 2
    for i in range(steps):
        z = (i + 1) * rise / steps
        p.platform(wood, wedge(i, radius - w, radius + w), max(0, z - rise / steps - 7), z)
        p.platform(deck, wedge(i, radius - w - 0.6, radius + w + 0.6), z - 2, z + 0.2)
        p.platform(
            runner,
            wedge(i, radius - w * 0.674, radius + w * 0.674),
            z - rise / steps + 0.1,
            z + 0.48,
        )
        for sign in (-1, 1):
            r = radius + w * 0.67 * sign
            p.platform(trim, wedge(i, r - 0.72, r + 0.72), z - rise / steps + 0.1, z + 0.7)
        p.rod(trim, (*point(i, radius - w), z), (*point(i, radius + w), z), 0.67, n=5)
    for r in (radius - w + 2, radius + w - 2):
        line = [(*point(i, r), rise * i / steps) for i in range(steps + 1)]
        balustrade(p, line, wood, metal, trim, 23, 6)
        for (x, s, h), (X, S, H) in zip(line[:-1], line[1:]):
            p.rod(wood, (x, s, h - 5), (X, S, H - 5), 5)
            p.rod(trim, (x, s, h - 7), (X, S, H - 7), 0.97)
    return [(*point(i, radius), rise * i / steps) for i in range(steps + 1)]
