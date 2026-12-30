"""Host-side Blender job. Pillow stays in the host interpreter."""

import json
import os
import shutil
import subprocess
import time
from pathlib import Path

import numpy as np
from PIL import Image

from .project import read
from .render import render


def diagnostics(out):
    g = read(out / "geometry.npz")
    face = g["face"]
    m = face >= 0
    depth = g["depth"][m]
    if not depth.size:
        raise ValueError("Nothing visible in the camera")
    normal = np.zeros((*face.shape, 3), dtype=np.uint8)
    normal[m] = np.rint((g["normal"][face[m]] + 1) * 127.5)
    folder = out / "maps"
    folder.mkdir(exist_ok=True)
    Image.fromarray(normal).save(folder / "normal.png")
    z = np.zeros(face.shape, dtype=np.uint8)
    z[m] = 1 + np.rint(254 * (depth - depth.min()) / max(1e-9, np.ptp(depth)))
    Image.fromarray(z).save(folder / "depth.png")
    for name in ("owner", "material"):
        ids = np.zeros(face.shape, dtype=np.int32)
        ids[m] = g[name][face[m]] + 1
        if ids.max() > 65535:
            raise ValueError("16-bit ID map capacity exceeded")
        Image.fromarray(ids.astype("uint16")).save(folder / (name + ".png"))


def executable(requested):
    exe = requested or os.environ.get("PIXELSCENE_BLENDER") or "blender"
    blender = shutil.which(exe)
    if not blender:
        raise ValueError("Blender missing. Set PIXELSCENE_BLENDER or pass --executable.")
    return blender


def run(args):
    blender = executable(args.executable)
    review = not (args.clay_only or args.batch)
    if min(args.samples, args.threads) < 1 or args.rays < 4:
        raise ValueError("Expected positive samples and threads, and at least 4 rays")
    out = args.out.resolve()
    if out.exists() and any(out.iterdir()):
        raise ValueError("Choose an empty output directory to protect earlier versions")
    recipe = args.recipe.resolve(strict=True)
    preset = args.preset.resolve(strict=True)
    out.mkdir(parents=True, exist_ok=True)
    cmd = [
        blender,
        "-b",
        "--factory-startup",
        "--disable-autoexec",
        "-t",
        str(args.threads),
        "--python-exit-code",
        "1",
        "-P",
        str(Path(__file__).with_name("_studio.py").resolve()),
        "--",
        str(recipe),
        str(preset),
        str(out),
        str(args.samples),
        str(args.rays),
        str(int(not args.batch)),
        args.transport,
        *args.omit,
    ]
    start = time.perf_counter()
    launch(cmd, out)
    info = json.loads((out / "studio.json").read_text("utf8"))
    diagnostics(out)
    info["mode"] = "review" if review else "clay" if args.clay_only else "unreviewed_batch"
    if review:
        from .review import begin

        begin(out, args.style, args.threads)
    elif not args.clay_only:
        finish(out, info, args.style)
    info["total_seconds"] = round(time.perf_counter() - start, 3)
    (out / "studio.json").write_text(json.dumps(info, indent=2) + "\n", "utf8")


def launch(cmd, out, filename="blender.log"):
    log = out / filename
    with log.open("wb") as stream:
        env = dict(os.environ, BLENDER_USER_EXTENSIONS=str(out / ".extensions"))
        result = subprocess.run(cmd, check=False, stdout=stream, stderr=subprocess.STDOUT, env=env)
    if result.returncode:
        raise ValueError(
            f"Blender failed. See {log}\n{log.read_text('utf8', errors='replace')[-1400:]}"
        )


def finish(out, info, style):
    manifest = render(out / "geometry.npz", out / "light.npz", out, style)
    info["render"] = manifest["render"]
    with Image.open(out / "frame.png") as img:
        w, h = img.size
        a, b = min(w, 64), min(h, 48)
        x, y = (w - a) // 2, (h - b) // 2
        img.crop((x, y, x + a, y + b)).resize((10 * a, 10 * b), Image.Resampling.NEAREST).save(
            out / "detail10.png"
        )
        gray = img.convert("L")
        gray.save(out / "maps/gray.png")
        gray.point(lambda v: round(v / 63.75) * 63.75).save(out / "maps/five.png")
