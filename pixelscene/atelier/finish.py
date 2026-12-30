"""Portable surface rules for ordinary PixelScene geometry and its isolated views.

Pigments follow the part anchor. Cast shadows, fog and occlusion use room space.
"""

import json
import math

import numpy as np

from ..project import surface as positions
from . import edges, surface
from .filters import gaussian_filter
from .palette import role


class View:
    """Give both production routes the same surface, normal and ownership queries."""

    def __init__(self, geo, meta, light, prefix, rect):
        cam = meta["camera"]
        face = geo[prefix + "face"]
        pixels, world, n = positions(geo, cam, prefix, rect)
        self.valid = face >= 0
        self.n = np.zeros((*face.shape, 3), "f4")
        self.world = np.zeros_like(self.n)
        self.n[pixels] = n
        self.world[pixels] = world * cam["scale"]
        self.parts = np.where(self.valid, geo["owner"][face] + 1, 0)
        self.mat_ids = np.where(self.valid, geo["material"][face] + 1, 0)
        self.info = {"angle": cam["elevation"], "base": 0}
        angle = math.radians(cam["elevation"])
        origins = np.array([[0, 0, 0]] + [p["origin"] for p in meta["parts"]], "f4")
        local = self.world - origins[self.parts] * cam["scale"]
        # The surface functions use local projected axes. Preserve true world depth for outlines.
        self.u = local[..., 0]
        self.x = self.u
        self.s = -local[..., 1] * math.sin(angle)
        self.z = local[..., 2] * math.cos(angle)
        self.v = self.s - self.z
        self.crop = (0, 0, *face.shape[::-1])
        self.ids = self.mat_ids
        self.present = self.valid
        self.floor = self.n[..., 2] > 0.9
        self.tags = [part["id"] for part in meta["parts"]]
        self.sun = light[prefix + "cosine"]
        self.shadow = light[prefix + "visibility"]
        self.ao = light[prefix + "ao"]
        self.warm = light[prefix + "local"]
        self.light = light[prefix + "visibility"] * light[prefix + "cosine"]
        palette = meta["materials"]
        self.roles = [""] + [role(name, m) for name, m in palette.items()]
        self.rgb = np.array([[0, 0, 0]] + [m["rgb"] for m in palette.values()], "f4")[self.mat_ids]
        self.emission = np.array([0] + [m["emission"] for m in palette.values()], "f4")[
            self.mat_ids
        ]
        y, x = np.indices(face.shape, dtype="f4")
        self.col = x + rect[0]
        self.row = y + rect[1]

    def mask(self, *roles):
        return np.asarray([r in roles for r in self.roles])[self.mat_ids]


def colorants(v):
    a = surface.surface(v, v.rgb.copy())
    a = surface.pigments(v, a)
    up = v.n[..., 2] > 0.64
    x = np.where(abs(v.n[..., 0]) > 0.71, v.s, v.u)
    y = np.where(up, v.s, -v.z)
    grain = surface.field(x / 8, y / 3, 17)
    grain2 = surface.field(x / 3, y / 8, 85)
    fine = surface.hash2(x, y, 19)

    def add(mask, delta):
        a[mask] += delta[mask, None]

    add(v.mask("plaster", "paper"), np.floor(4 * grain) * 2 - 4 + np.where(fine > 0.953, 4, 0))
    wood = v.mask("plank", "timber", "darkwood", "board", "beam", "post", "cedar")
    knots = surface.field(x / 18, y / 1.74, 94)
    add(wood, np.where(knots > 0.74, 9, np.where(knots < 0.27, -8, 0)))
    # Cut stone joint with an upper lip and slight variation per slab.
    rock = v.mask("limestone", "marble")
    vein = surface.field((x - y * 1.64) / 5, y / 19, 83)
    add(
        rock, np.where(vein < 0.24, -11, np.where(vein < 0.31, -5, 0)) + np.floor(grain * 4) * 2 - 3
    )
    add(v.mask("terracotta"), np.where((v.z % 9) < 1, 11, 0) + np.floor(grain2 * 4) * 2 - 4)
    # Diagonal parquet within a quiet perimeter plank. The junction at
    # each corner is shared by adjoining cells and follows object coordinates.
    panel = v.mask("parquet_panel")
    if panel.any():
        u = x[panel] / 42
        w = y[panel] / 24
        seam = np.minimum.reduce([u % 1, 1 - u % 1, w % 1, 1 - w % 1])
        t = ((u + w) * 3) % 1
        q = ((u - w) * 3) % 1
        slat = np.where((t < 0.38) ^ (q < 0.38), 3.0, -4.0)
        slat += np.where(np.minimum(t, q) < 0.06, -6.0, 0.0)
        slat = np.where(seam < 0.092, -4.0, slat)
        slat += np.where(seam < 0.024, -13.0, 0.0) + np.where(
            (seam > 0.067) & (seam < 0.107), 8.0, 0.0
        )
        slat += np.floor((surface.hash2(u, w, 27) - 0.5) * 6) * 1.8
        a[panel] += slat[:, None] * [1.0, 0.82, 0.76]
    # Pile follows the stair and woven fabric. Keep quiet areas between creases.
    cloth = v.mask("upholstery", "leather", "velvet", "carpet")
    pile = surface.field(x / 2.7, y / 3.7, 138)
    add(
        cloth,
        np.select([pile > 0.75, pile < 0.22], [7, -9], default=0) + np.floor(fine * 3) * 2 - 2,
    )
    add(v.mask("velvet", "carpet"), np.where(up, 13, -6))
    jac = v.mask("damask")
    weave = abs((x + 4) % 12 - 6) * 0.11 + abs((y + 8) % 16 - 8) * 0.09
    add(jac, ((weave > 0.59) & (weave < 0.73)) * 11 + (weave < 0.17) * 13 - 6)
    add(v.mask("gilt", "brass", "enamel", "gold"), np.floor(5 * grain2) * 4 - 8)
    water = v.mask("water")
    if water.any():
        waves = surface.hash2((x + 17 * np.floor(y / 4)) / 16, (y + 2 * np.sin(x / 20)) / 4, 204)
        add(
            water,
            (waves - 0.5) * 39
            + 14 * np.sin(y / 43)
            + np.where((fine > 0.93) & (waves > 0.64), 36, 0),
        )
    return np.clip(a, 0, 255)


