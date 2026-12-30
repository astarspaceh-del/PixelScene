"""Frozen RGB(A), light maps, layers, anchors and removal counts on three recipes."""

import json
import subprocess
import sys
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image

from pixelscene.compare import compare

FROZEN = json.loads(Path(__file__).with_name("frozen.json").read_text(encoding="utf-8"))


def inputs(folder):
    return folder / "geo.npz", folder / "light.npz", folder


class Scenes(unittest.TestCase):
    def check_export(self, folder, reference, style):
        # Hash decoded samples, not compression settings or PNG metadata.
        images = sorted(folder.rglob("*.png"), key=lambda p: p.relative_to(folder).as_posix())
        self.assertEqual(len(images), reference["png_count"])
        digest = sha256()
        for path in images:
            with Image.open(path) as image:
                name = path.relative_to(folder).as_posix()
                digest.update(f"{name} {image.mode} {image.size}\n".encode())
                digest.update(image.tobytes())
        self.assertEqual(digest.hexdigest(), reference["pixels"], str(folder))
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        info = manifest.pop("render")
        legacy = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
        self.assertEqual(sha256(legacy).hexdigest(), reference["manifest"])
        self.assertEqual(info["style"], style)
        self.assertEqual(info["camera"]["size"], manifest["size"])
        for filename, key in (("geo.npz", "geometry_sha256"), ("light.npz", "lighting_sha256")):
            self.assertEqual(sha256((folder / filename).read_bytes()).hexdigest(), info[key])
        with Image.open(folder / "frame.png") as frame:
            self.assertEqual(sha256(frame.tobytes()).hexdigest(), info["rgba_sha256"])
        return info

    def run_pair(self, name, preset, part, style="ink"):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        result = subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "pixelscene",
                "compare",
                f"examples/{name}.py",
                f"examples/{preset}.json",
                "--omit",
                part,
                "-s",
                style,
                "-o",
                root,
            ],
            check=True,
            stdout=subprocess.PIPE,
        )
        report = json.loads((root / "report.json").read_text())
        self.assertEqual(json.loads(result.stdout), report)
        before, after = [
            self.check_export(root / v, FROZEN[name][v], style) for v in ("before", "after")
        ]
        rig = json.loads(Path(f"examples/{preset}.json").read_text(encoding="utf-8"))
        canonical = json.dumps(rig, sort_keys=True, separators=(",", ":")).encode()
        self.assertEqual(before["rig_sha256"], sha256(canonical).hexdigest())
        self.assertEqual(before["rig_sha256"], after["rig_sha256"])
        self.assertNotEqual(before["geometry_sha256"], after["geometry_sha256"])
        self.assertNotEqual(before["lighting_sha256"], after["lighting_sha256"])
        self.assertEqual(after["omitted"], [part])
        self.assertEqual(
            report["removed_pixels"], report["revealed_pixels"] + report["transparent_pixels"]
        )
        self.assertEqual(report["direct"]["cosine_gt"], 0.1)
        with Image.open(root / "changes.png") as image:
            counts = {color: n for n, color in image.getcolors()}
        for color, n in [
            ((68, 212, 196, 255), report["revealed_pixels"]),
            ((160, 132, 235, 255), report["transparent_pixels"]),
            ((255, 179, 64, 255), report["direct"]["increased"]),
        ]:
            self.assertEqual(counts.get(color, 0), n)
        return report, inputs(root / "before"), inputs(root / "after")

    def test_harbor(self):
        report, _, _ = self.run_pair("harbor", "day", "cart")
        self.assertEqual(report["common_pixels"], 89834)
        self.assertEqual(report["revealed"], {"quay": 1619, "steps": 707})
        self.assertEqual(report["direct"]["increased"], 647)

    def test_terrace_non_last(self):
        report, a, b = self.run_pair("terrace", "terrace", "lemon")
        self.assertEqual(report["revealed"], {"terrace": 558, "window": 875, "wall": 97})
        self.assertEqual(report["common_pixels"], 11662)
        self.assertEqual(report["common_by_part"]["daisies"], 750)
        self.assertEqual(report["direct"]["increased"], 1148)
        with np.load(a[0]) as old, np.load(b[0]) as new:
            # Show exactly what a raw global face comparison would miss.
            naive = (
                (old["face"] >= 0) & (old["face"] == new["face"]) & (old["depth"] == new["depth"])
            )
            self.assertEqual(naive.sum(), 10912)
            with Image.open(b[2] / "layers/daisies.png") as layer:
                np.testing.assert_array_equal(
                    (old["face"] >= 0) & ~naive & (old["depth"] == new["depth"]),
                    np.array(layer)[..., 3] > 0,
                )
        floor, _, _ = compare(a, b, receivers=["terrace"])
        self.assertEqual(floor["direct"]["receivers"], ["terrace"])
        self.assertEqual(floor["direct"]["increased"], 646)

    def test_mill_transparency_and_grazing_light(self):
        report, a, b = self.run_pair("mill", "mill", "sails", "light")
        self.assertEqual(report["common_pixels"], 43901)
        self.assertEqual(report["revealed_pixels"], 5762)
        self.assertEqual(report["transparent_pixels"], 7593)
        self.assertEqual(report["direct"]["increased"], 3415)
        all_sun, _, _ = compare(a, b, min_cosine=0)
        self.assertEqual(all_sun["direct"]["increased"], 3534)
        self.assertEqual(all_sun["direct"]["zero_to_one"], 3186)
