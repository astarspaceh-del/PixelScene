"""Lighting in world space. No palette lookup, drawing, or style selection."""

import json
from hashlib import sha256
from pathlib import Path

import numpy as np

from .model import unit
from .project import bounds, raster, read, save, surface, views


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def sunlight(tri, world, normal, sun):
    # An orthographic depth map covers every caster, even outside the camera.
    axis = [1, 0, 0] if abs(sun[0]) < 0.95 else [0, 1, 0]
    right = unit(np.cross(axis, sun))
    matrix = np.stack([right * 2, np.cross(sun, right) * 2, sun])
    projected = tri @ matrix.T
    rect = bounds(projected)
    _, depth = raster(projected, np.arange(len(tri)), rect)
    x, y, z = ((world + normal * 0.46) @ matrix.T).T
    x, y = x - rect[0], y - rect[1]
    visibility = np.zeros(len(world))
    for dx, dy in ((-0.22, -0.22), (0.22, -0.22), (-0.22, 0.22), (0.22, 0.22)):
        i = np.clip(np.floor(x + dx).astype(int), 0, depth.shape[1] - 1)
        j = np.clip(np.floor(y + dy).astype(int), 0, depth.shape[0] - 1)
        visibility += (depth[j, i] <= z + 0.14) * 0.25
    return visibility


def unblocked(tri, source, points, radius):
    """Test finite light segments against triangular cones with apex at source."""
    v = tri - source
    near = np.maximum(v.min(1), -v.max(1))
    v = v[(np.maximum(near, 0) ** 2).sum(1) < radius**2]
    v = v[abs(np.linalg.det(v)) > 1e-7]
    rays = points - source
    clear = np.ones(len(rays), dtype=bool)
    # If ray = a*v0 + b*v1 + c*v2, intersection is at 1/(a+b+c).
    # A positive combination puts the intersection inside the triangle.
    for chunk in range(0, len(v), 128):
        idx = np.flatnonzero(clear)
        if not len(idx):
            break
        inv = np.linalg.inv(v[chunk : chunk + 128])
        for block in range(0, len(idx), 2048):
            k = idx[block : block + 2048]
            a, b, c = (rays[k] @ inv).transpose(2, 0, 1)
            hit = (a >= -1e-8) & (b >= -1e-8) & (c >= -1e-8) & (a + b + c > 1.00001)
            clear[k] = ~hit.any(0)
    return clear


def local_lights(tri, world, normal, lamps):
    energy = np.zeros(len(world))
    for pos, radius, power in lamps:
        delta = pos - world
        facing = np.sum(delta * normal, axis=1)
        dist = np.linalg.norm(delta, axis=1)
        ids = np.flatnonzero((dist < radius) & (facing > 0.1))
        if ids.size:
            clear = unblocked(tri, pos, world[ids] + normal[ids] * 0.08, radius)
            i = ids[clear]
            energy[i] += power * (1 - dist[i] / radius) ** 2 * facing[i] / dist[i]
    return energy


def contact(shape, pixels, world, normal, scale):
    """Approximate short-range ambient occlusion using visible neighbours."""
    xyz = np.zeros((*shape, 3))
    xyz[pixels] = world
    occupied = np.zeros(shape, bool)
    occupied[pixels] = True
    y, x = pixels
    occlusion = np.zeros(len(world))
    for radius in (1, 3, 7):
        step = max(1, round(radius * scale))
        for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            i = np.clip(x + dx * step, 0, shape[1] - 1)
            j = np.clip(y + dy * step, 0, shape[0] - 1)
            delta = xyz[j, i] - world
            d = np.linalg.norm(delta, axis=1)
            angle = np.sum(delta * normal, axis=1) / (d + 0.001)
            occlusion += occupied[j, i] * np.maximum(0, angle - 0.04) * np.maximum(0, 1 - d / 18)
    return 1 - np.clip(occlusion / 10, 0, 0.68)


def load_rig(meta, preset):
    rig = json.loads(Path(preset).read_text(encoding="utf-8-sig"))
    origins = {p["id"]: np.asarray(p["origin"]) for p in meta["parts"]}
    for key in ("sun", "ambient", "direct", "warm"):
        data = np.asarray(rig[key], dtype=float)
        if data.shape != (3,) or not np.isfinite(data).all() or (key != "sun" and (data < 0).any()):
            raise ValueError(f"Invalid light vector: {key}")
    unit(rig["sun"])
    for lamp in rig.get("lamps", []):
        if (
            np.shape(lamp["offset"]) != (3,)
            or not np.isfinite(lamp["offset"]).all()
            or not np.isfinite([lamp["power"], lamp["radius"]]).all()
            or lamp["power"] < 0
            or lamp["radius"] <= 0
        ):
            raise ValueError("Expected a finite xyz offset, positive radius and nonnegative power")
        if lamp["part"] not in origins and lamp["part"] not in meta["omitted"]:
            raise ValueError(f"Unknown lamp owner: {lamp['part']}")
    return rig, origins


def illuminate(geometry, preset, path, *, trace=None):
    """Trace visibility, AO and lamps with the selected backend, then share the light mix."""
    if Path(path).resolve() in (Path(geometry).resolve(), Path(preset).resolve()):
        raise ValueError("Choose a separate file for lighting")
    geo = read(geometry)
    meta = json.loads(str(geo["meta"]))
    rig, origins = load_rig(meta, preset)
    sun = unit(rig["sun"])
    out = {"geometry": digest(geometry), "rig": json.dumps(rig)}
    for prefix, index, rect in views(geo, meta):
        tri = geo["tri"] if index is None else geo["tri"][geo["owner"] == index]
        pixels, world, normal = surface(geo, meta["camera"], prefix, rect)
        shape = geo[prefix + "face"].shape
        lamps = [
            (origins[l["part"]] + l["offset"], l["radius"], l["power"])
            for l in rig.get("lamps", [])
            if l["part"] in origins and (index is None or prefix == l["part"] + "_")
        ]
        cosine = np.maximum(0, normal @ sun)
        if trace is None:
            visible = sunlight(tri, world, normal, sun)
            ao = contact(shape, pixels, world, normal, meta["camera"]["scale"])
            warm = local_lights(tri, world, normal, lamps)
        else:
            visible, ao, warm = trace(tri, world, normal, sun, lamps)
        ambient = ao[:, None] * rig["ambient"]
        direct = (visible * cosine)[:, None] * rig["direct"]
        energy = ambient + direct + warm[:, None] * rig["warm"]
        rgb = np.zeros((*shape, 3), dtype=np.float32)
        rgb[pixels] = energy
        out[prefix + "energy"] = rgb
        for key, value in (
            ("cosine", cosine),
            ("visibility", visible),
            ("ao", ao),
            ("local", warm),
        ):
            buffer = np.zeros(shape, dtype=np.float32)
            buffer[pixels] = value
            out[prefix + key] = buffer
    save(path, out)
