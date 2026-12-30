"""Small synthetic scenes for cases not covered by the harbour illustration."""

import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from pixelscene import Scene
from pixelscene.layers import compose
from pixelscene.light import digest, illuminate, unblocked
from pixelscene.project import project, read
from pixelscene.render import STYLES, render


class Pipeline(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.geo = self.root / "geometry.npz"
        self.light = self.root / "lighting.npz"
        self.rig = self.root / "rig.json"
        self.out = self.root / "result"
        self.config = {
            "sun": [-1, -0.5, 1],
            "ambient": [0.4, 0.5, 0.6],
            "direct": [0.95, 0.8, 0.6],
            "warm": [1, 0.45, 0.15],
            "lamps": [],
        }
        self.scene = Scene((72, 56), base=52)
        self.scene.material("wall", "885544", "brick")
        self.scene.material("paint", "2277a9")

    def bake(self, omit=()):
        project(self.scene, self.geo, omit)
        self.rig.write_text(json.dumps(self.config), encoding="utf-8")
        illuminate(self.geo, self.rig, self.light)

    def test_interlocking_layers_and_cropped_anchor(self):
        a = self.scene.part("alpha", (12, 0, 0))
        b = self.scene.part("beta", (46, 0, 0))
        a.box("wall", (-21, 24, 0), (46, 30, 29))
        a.box("wall", (-8, 2, 0), (12, 6, 32))
        b.box("paint", (-42, 13, 0), (24, 19, 34))
        self.bake()
        m = render(self.geo, self.light, self.out)
        left, right = m["parts"]
        self.assertGreater(left["occluded_by"]["beta"], 0)
        self.assertGreater(right["occluded_by"]["alpha"], 0)
        self.assertGreater(left["offscreen_pixels"], 0)
        self.assertEqual(left["target"][0] - left["anchor"][0], -9)
        with Image.open(self.out / "frame.png") as expected:
            np.testing.assert_array_equal(compose(self.out), expected)
        self.assertEqual(np.array(compose(self.out))[0, 0, 3], 0)
        # Deliberately introduce a conflicting layer.
        with Image.open(self.out / right["layer"]) as duplicate:
            duplicate.save(self.out / left["layer"])
        with self.assertRaisesRegex(ValueError, "Overlapping"):
            compose(self.out)

    def test_coplanar_faces_and_fully_hidden_part(self):
        a = self.scene.part("a")
        a.box("wall", (-10, 0, 0), (20, 7, 15))
        d = self.scene.part("d", (4, 0, 0))
        d.box("paint", (0, 0, 0), (10, 7, 15))
        self.bake()
        m = render(self.geo, self.light, self.out)
        self.assertEqual(m["parts"][1]["occluded_by"], {})
        self.scene.part("cover").box("wall", (0, 0, 0), (22, 8, 20))
        self.bake()
        m = render(self.geo, self.light, self.root / "covered")
        self.assertEqual(m["parts"][1]["visible_pixels"], 0)
        self.assertGreater(m["parts"][1]["complete_pixels"], 0)

    def test_light_segments_stop_at_receiver(self):
        plane = np.array([[[-3.0, -3, 2], [3, -3, 2], [0, 3, 2]]])
        points = np.array([[0, 0, 1], [0, 0, 3], [8, 0, 4], [0, 0, 2]])
        lit = unblocked(plane, np.zeros(3), points, 10)
        np.testing.assert_array_equal(lit, [True, False, True, True])

    def test_removing_lamp_owner_and_mismatched_cache(self):
        self.scene.part("floor").box("wall", (0, 0, -3), (70, 70, 0))
        self.scene.part("stand", (20, 30, 0)).box("paint", (-3, -3, 0), (3, 3, 15))
        self.config["lamps"] = [{"part": "stand", "offset": [6, 0, 11], "radius": 36, "power": 3}]
        self.bake()
        self.assertGreater(read(self.light)["local"].max(), 0.1)
        project(self.scene, self.geo, ["stand"])
        with self.assertRaisesRegex(ValueError, "Geometry changed"):
            render(self.geo, self.light, self.out)
        illuminate(self.geo, self.rig, self.light)
        self.assertEqual(read(self.light)["local"].max(), 0)
        with self.assertRaisesRegex(ValueError, "Unknown parts"):
            project(self.scene, self.geo, ["typo"])

    def test_camera_and_style_independence(self):
        p = self.scene.part("orb", (36, 30, 14))
        p.oval("paint", (0, 0, 0), (15, 10, 14))
        self.bake()
        original = read(self.geo)
        pair = digest(self.geo), digest(self.light)
        frames = []
        for style in STYLES:
            render(self.geo, self.light, self.out, style)
            frames.append(np.array(compose(self.out)))
            self.assertEqual(pair, (digest(self.geo), digest(self.light)))
            np.testing.assert_array_equal(frames[0][..., 3], frames[-1][..., 3])
        self.assertEqual(len({frame.tobytes() for frame in frames}), len(STYLES))
        self.scene.camera["elevation"] = 20
        project(self.scene, self.geo)
        other = read(self.geo)
        np.testing.assert_array_equal(original["tri"], other["tri"])
        self.assertFalse(np.array_equal(original["face"], other["face"]))

    def test_recipe_rejects_invalid_inputs(self):
        with self.assertRaises(ValueError):
            self.scene.part("../outside")
        p = self.scene.part("cap")
        with self.assertRaises(ValueError):
            self.scene.part("cap")
        with self.assertRaises(ValueError):
            p.box("paint", (0, 0, 0), (0, 1, 1))
        p.box("paint", (0, 0, 0), (10, 5, 14))
        self.config["sun"] = [0, 0, 0]
        with self.assertRaises(ValueError):
            self.bake()


if __name__ == "__main__":
    unittest.main()
