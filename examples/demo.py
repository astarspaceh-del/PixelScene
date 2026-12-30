"""One reproducible comparison using the same public stages as the CLI."""

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from pixelscene.layers import compose
from pixelscene.light import digest, illuminate
from pixelscene.project import project, read
from pixelscene.render import STYLES, render

from .harbor import build

ROOT = Path(__file__).parent


def check(ok, message):
    if not ok:
        raise ValueError(message)


def png(path):
    with Image.open(path) as image:
        return np.array(image)


def count(mask):
    return int(np.count_nonzero(mask))


def delta(a, b):
    return count(np.any(a != b, axis=-1))


def prove(out, manifest):
    names = [p["id"] for p in manifest["parts"]]
    g, clean = read(out / "geo.npz"), read(out / "clear.npz")
    day, dusk = read(out / "day.npz"), read(out / "dusk.npz")
    clear = read(out / "clear-day.npz")
    frame = png(out / "ink/frame.png")
    width, height = manifest["size"]
    check(frame.shape == (height, width, 4) and np.all(frame[..., 3] == 255), "Incomplete frame")
    check(
        str(day["geometry"]) == str(dusk["geometry"]) == digest(out / "geo.npz"), "Mixed geometry"
    )
    check(np.array_equal(day["ao"], dusk["ao"]), "Light preset changed contact geometry")
    cart = png(out / "ink/layers/cart.png")[..., 3] > 0
    # The cart is last in this recipe, so all surviving triangle indices are stable.
    check(
        names[-1] == "cart" and np.array_equal(clean["tri"], g["tri"][: len(clean["tri"])]),
        "Non-cart geometry changed",
    )
    check(np.array_equal(clean["face"][~cart], g["face"][~cart]), "Unrelated surface changed")
    check(np.all(clean["face"][cart] >= 0), "Unfilled cart silhouette")
    revealed = {}
    for i, name in enumerate(names[:-1]):
        mask = (clean["owner"][clean["face"]] == i) & cart
        if mask.any():
            revealed[name] = count(mask)
            check(
                np.all(png(out / "clear/layers" / (name + ".png"))[..., 3][mask] == 255),
                "Missing layer",
            )
    # Equal face and hit depth exclude newly exposed pixels from the shadow test.
    same = (~cart) & (g["face"] == clean["face"]) & (g["depth"] == clean["depth"])
    sunlit = (day["cosine"] > 0.1) & (day["visibility"] < clear["visibility"])
    receiver = np.isin(g["owner"][g["face"]], [names.index("quay"), names.index("steps")])
    released = same & sunlit & receiver
    redrawn = np.any(frame != png(out / "clear/frame.png"), axis=2)
    check(released.any() and (redrawn & released).any(), "No measurable cast shadow change")
    check(sum(revealed.values()) == count(cart) > 0, "Cart coverage mismatch")
    check("steps" in revealed and "quay" in revealed, "Cart must overlap both surfaces")
    diffs = {style: delta(frame, png(out / style / "frame.png")) for style in STYLES[1:]}
    check(all(diffs.values()), "Indistinguishable styles")
    switched = delta(frame, png(out / "dusk/frame.png"))
    check(switched and np.any(day["visibility"] != dusk["visibility"]), "Light change failed")
    layer_diff = delta(np.asarray(compose(out / "ink")), frame)
    check(layer_diff == 0, "Round trip failed")
    lit_steps = (g["owner"][g["face"]] == names.index("steps")) & (day["local"] > 0.005)
    check(
        lit_steps.any() and (day["porch_local"] > 0.01).any(),
        "Local lamps failed to reach surfaces",
    )
    for p in manifest["parts"]:
        sprite = Image.open(out / "ink" / p["complete"])
        xy = tuple(a - b for a, b in zip(p["target"], p["anchor"]))
        canvas = Image.new("RGBA", (width, height))
        canvas.paste(sprite, xy)
        footprint = np.asarray(canvas)[..., 3] != 0
        visible = png(out / "ink" / p["layer"])[..., 3] != 0
        check(not (visible & ~footprint).any(), "Misregistered " + p["id"])
        check(
            count(footprint) == p["visible_pixels"] + sum(p["occluded_by"].values()),
            "Coverage mismatch for " + p["id"],
        )
        check(count(footprint) + p["offscreen_pixels"] == p["complete_pixels"], "Clipping mismatch")
    result = {
        "size": [width, height],
        "parts": len(names),
        "triangles": len(g["tri"]),
        "layer_difference": layer_diff,
        "cart_pixels": count(cart),
        "revealed": revealed,
        "shadow_released": count(released),
        "shadow_repainted": count(redrawn & released),
        "lit_steps": count(lit_steps),
        "style_difference": diffs,
        "dusk_difference": switched,
    }
    (out / "report.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result, cart, released


def board(cells, columns, size):
    """Lay out native-size images, using integer enlargement only where specified."""
    w, h = size
    m, band = 10, 26
    rows = (len(cells) + columns - 1) // columns
    pic = Image.new("RGB", (columns * (w + m) + m, rows * (h + band + m) + m), "#101822")
    pen = ImageDraw.Draw(pic)
    font = ImageFont.load_default(size=13)
    for i, (title, im) in enumerate(cells):
        x, y = m + (i % columns) * (w + m), m + (i // columns) * (h + band + m)
        pen.rectangle((x, y, x + w - 1, y + h + band - 1), fill="#202e3d")
        pen.text((x + 10, y + 5), title, font=font, fill="#f6dab1")
        im = im.convert("RGBA")
        pos = (x + (w - im.width) // 2, y + band + (h - im.height) // 2)
        pic.paste(im, pos, im)
    return pic


def reviews(out, manifest, cart, released):
    dest = out / "review"
    dest.mkdir(exist_ok=True)
    day = Image.open(out / "ink/frame.png").convert("RGBA")
    dusk = Image.open(out / "dusk/frame.png")
    board([("01    DAY   /   INK", day), ("02    DUSK   /   INK", dusk)], 2, day.size).save(
        dest / "pair.png"
    )
    board([(s.upper(), Image.open(out / s / "frame.png")) for s in STYLES], 3, day.size).save(
        dest / "styles.png"
    )
    day.resize((day.width * 2, day.height * 2), Image.Resampling.NEAREST).save(dest / "harbor.png")
    hidden = np.array(day)
    hidden[cart] = 0
    clear = Image.open(out / "clear/frame.png")
    overlay = np.array(clear.convert("L").convert("RGB")) // 2
    overlay[released] = (255, 180, 70)
    views = [
        ("01    ASSEMBLY", day),
        ("02    HIDE LAYER", Image.fromarray(hidden)),
        ("03    REPROJECT + RELIGHT", clear),
        ("04    SHADOW REMOVED", Image.fromarray(overlay)),
    ]
    crops = [
        (label, im.crop((84, 129, 268, 225)).resize((368, 192), Image.Resampling.NEAREST))
        for label, im in views
    ]
    board(crops, 2, (368, 192)).save(dest / "remove.png")
    rows = []
    for p in manifest["parts"]:
        if p["id"] not in {"office", "counter", "steps"}:
            continue
        full = Image.open(out / "ink" / p["complete"])
        layer = Image.open(out / "ink" / p["layer"])
        x, y = (a - b for a, b in zip(p["target"], p["anchor"]))
        visible = layer.crop((x, y, x + full.width, y + full.height))
        for label, im in (("COMPLETE", full), ("VISIBLE", visible)):
            rows.append((p["id"].upper() + "    /    " + label, im))
    board(rows, 2, (252, 152)).save(dest / "parts.png")


def run(out):
    out = Path(out)
    geo, day = out / "geo.npz", out / "day.npz"
    scene = build()
    project(scene, geo)
    before = digest(geo)
    illuminate(geo, ROOT / "day.json", day)
    illuminate(geo, ROOT / "dusk.json", out / "dusk.npz")
    check(before == digest(geo), "Lighting modified geometry")
    signature = digest(day)
    for style in STYLES:
        manifest = render(geo, day, out / style, style)
        check(signature == digest(day), "Style modified lighting")
    render(geo, out / "dusk.npz", out / "dusk", "ink")
    project(scene, out / "clear.npz", omit=["cart"])
    illuminate(out / "clear.npz", ROOT / "day.json", out / "clear-day.npz")
    render(out / "clear.npz", out / "clear-day.npz", out / "clear", "ink")
    report, cart, released = prove(out, manifest)
    reviews(out, manifest, cart, released)
    print(json.dumps(report))
