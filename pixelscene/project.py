"""Pixel-centre triangle rasterizer shared by camera and shadow passes."""

import json
import math
from pathlib import Path

import numpy as np


def raster(tri, indices, rect):
    """Return foremost face index and depth. Larger z wins. Empty pixels use -1."""
    x0, y0, x1, y1 = rect
    shape = (y1 - y0, x1 - x0)
    depth = np.full(shape, -np.inf)
    face = np.full(shape, -1, dtype=np.int32)
    a, b, c = tri[indices].transpose(1, 0, 2)
    u, v = b - a, c - a
    det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    lo = np.maximum(np.floor(np.minimum(np.minimum(a, b), c)[:, :2]).astype(int), [x0, y0])
    hi = np.minimum(np.ceil(np.maximum(np.maximum(a, b), c)[:, :2]).astype(int), [x1, y1])
    w, h = (hi - lo).T
    valid = np.flatnonzero((w > 0) & (h > 0) & (abs(det) > 1e-9))
    # Expand only the triangles' bounding boxes. Batch to bound temporary arrays.
    ends = np.cumsum(w[valid] * h[valid])
    start = 0
    while start < len(valid):
        stop = np.searchsorted(ends, ends[start] + 260000, side="right")
        ids = valid[start:stop]
        start = stop
        counts = w[ids] * h[ids]
        i = np.repeat(ids, counts)
        k = np.arange(i.size) - np.repeat(np.cumsum(counts) - counts, counts)
        x = lo[i, 0] + k % w[i]
        y = lo[i, 1] + k // w[i]
        dx, dy = x + 0.5 - a[i, 0], y + 0.5 - a[i, 1]
        s = (dx * v[i, 1] - dy * v[i, 0]) / det[i]
        t = (dy * u[i, 0] - dx * u[i, 1]) / det[i]
        ok = (s >= -1e-8) & (t >= -1e-8) & (s + t <= 1.00000001)
        i, x, y = i[ok], x[ok] - x0, y[ok] - y0
        d = a[i, 2] + u[i, 2] * s[ok] + v[i, 2] * t[ok]
        # Coplanar triangles can differ in the last few floating-point bits.
        d = np.round(d, 8)
        closer = d > depth[y, x]
        face[y[closer], x[closer]] = -1
        np.maximum.at(depth, (y, x), d)
        take = d == depth[y, x]
        np.maximum.at(face, (y[take], x[take]), indices[i[take]])
    return face, depth


def bounds(points):
    xy = points[..., :2].reshape(-1, 2)
    return [*np.floor(xy.min(0)).astype(int).tolist(), *np.ceil(xy.max(0)).astype(int).tolist()]


def camera_basis(camera):
    a = math.radians(camera["elevation"])
    s, c = math.sin(a), math.cos(a)
    scale = camera["scale"]
    return np.array([[scale, 0, 0], [0, -s * scale, -c * scale], [0, -c, s]])


def project(scene, path, omit=()):
    missing = set(omit) - scene.parts.keys()
    if missing:
        raise ValueError(f"Unknown parts: {sorted(missing)}")
    cam = scene.camera
    basis = camera_basis(cam)
    offset = np.array([cam["offset"], cam["base"], 0])
    parts, triangles, owners, materials = [], [], [], []
    palette = {name: i for i, name in enumerate(scene.materials)}
    for name, p in scene.parts.items():
        if name in omit:
            continue
        if not p.triangles:
            raise ValueError(f"Empty part: {name}")
        triangles.extend(np.asarray(p.triangles) + p.origin)
        owners.extend([len(parts)] * len(p.triangles))
        materials.extend(palette[m] for m in p.materials)
        target = np.rint((basis @ p.origin + offset)[:2]).astype(int).tolist()
        parts.append({"id": name, "origin": p.origin, "group": p.group, "target": target})
        if p.decals:
            for decal in p.decals:
                if decal["material"] not in palette:
                    raise ValueError(f"Missing decal material on {name}")
            parts[-1]["decals"] = p.decals
    if not parts:
        raise ValueError("No parts left to project")
    tri = np.asarray(triangles)
    if not np.isfinite(tri).all():
        raise ValueError("Non-finite vertices")
    owner = np.asarray(owners, dtype=np.int32)
    normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    length = np.linalg.norm(normal, axis=1)
    valid = length > 1e-9
    tri, owner = tri[valid], owner[valid]
    materials = np.asarray(materials)[valid]
    normal = normal[valid] / length[valid, None]
    normal[normal @ basis[2] < 0] *= -1
    projected = tri @ basis.T + offset
    meta = {"camera": cam, "parts": parts, "omitted": list(omit), "materials": scene.materials}
    arrays = {"tri": tri, "owner": owner, "normal": normal, "material": materials}
    w, h = cam["size"]
    front = np.full((h, w), -1, dtype=np.int32)
    z = np.full((h, w), -np.inf)
    for i, part in enumerate(parts):
        ids = np.flatnonzero(owner == i)
        if not ids.size:
            raise ValueError(f"Part has no non-degenerate triangles: {part['id']}")
        rect = bounds(projected[ids])
        left, top, right, bottom = rect
        face, depth = raster(projected, ids, rect)
        if not np.any(face >= 0):
            raise ValueError(f"No pixel centres covered by {part['id']}")
        part["bounds"] = rect
        arrays[part["id"] + "_face"] = face
        arrays[part["id"] + "_depth"] = depth
        if right <= 0 or bottom <= 0 or left >= w or top >= h:
            continue
        dst = np.s_[max(0, top) : min(h, bottom), max(0, left) : min(w, right)]
        src = np.s_[max(0, -top) : min(h, bottom) - top, max(0, -left) : min(w, right) - left]
        closer = (depth[src] >= z[dst]) & (face[src] >= 0)
        front[dst][closer] = face[src][closer]
        z[dst][closer] = depth[src][closer]
    arrays.update(face=front, depth=z, meta=json.dumps(meta))
    save(path, arrays)


def save(path, arrays):
    path = Path(path)
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("wb") as f:
        np.savez_compressed(f, **arrays)


def read(path):
    with np.load(path, allow_pickle=False) as data:
        return dict(data)


def views(geo, meta):
    """Yield the assembly and each isolated part, including off-screen extents."""
    yield "", None, [0, 0, *meta["camera"]["size"]]
    for i, part in enumerate(meta["parts"]):
        yield part["id"] + "_", i, part["bounds"]


def surface(geo, cam, prefix, rect):
    face = geo[prefix + "face"]
    y, x = np.where(face >= 0)
    d = geo[prefix + "depth"][y, x]
    xyz = np.stack((x + rect[0] + 0.5 - cam["offset"], y + rect[1] + 0.5 - cam["base"], d), axis=1)
    world = xyz @ np.linalg.inv(camera_basis(cam)).T
    return (y, x), world, geo["normal"][face[y, x]]
