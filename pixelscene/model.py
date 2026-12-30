"""Small scene vocabulary. Geometry is local to a movable part origin."""

import math
import re
from dataclasses import dataclass, field

import numpy as np


def unit(vector):
    v = np.asarray(vector, dtype=float)
    length = np.linalg.norm(v)
    if length < 1e-8 or not np.isfinite(length):
        raise ValueError("Expected a finite, nonzero vector")
    return v / length


@dataclass
class Part:
    name: str
    origin: tuple
    group: str
    triangles: list = field(default_factory=list)
    materials: list = field(default_factory=list)
    decals: list = field(default_factory=list)

    def decal(self, material, anchor, strokes):
        """Clip projected native-pixel strokes to this part and material."""
        if len(anchor) != 3 or not np.isfinite(anchor).all():
            raise ValueError("Expected a local xyz anchor")
        self.decals.append({"material": material, "anchor": list(anchor), "strokes": list(strokes)})

    def _cap(self, mat, points):
        for i in range(1, len(points) - 1):
            self.triangles.append([points[0], points[i], points[i + 1]])
            self.materials.append(mat)

    def _join(self, mat, a, b):
        for i in range(len(a)):
            self._cap(mat, [a[i - 1], a[i], b[i], b[i - 1]])

    def prism(self, mat, points, delta):
        """Extrude a convex, planar polygon with vertices in perimeter order."""
        a = np.array(points, dtype=float)
        if len(a) < 3 or a.shape != (len(a), 3):
            raise ValueError("A prism needs at least three xyz vertices")
        b = a + delta
        self._cap(mat, a)
        self._cap(mat, b)
        self._join(mat, a, b)

    def box(self, mat, low, high):
        x, y, z = low
        u, v, w = high
        if x >= u or y >= v or z >= w:
            raise ValueError(f"Invalid bounds on {self.name}: {low}, {high}")
        self.prism(mat, [(x, y, z), (u, y, z), (u, v, z), (x, v, z)], (0, 0, w - z))

    def beam(self, mat, start, end, radius, end_radius=None, sides=8):
        """Closed cylinder or tapered bar, with optional different tip radius."""
        a, b = np.asarray(start), np.asarray(end)
        axis = unit(b - a)
        ref = np.eye(3)[np.argmin(abs(axis))]
        u = unit(np.cross(axis, ref))
        v = np.cross(axis, u)
        top = radius if end_radius is None else end_radius
        if sides < 3 or min(radius, top) < 0 or max(radius, top) == 0:
            raise ValueError("Invalid beam")
        t = np.arange(sides)[:, None] * math.tau / sides
        ring = u * np.cos(t) + v * np.sin(t)
        a, b = a + radius * ring, b + top * ring
        self._cap(mat, a)
        self._cap(mat, b)
        self._join(mat, a, b)

    def oval(self, mat, center, radii, sides=8, rings=4):
        if sides < 3 or rings < 2 or min(radii) <= 0:
            raise ValueError("Invalid oval")
        a = np.arange(sides) * math.tau / sides
        t = np.linspace(-math.pi / 2, math.pi / 2, rings + 1)
        last = None
        for angle in t:
            r = math.cos(angle)
            points = np.stack(
                [np.cos(a) * r, np.sin(a) * r, np.full(sides, math.sin(angle))], axis=1
            )
            points = center + points * radii
            if last is not None:
                self._join(mat, last, points)
            last = points


class Scene:
    def __init__(self, size, base, elevation=35, scale=1, offset=0):
        if any(type(n) is not int or n <= 0 for n in size) or len(size) != 2:
            raise ValueError("Expected positive integer width and height")
        if not (0 < elevation < 90 and scale > 0):
            raise ValueError("Camera requires 0 < elevation < 90 and positive scale")
        self.camera = {
            "size": size,
            "base": base,
            "elevation": elevation,
            "scale": scale,
            "offset": offset,
        }
        self.parts = {}
        self.materials = {}

    def material(self, name, color, pattern="plain", emission=0, *, finish=None):
        rgb = list(bytes.fromhex(color.removeprefix("#")))
        if len(rgb) != 3 or not 0 <= emission <= 1:
            raise ValueError(f"Invalid material {name}")
        self.materials[name] = {"rgb": rgb, "pattern": pattern, "emission": emission}
        if finish is not None:
            if not isinstance(finish, str) or not finish:
                raise ValueError("Expected a nonempty finish name")
            self.materials[name]["finish"] = finish

    def part(self, name, origin=(0, 0, 0), group="scene"):
        if not re.fullmatch(r"[a-z][a-z0-9_-]*", name) or name in self.parts:
            raise ValueError(f"Expected a unique lowercase part id, got {name!r}")
        p = Part(name, tuple(origin), group)
        if len(p.origin) != 3 or not np.isfinite(p.origin).all():
            raise ValueError("Expected a finite xyz origin")
        self.parts[name] = p
        return p
