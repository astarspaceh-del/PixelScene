"""Hardware-independent module tests and optional real Blender subprocess tests."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from examples.lobby import hotel
from pixelscene import Scene, interior
from pixelscene.compare import compare
from pixelscene.layers import compose
from pixelscene.project import project, read


def cli(*args, ok=True):
    proc = subprocess.run(
        [sys.executable, "-B", "-m", "pixelscene", *args],
        stdout=subprocess.PIPE,
        check=False,
        stderr=subprocess.STDOUT,
    )
    msg = proc.stdout.decode("utf8", "replace")
    if (proc.returncode == 0) != ok:
        raise AssertionError(msg)
    return msg


def state(path):
    return json.loads((path / "review.json").read_text("utf8"))["stage"]


class Interior(unittest.TestCase):
    def test_all_parts(self):
        s = hotel()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "geometry.npz"
            project(s, path)
            geo = read(path)
            names = set(s.parts)
            self.assertTrue(
                {
                    "door0",
                    "moon",
                    "sofa",
                    "fire",
                    "steps",
                    "desk",
                    "fern",
                    "rail0",
                    "post0",
                    "pendant",
                    "upper",
                }
                <= names
            )
            for k in names:
                self.assertTrue(np.any(geo[k + "_face"] >= 0), k)
            self.assertEqual(geo["face"].shape, (320, 480))
        p = Scene((20, 20), 15).part("stairs")
        with self.assertRaises(ValueError):
            interior.stairs(p, steps=0)

    def test_missing_blender_no_silent_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            msg = cli(
                "blender",
                "examples/lobby.py",
                "examples/lobby.json",
                "--executable",
                str(Path(tmp) / "missing"),
                "-o",
                tmp,
                ok=False,
            )
            self.assertIn("Blender missing", msg)
            self.assertEqual(list(Path(tmp).iterdir()), [])


@unittest.skipUnless(shutil.which(os.getenv("PIXELSCENE_BLENDER", "blender")), "needs Blender")
class Studio(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.out = self.root / "first pass"
        self.options = ["--rays", "8", "--samples", "1"]

    def launch(self, folder, *args, recipe="examples/terrace.py"):
        cli("blender", recipe, "examples/terrace.json", *self.options, "-o", folder, *args)

    def test_stages_and_roundtrip(self):
        out = self.out
        self.launch(out)
        self.assertEqual(state(out), "space")
        self.assertFalse((out / "light.npz").exists())
        self.assertFalse((out / "frame.png").exists())
        cli("review", out, "--stage", "finish", "--note", "skip", ok=False)
        cli("review", out, "--stage", "space", "--note", "   ", ok=False)
        cli("review", out, "--stage", "space", "--note", "synthetic test")
        self.assertEqual(state(out), "light")
        self.assertTrue((out / "lighting.png").exists())
        self.assertFalse((out / "frame.png").exists())
        cli("review", out, "--stage", "light", "--note", "synthetic test")
        self.assertEqual(state(out), "finish")
        with Image.open(out / "frame.png") as frame:
            np.testing.assert_array_equal(np.asarray(frame), np.asarray(compose(out)))
            self.assertEqual(frame.size, (160, 104))
        for key in ("normal", "material", "owner", "depth", "gray", "five", "ao", "local"):
            with Image.open(out / "maps" / (key + ".png")) as layer:
                self.assertEqual(layer.size, (160, 104))
        cli("review", out, "--stage", "finish", "--note", "synthetic test")
        self.assertEqual(state(out), "reviewed")
        again = self.root / "again"
        self.launch(again, "--batch", recipe=out / "scene.blend")
        np.testing.assert_array_equal(np.asarray(compose(out)), np.asarray(compose(again)))
        reduced = self.root / "omit"
        self.launch(reduced, "--batch", "--omit", "lemon", recipe=out / "scene.blend")

        def snapshot(d):
            return d / "geometry.npz", d / "light.npz", d

        report, _, _ = compare(snapshot(out), snapshot(reduced))
        self.assertGreater(report["removed_pixels"], 0)
        self.assertGreater(report["direct"]["increased"], 0)
        self.assertFalse((reduced / "parts/lemon.png").exists())

    def test_reject_and_stale(self):
        self.launch(self.out)
        command = ["review", self.out, "--stage", "space", "--note", "synthetic rejection"]
        clay = self.out / "clay.png"
        raw = clay.read_bytes()
        clay.write_bytes(b"changed")
        self.assertIn("changed", cli(*command, ok=False))
        clay.write_bytes(raw)
        cli(*command, "--reject")
        self.assertEqual(state(self.out), "revision_required")
        cli(*command, ok=False)
        self.assertFalse((self.out / "frame.png").exists())

    def test_native_mesh(self):
        cli(
            "blender",
            "examples/lobby_cart.py",
            "examples/lobby.json",
            *self.options,
            "--clay-only",
            "-o",
            self.out,
        )
        geo = read(self.out / "geometry.npz")
        self.assertGreater((geo["trolley_face"] >= 0).sum(), 100)
        self.assertFalse((self.out / "light.npz").exists())
