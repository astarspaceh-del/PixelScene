"""Surface-space patterns and pixel finishes. Consumes a saved light solution."""

import json
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image

from .layers import export
from .light import digest
from .project import read, surface, views

STYLES = ("ink", "cluster", "light")
ALL_STYLES = (*STYLES, "studio", "atelier", "atelier-ink", "atelier-cluster", "atelier-light")


def noise(x, y):
    a = np.floor(x).astype(np.int64) * 92837111 + np.floor(y).astype(np.int64) * 689287499
    a = (a ^ (a >> 13)) * 1274126177
    return ((a ^ (a >> 16)) & 255) / 255.0


def pattern(name, xyz, normal):
    x, y, z = xyz.T
    horizontal = abs(normal[:, 2]) > 0.65
    u = np.where(abs(normal[:, 0]) > 0.75, y, x)
    v = np.where(horizontal, y, z)
    if name == "brick":
        height = np.where(horizontal, 13, 7)
        row = np.floor(v / height)
        t = u + 10 * (row % 2)
        tile = noise(t / 20, row)
        groove = (t % 20 < 0.94) | (v % height < 1.15)
        rim = (v % height < 2.4) & ~groove
        return 0.95 + (tile - 0.5) * 0.15 - groove * 0.18 + rim * 0.095 + 0.04 * noise(u / 3, v / 2)
    if name == "tile":
        v = np.where(abs(normal[:, 0]) > 0.4, -abs(x), y)
        u = np.where(abs(normal[:, 0]) > 0.4, y, x)
        row = np.floor(v / 8)
        dx = u + (row % 2) * 5
        tile = noise(dx / 10, row)
        lip = v % 8 + 0.06 * (dx % 10 - 5) ** 2
        return (
            0.98
            + (tile - 0.5) * 0.16
            - 0.19 * (dx % 10 < 1)
            - 0.26 * (lip < 2)
            + 0.18 * ((lip >= 2) & (lip < 3.2))
        )
    if name == "plaster":
        return 0.96 + 0.07 * noise(u / 5, v / 3) - 0.1 * (noise(u / 3, v) > 0.963)
    if name == "wood":
        return 1 + (noise(u / 8, v) - 0.5) * 0.15 - 0.1 * (v % 7 < 1)
    if name == "glass":
        return 0.85 + 0.24 * ((u - 0.72 * v) % 23 < 4) + 0.15 * (v % 13 < 5)
    if name == "water":
        wave = y + 2 * np.sin(x * 0.05)
        band = noise((x + 17 * np.floor(wave / 4)) / 16, wave / 4)
        glint = noise(x / 7, y / 2)
        return 0.86 + band * 0.21 + 0.5 * ((glint > 0.93) & (band > 0.65)) + 0.14 * np.sin(y / 43)
    if name != "plain":
        raise ValueError(f"Unknown material pattern: {name}")
    return 1.0


def linework(geo, prefix, scale):
    face = geo[prefix + "face"]
    depth = np.where(face >= 0, geo[prefix + "depth"], -1e9)
    normal = geo["normal"][face]
    edge = np.zeros(face.shape)
    for axis in (0, 1):
        for shift in (-1, 1):
            f = np.roll(face, shift, axis)
            d = np.roll(depth, shift, axis)
            border = [slice(None), slice(None)]
            border[axis] = 0 if shift == 1 else -1
            f[tuple(border)] = face[tuple(border)]
            d[tuple(border)] = depth[tuple(border)]
            jump = (depth - d) * scale
            crease = (normal * geo["normal"][f]).sum(2) < 0.65
            strength = np.where(jump > 3.1, 0.68, np.where(crease & (jump > 0), 0.36, 0))
            edge = np.maximum(edge, np.where(f < 0, 0.82, strength))
    return edge


