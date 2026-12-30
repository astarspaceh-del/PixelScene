"""Export isolated sprites and disjoint, scene-lit visible layers."""

import json
from pathlib import Path

import numpy as np
from PIL import Image


def compose(out):
    """Reassemble the visible layers recorded in a saved manifest."""
    out = Path(out)
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    w, h = manifest["size"]
    frame = np.zeros((h, w, 4), dtype=np.uint8)
    for part in manifest["parts"]:
        with Image.open(out / part["layer"]) as image:
            if image.size != (w, h) or image.mode != "RGBA":
                raise ValueError(f"Expected a canvas-sized RGBA layer: {part['layer']}")
            layer = np.asarray(image)
        mask = layer[..., 3] != 0
        if np.any(mask & (frame[..., 3] != 0)):
            raise ValueError(f"Overlapping visible layers at {part['id']}")
        frame[mask] = layer[mask]
    return Image.fromarray(frame)


def export(out, geo, meta, rgba, isolated, *, provenance):
    """Keep depth-tested ownership and account for every isolated sprite pixel."""
    out = Path(out)
    for folder in ("layers", "parts"):
        (out / folder).mkdir(parents=True, exist_ok=True)
    w, h = meta["camera"]["size"]
    order = [p["id"] for p in meta["parts"]]  # Only resolves equal depths.
    manifest = {"size": [w, h], "render": provenance, "order": order, "parts": []}
    face = geo["face"]
    owner = np.where(face >= 0, geo["owner"][face], -1)
    if not np.array_equal(rgba[..., 3] != 0, owner >= 0):
        raise ValueError("Frame coverage differs from projected geometry")
    Image.fromarray(rgba).save(out / "frame.png")

    for i, part in enumerate(meta["parts"]):
        name = part["id"]
        layer, complete = f"layers/{name}.png", f"parts/{name}.png"
        mask = owner == i
        visible = np.zeros_like(rgba)
        visible[mask] = rgba[mask]
        Image.fromarray(visible).save(out / layer)

        sprite = Image.fromarray(isolated[name])
        alpha = isolated[name][..., 3] != 0
        if not np.array_equal(alpha, geo[name + "_face"] >= 0):
            raise ValueError(f"Sprite coverage differs from projected geometry: {name}")
        crop = sprite.getchannel("A").getbbox()
        sprite.crop(crop).save(out / complete)
        left, top = part["bounds"][:2]
        tx, ty = part["target"]
        anchor = [tx - left - crop[0], ty - top - crop[1]]

        y, x = np.where(alpha)
        x, y = x + left, y + top
        inside = (x >= 0) & (x < w) & (y >= 0) & (y < h)
        winners = owner[y[inside], x[inside]]
        counts = np.bincount(winners, minlength=len(order))
        if counts[i] != mask.sum():
            raise ValueError(f"Isolated and visible footprints disagree: {name}")
        blocked = {order[j]: int(n) for j, n in enumerate(counts) if n and j != i}
        manifest["parts"].append(
            {
                "id": name,
                "group": part["group"],
                "origin": part["origin"],
                "target": [tx, ty],
                "anchor": anchor,
                "layer": layer,
                "complete": complete,
                "visible_pixels": int(counts[i]),
                "complete_pixels": int(x.size),
                "offscreen_pixels": int(x.size - winners.size),
                "occluded_by": blocked,
            }
        )

    (out / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with Image.open(out / "frame.png") as saved:
        if not np.array_equal(compose(out), saved):
            raise ValueError("Visible layers failed to reproduce frame.png")
    return manifest
