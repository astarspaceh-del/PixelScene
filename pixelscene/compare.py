"""Measure removal of one or more parts without assuming global face numbers survive."""

import json
from pathlib import Path

import numpy as np
from PIL import Image

from .light import digest, illuminate
from .project import project, read
from .render import ALL_STYLES, provenance, render


class Snapshot:
    """A matched geometry file, light solution and rendered folder."""

    def __init__(self, geometry, lighting, folder):
        self.geo = read(geometry)
        self.light = read(lighting)
        self.meta = json.loads(str(self.geo["meta"]))
        self.names = [p["id"] for p in self.meta["parts"]]
        self.face = self.geo["face"]
        folder = Path(folder)
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        self.info = manifest.get("render", {})
        style = self.info.get("style")
        with Image.open(folder / "frame.png") as image:
            self.frame = np.array(image)
        if style not in ALL_STYLES:
            raise ValueError("Missing render metadata. Render both scenes again.")
        if (
            digest(geometry) != str(self.light["geometry"])
            or self.info != provenance(self.meta, self.light, lighting, style, self.frame)
            or self.frame.shape != (*self.face.shape, 4)
            or not np.array_equal(self.frame[..., 3] > 0, self.face >= 0)
        ):
            raise ValueError(f"Geometry, lighting or frame does not match its export: {folder}")


def face_map(a, b):
    """Map each retained triangle by part ID and within-part ordinal, never by offset."""
    for key in ("camera", "rig_sha256", "style"):
        if a.info[key] != b.info[key]:
            raise ValueError(f"Cannot compare different {key.split('_')[0]} settings")
    if not set(b.names) < set(a.names):
        raise ValueError("The second scene must remove parts without adding any")
    # Reserve the last slot for the transparent sentinel (-1).
    indices = np.full(len(b.geo["tri"]) + 1, -1, dtype=np.int64)
    for j, name in enumerate(b.names):
        i = a.names.index(name)
        old = np.flatnonzero(a.geo["owner"] == i)
        new = np.flatnonzero(b.geo["owner"] == j)
        if a.meta["parts"][i]["origin"] != b.meta["parts"][j]["origin"] or not np.array_equal(
            a.geo["tri"][old], b.geo["tri"][new]
        ):
            raise ValueError(f"Cannot match geometry or triangle order for {name}")
        if not np.array_equal(a.geo["material"][old], b.geo["material"][new]):
            raise ValueError(f"Material assignments changed for {name}")
        indices[new] = old
    if list(a.meta["materials"].items()) != list(b.meta["materials"].items()):
        raise ValueError("Material definitions or palette order changed")
    return indices


def count(mask):
    return int(np.count_nonzero(mask))


def receiver_scope(names, receivers, min_cosine):
    scope = set(receivers) or set(names)
    if not scope <= set(names):
        raise ValueError(f"Unknown or removed receivers: {sorted(scope - set(names))}")
    if not 0 <= min_cosine <= 1:
        raise ValueError("min_cosine must be in [0, 1]")
    return scope


def compare(before, after, *, min_cosine=0.1, receivers=()):
    """Return counts, removed footprint and brighter mask for two (geo, light, folder) triples."""
    a, b = Snapshot(*before), Snapshot(*after)
    mapped = face_map(a, b)[b.face]
    scope = receiver_scope(b.names, receivers, min_cosine)

    removed = [i for i, name in enumerate(a.names) if name not in b.names]
    footprint = (a.face >= 0) & np.isin(a.geo["owner"][a.face], removed)
    common = (a.face >= 0) & (a.face == mapped) & (a.geo["depth"] == b.geo["depth"])
    if not np.array_equal(common, (a.face >= 0) & ~footprint) or np.any(
        (a.face < 0) & (b.face >= 0)
    ):
        raise ValueError("Unexpected surface change outside the removed footprint")
    owner = np.where(b.face >= 0, b.geo["owner"][b.face], -1)
    revealed = {}
    shared = {}
    for j, name in enumerate(b.names):
        mask = owner == j
        shared[name] = count(common & mask)
        if n := count(footprint & mask):
            revealed[name] = n
    transparent = footprint & (b.face < 0)
    selected = [j for j, name in enumerate(b.names) if name in scope]
    eligible = common & np.isin(owner, selected) & (a.light["cosine"] > min_cosine)
    old, new = a.light["visibility"], b.light["visibility"]
    brighter = eligible & (old < new)
    changed = np.any(a.frame != b.frame, axis=2)
    report = {
        "removed": [a.names[i] for i in removed],
        "removed_pixels": count(footprint),
        "revealed": revealed,
        "revealed_pixels": sum(revealed.values()),
        "transparent_pixels": count(transparent),
        "common_pixels": count(common),
        "common_by_part": shared,
        "direct": {
            "receivers": [b.names[j] for j in selected],
            "cosine_gt": min_cosine,
            "eligible": count(eligible),
            "increased": count(brighter),
            "increased_and_repainted": count(brighter & changed),
            "zero_to_one": count(eligible & (old == 0) & (new == 1)),
        },
    }
    return report, footprint, brighter


def run(scene, preset, out, omit, style, *, receivers=(), min_cosine=0.1):
    """Project the same recipe twice. Save both runs, the counts and a three-colour key."""
    out = Path(out)
    if not omit or not set(omit) < set(scene.parts):
        raise ValueError("Omit known parts and leave at least one part in the scene")
    receiver_scope(set(scene.parts) - set(omit), receivers, min_cosine)
    # Reusing a folder for a different edit would leave stale sprites beside the new layers.
    for name, ids in (("before", set(scene.parts)), ("after", set(scene.parts) - set(omit))):
        path = out / name / "manifest.json"
        if path.exists() and set(json.loads(path.read_text(encoding="utf-8"))["order"]) != ids:
            raise ValueError("This output contains different parts. Choose a new -o folder.")
    runs = []
    for name, skip in (("before", ()), ("after", omit)):
        folder = out / name
        geo, light = folder / "geo.npz", folder / "light.npz"
        project(scene, geo, omit=skip)
        illuminate(geo, preset, light)
        render(geo, light, folder, style)
        runs.append((geo, light, folder))
    report, removed, brighter = compare(*runs, receivers=receivers, min_cosine=min_cosine)
    with Image.open(out / "after/frame.png") as image:
        alpha = np.array(image.getchannel("A"))
    mask = np.zeros((*alpha.shape, 4), dtype=np.uint8)
    mask[removed & (alpha > 0)] = (68, 212, 196, 255)
    mask[removed & (alpha == 0)] = (160, 132, 235, 255)
    mask[brighter] = (255, 179, 64, 255)
    Image.fromarray(mask).save(out / "changes.png")
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report