def paint(geo, meta, lighting, style, prefix, rect):
    if style.startswith("atelier"):
        from .atelier.finish import paint as atelier_paint

        return atelier_paint(geo, meta, lighting, prefix, rect, style)
    pixels, world, n = surface(geo, meta["camera"], prefix, rect)
    face = geo[prefix + "face"]
    indices = face[pixels]
    materials = geo["material"][indices]
    origins = np.array([p["origin"] for p in meta["parts"]])
    local = world - origins[geo["owner"][indices]]
    albedo = np.empty_like(world)
    emission = np.zeros((len(world), 1))
    for i, m in enumerate(meta["materials"].values()):
        mask = materials == i
        if not mask.any():
            continue
        value = pattern(m["pattern"], local[mask], n[mask])
        albedo[mask] = np.asarray(value)[..., None] * m["rgb"]
        emission[mask] = m["emission"]
    energy = lighting[prefix + "energy"][pixels]
    edges = linework(geo, prefix, meta["camera"]["scale"])[pixels][:, None]
    if style == "cluster":
        value = energy.mean(1, keepdims=True)
        energy = np.round(value * 4) / 4 + (energy - value) * 0.75
        edges = np.where(edges > 0.6, 0.55, 0)
    elif style == "light":
        key = (lighting[prefix + "cosine"] * lighting[prefix + "visibility"])[pixels][:, None]
        energy = energy * [0.88, 0.97, 1.13] + key * [0.24, 0.06, -0.18]
        edges *= 0.52
    elif style == "studio":
        # Retain material colours in indirect light. Protect the few bright
        # highlights from clipping when an emitter meets direct sunlight.
        key = (lighting[prefix + "cosine"] * lighting[prefix + "visibility"])[pixels][:, None]
        ao = lighting[prefix + "ao"][pixels][:, None]
        energy = energy * [0.94, 0.98, 1.04] + key * [0.12, 0.045, -0.06]
        energy *= 0.72 + 0.28 * ao
        edges *= np.where(key > 0.45, 0.75, 1.02)
    elif style == "ink":
        edges = np.minimum(0.95, edges * 1.12)
    else:
        raise ValueError(f"Unknown style: {style}")
    color = albedo * (emission + (1 - emission) * energy)
    if style == "studio":
        excess = np.maximum(color - 205, 0)
        color = np.minimum(color, 205) + 50 * (1 - np.exp(-excess / 50))
    edge = edges * (1 - 0.5 * emission)
    color = color * (1 - edge) + edge * [28, 19, 39]
    if style == "cluster":
        color = np.rint(color / 32) * 32
    else:
        color = np.rint(color / 5) * 5
    rgba = np.zeros((*face.shape, 4), dtype=np.uint8)
    rgba[pixels] = np.column_stack([np.clip(color, 0, 255), np.full(len(world), 255)])
    return rgba


def provenance(meta, lighting, light_path, style, frame):
    """Record portable inputs, not machine-specific paths or timestamps."""
    rig = json.loads(str(lighting["rig"]))
    canonical = json.dumps(rig, sort_keys=True, separators=(",", ":")).encode()
    return {
        "style": style,
        "camera": meta["camera"],
        "omitted": meta["omitted"],
        "geometry_sha256": str(lighting["geometry"]),
        "lighting_sha256": digest(light_path),
        "rig_sha256": sha256(canonical).hexdigest(),
        "rgba_sha256": sha256(frame.tobytes()).hexdigest(),
    }


def render(geometry, light, out, style="ink"):
    lighting = read(light)
    if str(lighting["geometry"]) != digest(geometry):
        raise ValueError("Geometry changed. Recompute lighting before rendering.")
    geo = read(geometry)
    meta = json.loads(str(geo["meta"]))
    pieces = {}
    for prefix, i, rect in views(geo, meta):
        rgba = paint(geo, meta, lighting, style, prefix, rect)
        if i is None:
            frame = rgba
        else:
            pieces[meta["parts"][i]["id"]] = rgba
    info = provenance(meta, lighting, light, style, frame)
    manifest = export(out, geo, meta, frame, pieces, provenance=info)
    save_maps(lighting, Path(out) / "maps")
    return manifest


def save_maps(lighting, maps):
    """Export light channels for inspection without running a pixel style."""
    maps.mkdir(parents=True, exist_ok=True)
    for key in ("visibility", "cosine", "local", "ao", "energy"):
        pic = np.rint(np.clip(lighting[key], 0, 1) * 255).astype("uint8")
        Image.fromarray(pic).save(maps / (key + ".png"))
