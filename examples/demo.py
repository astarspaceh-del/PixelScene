# 示例美术临摹自《人格解体》，仅供研究，禁止商用。脚本商用范围见仓库根目录 LICENSE.md。
"""One reproducible comparison using the same public stages as the CLI."""

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from pixelscene.compare import compare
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
    g = read(out / "geo.npz")
    day, dusk = read(out / "day.npz"), read(out / "dusk.npz")
    frame = png(out / "ink/frame.png")
    width, height = manifest["size"]
    check(frame.shape == (height, width, 4) and np.all(frame[..., 3] == 255), "Incomplete frame")
    check(
        str(day["geometry"]) == str(dusk["geometry"]) == digest(out / "geo.npz"), "Mixed geometry"
    )
    check(np.array_equal(day["ao"], dusk["ao"]), "Light preset changed contact geometry")
    removal, cart, released = compare(
        (out / "geo.npz", out / "day.npz", out / "ink"),
        (out / "clear.npz", out / "clear-day.npz", out / "clear"),
        receivers=("quay", "steps"),
    )
    # These expectations belong to the harbour, not to transparent scenes in general.
    direct = removal["direct"]
    revealed = removal["revealed"]
    check(
        removal["removed"] == ["cart"] and removal["transparent_pixels"] == 0,
        "Expected the quay and stairs under the cart",
    )
    check("steps" in revealed and "quay" in revealed, "Cart must overlap both surfaces")
    check(direct["increased_and_repainted"] > 0, "No measurable cast shadow change")
    for name in revealed:
        layer = png(out / "clear/layers" / (name + ".png"))
        check(count(cart & (layer[..., 3] > 0)) == revealed[name], "Missing layer")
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
        "shadow_repainted": direct["increased_and_repainted"],
        "removal": removal,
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


def cart_review(dest, day, clear, cart, released):
    """Keep the rendered result and the diagnostic overlay in separate files."""
    box = (104, 134, 246, 224)
    y, x = np.indices(cart.shape)
    hidden = np.array(day)
    # Show transparent holes on a checkerboard, distinct from cast shadows.
    checks = np.array([[147, 157, 170, 255], [206, 214, 221, 255]], dtype=np.uint8)
    hidden[cart] = checks[(x[cart] // 5 + y[cart] // 5) % 2]
    panels = [
        ("01    ORIGINAL", day),
        ("02    LAYER HIDDEN", Image.fromarray(hidden)),
        ("03    CART REMOVED", clear),
    ]
    crops = [
        (title, image.crop(box).resize((284, 180), Image.Resampling.NEAREST))
        for title, image in panels
    ]
    board(crops, 3, crops[0][1].size).save(dest / "remove.png")

    orange = (255, 180, 70)
    overlay = np.array(clear.convert("L").convert("RGB")) // 2
    overlay[released] = orange
    mask = Image.fromarray(overlay).crop(box).resize((426, 270), Image.Resampling.NEAREST)
    legend = Image.new("RGB", (mask.width, mask.height + 38), "#101822")
    legend.paste(mask, (0, 38))
    pen = ImageDraw.Draw(legend)
    pen.rectangle((12, 13, 23, 24), fill=orange)
    pen.text(
        (33, 9),
        f"More direct sunlight after removal   /   {count(released)} px",
        fill="#fff3de",
        font=ImageFont.load_default(size=15),
    )
    legend.save(dest / "light-gain.png")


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
    with Image.open(out / "clear/frame.png") as clear:
        cart_review(dest, day, clear, cart, released)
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
        current = render(geo, day, out / style, style)
        if style == "ink":
            manifest = current
        check(signature == digest(day), "Style modified lighting")
    render(geo, out / "dusk.npz", out / "dusk", "ink")
    project(scene, out / "clear.npz", omit=["cart"])
    illuminate(out / "clear.npz", ROOT / "day.json", out / "clear-day.npz")
    render(out / "clear.npz", out / "clear-day.npz", out / "clear", "ink")
    report, cart, released = prove(out, manifest)
    reviews(out, manifest, cart, released)
    print(json.dumps(report))
