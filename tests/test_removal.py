"""Removal regressions using visible layers as an independent surface reference."""

import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from pixelscene import Scene
from pixelscene.compare import compare
from pixelscene.light import illuminate
from pixelscene.project import project
from pixelscene.render import render


def rgba(path):
    with Image.open(path) as im:
        return np.array(im)


class Removal(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.before = self.build("before", omit=())

    def build(self, name, omit=("post",), *, angle=35, sun_x=-1, width=66):
        scene = Scene((72, 52), base=48, elevation=angle)
        scene.material("stone", "b19174")
        scene.part("curb").box("stone", (2, 8, -2), (6, 50, 0))
        scene.part("post").box("stone", (26, 24, 0), (36, 31, 25))
        scene.part("deck").box("stone", (6, 8, -2), (width, 50, 0))
        out = self.root / name
        geo, light, preset = out / "geo.npz", out / "light.npz", out / "sun.json"
        project(scene, geo, omit)
        rig = {
            "sun": [sun_x, -0.4, 1],
            "ambient": [0.4, 0.5, 0.6],
            "direct": [0.9, 0.8, 0.6],
            "warm": [1, 0.5, 0.2],
        }
        preset.write_text(json.dumps(rig), encoding="utf-8")
        illuminate(geo, preset, light)
        render(geo, light, out)
        return geo, light, out

    def test_shadow_on_later_receiver(self):
        before, after = self.before, self.build("after")
        report, removed, brighter = compare(before, after)
        post = rgba(before[2] / "layers/post.png")[..., 3] > 0
        old = rgba(before[2] / "layers/deck.png")
        new = rgba(after[2] / "layers/deck.png")
        deck = (old[..., 3] > 0) & (new[..., 3] > 0)
        with np.load(before[0]) as a, np.load(after[0]) as b:
            self.assertTrue((a["face"][deck] != b["face"][deck]).all())
        with np.load(before[1]) as a, np.load(after[1]) as b:
            increased = deck & (a["cosine"] > 0.1) & (b["visibility"] > a["visibility"])
        self.assertTrue((increased & np.any(old != new, axis=2)).any())
        np.testing.assert_array_equal(brighter, increased)
        np.testing.assert_array_equal(removed, post)
        self.assertEqual(report["direct"]["increased"], increased.sum())
        self.assertEqual(report["common_by_part"]["deck"], deck.sum())
        self.assertGreater(report["revealed"]["deck"], 0)
        self.assertGreater(report["transparent_pixels"], 0)
        self.assertEqual(report["revealed"]["deck"] + report["transparent_pixels"], post.sum())

    def test_receiver_scope_and_threshold_only_filter_direct_light(self):
        after = self.build("after")
        full, _, _ = compare(self.before, after)
        for options in ({"receivers": ["curb"]}, {"min_cosine": 1}):
            with self.subTest(options=options):
                report, _, brighter = compare(self.before, after, **options)
                self.assertFalse(brighter.any())
                self.assertEqual(report["direct"]["increased"], 0)
                self.assertEqual(report["revealed"], full["revealed"])
                self.assertEqual(report["common_pixels"], full["common_pixels"])

    def test_changed_inputs_cannot_be_compared(self):
        for key, value in (("angle", 30), ("sun_x", 1), ("width", 64)):
            with self.subTest(changed=key):
                after = self.build(key, **{key: value})
                with self.assertRaises(ValueError):
                    compare(self.before, after)

    def test_swapped_lighting_and_edited_frame(self):
        geo, light, out = self.build("after")
        with self.assertRaises(ValueError):
            compare(self.before, (geo, self.before[1], out))
        frame = rgba(out / "frame.png")
        frame[30, 26, 0] ^= 1
        Image.fromarray(frame).save(out / "frame.png")
        with self.assertRaises(ValueError):
            compare(self.before, (geo, light, out))

    def test_multiple_removals_and_mixed_styles(self):
        after = self.build("only-deck", omit=("curb", "post"))
        report, _, _ = compare(self.before, after)
        self.assertEqual(report["removed"], ["curb", "post"])
        self.assertEqual(report["direct"]["receivers"], ["deck"])
        self.assertEqual(report["common_pixels"], report["common_by_part"]["deck"])
        with self.assertRaises(ValueError):
            compare(self.before, after, receivers=["post"])
        render(*after, style="cluster")
        with self.assertRaisesRegex(ValueError, "style"):
            compare(self.before, after)
