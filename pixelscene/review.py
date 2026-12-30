"""Staged visual review. A note records judgement, never end-user approval."""

import json
import time
from pathlib import Path

import numpy as np
from PIL import Image

from .blender import executable, finish, launch
from .light import digest
from .project import read
from .render import save_maps

CHECKS = {
    "space": ("clay.png", "geometry.npz", "scene.blend", "rig.json"),
    "light": ("lighting.png", "light.npz", "maps/local.png", "maps/ao.png"),
    "finish": ("frame.png", "maps/gray.png", "detail10.png", "manifest.json"),
}


def write(path, data):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", "utf8")
    temp.replace(path)


def checkpoint(out, state, stage):
    state["stage"] = stage
    if stage in CHECKS:
        state["files"].update({name: digest(out / name) for name in CHECKS[stage]})
        if stage == "finish":
            for folder in ("layers", "parts"):
                for path in (out / folder).glob("*.png"):
                    state["files"][path.relative_to(out).as_posix()] = digest(path)
        print("Review", stage, ":", CHECKS[stage][0])
    else:
        print(stage)
    write(out / "review.json", state)


def begin(out, style, threads):
    info = json.loads((out / "studio.json").read_text("utf8"))
    write(out / "rig.json", info["rig"])
    state = {"style": style, "threads": threads, "rays": info["rays"], "files": {}, "history": []}
    state["transport"] = info["transport"]
    checkpoint(out, state, "space")


def preview(out):
    light = read(out / "light.npz")
    geo = read(out / "geometry.npz")
    save_maps(light, out / "maps")
    occupied = geo["face"] >= 0
    rgb = np.clip(light["energy"] * 165, 0, 255).astype("uint8")
    Image.fromarray(np.dstack((rgb, occupied.astype("uint8") * 255))).save(out / "lighting.png")


def advance(args):
    out = args.out.resolve()
    state = json.loads((out / "review.json").read_text("utf8"))
    info = json.loads((out / "studio.json").read_text("utf8"))
    if state["stage"] != args.stage:
        raise ValueError("Current review stage: " + state["stage"])
    if not args.note.strip():
        raise ValueError("Describe a concrete observation from the native image")
    if info["rays"] != state["rays"]:
        raise ValueError("Ray count changed. Start a new version.")
    if info.get("transport", "studio") != state.get("transport", "studio"):
        raise ValueError("Light transport changed. Start a new version.")
    for name, expected in state["files"].items():
        if digest(out / name) != expected:
            raise ValueError(f"{name} changed. Start a new version.")
    state["history"].append(
        {"stage": args.stage, "note": args.note.strip(), "rejected": args.reject}
    )
    if args.reject:
        checkpoint(out, state, "revision_required")
        return
    start = time.perf_counter()
    if args.stage == "space":
        cmd = [
            executable(args.executable),
            "-b",
            "--factory-startup",
            "--disable-autoexec",
            "-t",
            str(int(state["threads"])),
            "--python-exit-code",
            "1",
            "-P",
            str(Path(__file__).with_name("_studio.py").resolve()),
            "--",
            "--lighting",
            str(out),
        ]
        launch(cmd, out, "lighting.log")
        preview(out)
        info["light_s"] = time.perf_counter() - start
        stage = "light"
    elif args.stage == "light":
        finish(out, info, state["style"])
        info["paint_s"] = time.perf_counter() - start
        stage = "finish"
    else:
        checkpoint(out, state, "reviewed")
        return
    info["total_seconds"] += time.perf_counter() - start
    write(out / "studio.json", info)
    checkpoint(out, state, stage)
