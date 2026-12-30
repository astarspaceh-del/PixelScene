"""Registered pixel marks in local coordinates, with two independent ownership masks."""

import numpy as np
from PIL import Image, ImageDraw

from ..project import camera_basis
from .glyphs import word


def apply(image, view, meta, rect):
    camera = meta["camera"]
    basis = camera_basis(camera)[:2]
    offset = np.array([camera["offset"] - rect[0], camera["base"] - rect[1]])
    mats = list(meta["materials"])
    h, w = view.valid.shape
    for i, part in enumerate(meta["parts"], 1):
        if not part.get("decals") or not np.any(view.parts == i):
            continue
        for decal in part["decals"]:
            mask = (view.parts == i) & (view.mat_ids == mats.index(decal["material"]) + 1)
            if not mask.any():
                continue
            anchor = np.add(part["origin"], decal["anchor"])
            x, y = np.rint(basis @ anchor + offset).astype(int)
            sheet = Image.new("RGBA", (w, h))
            draw = ImageDraw.Draw(sheet)
            for kind, coords, fill, *extra in decal["strokes"]:
                pts = [
                    (int(x) + round(a), int(y) + round(b))
                    for a, b in zip(coords[::2], coords[1::2])
                ]
                if kind == "word":
                    word(draw, *pts[0], extra[0], fill, shadow=extra[1] if len(extra) > 1 else None)
                elif kind == "dot":
                    draw.point(pts, fill)
                elif kind == "line":
                    draw.line(pts, fill, width=extra[0] if extra else 1)
                elif kind == "poly":
                    draw.polygon(pts, fill)
                elif kind == "rect":
                    draw.rectangle(pts, fill)
                elif kind == "oval":
                    draw.ellipse(pts, fill)
                else:
                    raise ValueError(f"Unknown decal stroke {kind}")
            rgba = np.asarray(sheet)
            mask &= rgba[..., 3] > 0
            blend = rgba[mask, 3:4].astype("f4") / 255
            image[mask] = np.rint(image[mask] * (1 - blend) + rgba[mask, :3] * blend)
            view.ink |= mask
            view.lit[mask] = image[mask]