def finish(v, rig):
    rgb = colorants(v)
    n = v.n[..., 2]
    # Temper black crushed AO and keep the cold fill distinct from the warm local layer.
    sky = np.asarray(rig["ambient"], "f4")
    direct = np.asarray(rig["direct"], "f4")
    warm = np.asarray(rig["warm"], "f4")
    daylight = (
        sky * (1.19 + 0.15 * n[..., None]) + direct * np.rint(v.light[..., None] * 8) / 8 * 0.79
    )
    daylight *= 0.48 + 0.52 * v.ao[..., None]
    light = np.clip(v.warm, 0, 1.24)
    art = rgb * daylight
    art += light[..., None] * warm * (98 + rgb * 0.29)
    emit = v.emission[..., None]
    art = art * (1 - emit) + rgb * emit
    # Surface depth in the room is used for haze. Object extents must not change its strength.
    y = v.world[..., 1]
    atmosphere = rig.get("atmosphere", {})
    far = atmosphere.get("start", 140.0)
    span = atmosphere.get("span", 480.0)
    if span <= 0:
        raise ValueError("Atmosphere span must be positive")
    mist = np.clip((y - far) / span, 0, 0.89)
    rear = mist > 0.18
    edge_a = edges.outlines(v)
    edge_b, rim = edges.outline(v, rear)
    edge = np.maximum(edge_a * 0.93, edge_b * 0.76)
    leaf = v.mask("leaf", "needles", "twig", "snowleaf", "brush")
    edge[leaf] *= 0.58
    # The inward lip catches light at steps, metal poles and panel seams.
    highlight = rim * np.clip(0.27 + 0.52 * n + 0.29 * v.light, 0.05, 1)
    art += highlight[..., None] * [28, 24, 19]
    m = v.mask("gilt", "brass", "copper", "zinc", "iron", "verdigris", "enamel")
    sheen = np.clip(0.33 + 0.43 * n - 0.5 * v.n[..., 0] + 0.26 * v.light, 0, 1)
    art[m] += np.floor(sheen[m, None] * 4) * [7.0, 6.0, 4.0]
    lip = m & (rim > 0.5) & (v.ao > 0.67) & ~rear
    art[lip] += [27.0, 22.0, 13.0]
    edge[m] *= 0.8
    glass = v.mask("pane", "window", "bayglass", "linen", "entry", "mistpane", "cafe")
    surface.glaze(art, glass, v.col, v.row)
    edge[glass] *= 0.64
    edge = np.clip(edge * (1 - 0.81 * v.emission), 0, 0.91)
    v.albedo = rgb.clip(0, 255).astype("u1")
    v.edge = edge
    v.ink = v.mask("letter")
    v.lit = art.clip(0, 255).astype("u1")
    ink = np.array([16, 13, 24], "f4")
    art = art * (1.0 - edge[..., None]) + edge[..., None] * ink
    fog = np.asarray(atmosphere.get("color", [72, 94, 123]), "f4")
    art = art * (1.0 - mist[..., None]) + mist[..., None] * fog
    glow = (v.emission > 0.75) & v.valid
    if glow.any():
        spread = gaussian_filter(glow, 3) * 0.82 + gaussian_filter(glow, 8) * 0.69
        art += np.minimum(spread[..., None], 0.72) * warm * 91
    blue = v.mask("aqua", "window")
    if blue.any():
        art += gaussian_filter(blue, 5)[..., None] * [14.0, 43.0, 56.0]
    # Narrow bright shoulder. No whole-image blur, ordered dither or global sharpening.
    art = np.minimum(art, 207) + 47 * (1 - np.exp(-np.maximum(art - 207, 0) / 47))
    return np.uint8(np.rint(np.clip(art, 0, 255)))


def paint(geo, meta, light, prefix, rect, style="atelier"):
    v = View(geo, meta, light, prefix, rect)
    a = finish(v, json.loads(str(light["rig"])))
    if any(p.get("decals") for p in meta["parts"]):
        from .decals import apply

        apply(a, v, meta, rect)
    if style != "atelier":
        from . import cluster, ink
        from . import light as tones

        fn = {
            "atelier-ink": ink.apply,
            "atelier-cluster": cluster.apply,
            "atelier-light": tones.apply,
        }[style]
        v.crop = (
            -rect[0],
            -rect[1],
            meta["camera"]["size"][0] - rect[0],
            meta["camera"]["size"][1] - rect[1],
        )
        v.x = v.world[..., 0]
        v.s = (
            meta["camera"]["base"]
            - rect[1]
            - v.world[..., 1] * math.sin(math.radians(v.info["angle"]))
        )
        v.z = v.world[..., 2] * math.cos(math.radians(v.info["angle"]))
        v.ids = v.mat_ids + v.parts.astype("int64") * len(v.roles)
        a = fn(v, a)
    a[~v.valid] = 0
    return np.dstack((a, v.valid.astype("u1") * 255))
