"""End-to-end regression using only the documented commands and original recipe."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image


def cli(*args):
    subprocess.run(
        [sys.executable, "-B", "-m", "pixelscene", *args], check=True, stdout=subprocess.PIPE
    )


def rgba(path):
    with Image.open(path) as img:
        return np.array(img)


class Demo(unittest.TestCase):
    def test_terrace_and_separate_light_preview(self):
        with tempfile.TemporaryDirectory() as tmp:
            before, after = (Path(tmp) / name for name in ("before", "after"))
            for folder, options in ((before, []), (after, ["--omit", "lemon"])):
                geo, light = folder / "geo.npz", folder / "light.npz"
                cli("project", "examples/terrace.py", *options, "-o", geo)
                cli(
                    "light", geo, "examples/terrace.json", "--maps", folder / "preview", "-o", light
                )
                preview = rgba(folder / "preview/local.png")
                self.assertFalse((folder / "frame.png").exists())
                cli("render", geo, light, "-o", folder)
                np.testing.assert_array_equal(preview, rgba(folder / "maps/local.png"))
                self.assertEqual(rgba(folder / "frame.png").shape, (104, 160, 4))
            mask = rgba(before / "layers/lemon.png")[..., 3] > 0
            self.assertTrue(np.all(rgba(after / "frame.png")[..., 3][mask] == 255))
            for sprite in (after / "parts").glob("*.png"):
                np.testing.assert_array_equal(rgba(before / "parts" / sprite.name), rgba(sprite))
            floor = (rgba(before / "layers/terrace.png")[..., 3] > 0) & (
                rgba(after / "layers/terrace.png")[..., 3] > 0
            )
            with np.load(before / "light.npz") as a, np.load(after / "light.npz") as b:
                self.assertTrue(np.any(floor & (a["local"] == 0) & (b["local"] > 0.001)))
                self.assertTrue(np.any(floor & (a["visibility"] == 0) & (b["visibility"] == 1)))

    def test_clean_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "new output"

            cli("demo", "-o", out)
            proof = json.loads((out / "report.json").read_text())
            self.assertEqual(proof["layer_difference"], 0)
            self.assertGreater(proof["shadow_repainted"], 0)
            self.assertEqual(proof["cart_pixels"], sum(proof["revealed"].values()))
            self.assertGreater(proof["lit_steps"], 0)
            cli("compose", out / "ink", "-o", out / "rebuilt.png")
            with Image.open(out / "rebuilt.png") as a, Image.open(out / "ink/frame.png") as b:
                np.testing.assert_array_equal(a, b)
            for name in ("pair", "styles", "parts", "remove", "light-gain"):
                with Image.open(out / "review" / (name + ".png")) as image:
                    image.verify()
            # The last panel is the unmarked render, not the diagnostic view.
            strip = rgba(out / "review/remove.png")
            self.assertEqual(strip.shape[:2], (226, 892))
            crop = np.s_[134:224, 104:246]
            for x, name in ((10, "ink"), (598, "clear")):
                image = rgba(out / name / "frame.png")[crop]
                self.assertTrue(np.all(image[..., 3] == 255))
                np.testing.assert_array_equal(
                    strip[36:216, x : x + 284], image[..., :3].repeat(2, 0).repeat(2, 1)
                )
            gain = rgba(out / "review/light-gain.png")[38:, :, :3]
            orange = np.all(gain == (255, 180, 70), axis=2)
            self.assertEqual(int(orange.sum()), 9 * proof["shadow_released"])
