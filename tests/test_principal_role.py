import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from cardcut.art import STYLES
from cardcut.direction import create_direction
from cardcut.engine import ProjectError
from cardcut.templates import expand


ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "design-system" / "apple-store-pack.json"


class PrincipalRoleTests(unittest.TestCase):
    def setUp(self):
        self.project = json.loads(EXAMPLE.read_text(encoding="utf-8"))

    def test_apple_preset_and_art_brief(self):
        self.assertEqual(STYLES["apple"]["paper"], "#F5F5F7")
        self.assertEqual(STYLES["apple"]["ink"], "#1D1D1F")
        brief = create_direction("ozon", "audio", "Forma")
        self.assertEqual(brief["role"]["id"], "principal-apple-v1")
        self.assertEqual(brief["role"]["default_style"], "apple")
        self.assertEqual(brief["shot_list"], ["Hero 3/4 View", "Material Macro", "Scale in Context", "Lineup Comparison"])
        self.assertIn("rim light", brief["image_tasks"][0]["prompt"])
        self.assertIn("120–160%", brief["image_tasks"][2]["prompt"])
        self.assertIn("contact shadow", brief["image_tasks"][3]["prompt"])

    def test_apple_plan_enforces_type_macro_and_grounding(self):
        expanded = expand(self.project)
        self.assertEqual(len(expanded["slides"]), 6)
        self.assertTrue(all(s["design_role"] == "principal-apple-v1" for s in expanded["slides"]))
        cover = expanded["slides"][0]
        product = next(layer for layer in cover["layers"] if layer["type"] == "image")
        self.assertEqual(product["shadow"], {"type": "contact", "opacity": .24})
        self.assertEqual(product["anchor"], "bottom")
        for slide in expanded["slides"]:
            for layer in slide["layers"]:
                if layer["type"] != "text":
                    continue
                if layer.get("layout_role") == "eyebrow":
                    self.assertTrue(.016 <= layer["size"] <= .018)
                    self.assertEqual(layer["tracking"], .08)
                elif layer.get("text_id") == "store-headline":
                    self.assertTrue(.042 <= layer["size"] <= .052)
                else:
                    self.assertTrue(.020 <= layer["size"] <= .024)
        table = expanded["slides"][4]
        divider = next(layer for layer in table["layers"] if layer["type"] == "rect" and layer["box"][3] == .0015)
        self.assertEqual(divider["fill"], "#D2D2D7")

    def test_apple_role_also_covers_base_templates(self):
        project = json.loads((ROOT / "examples" / "template-project.json").read_text(encoding="utf-8"))
        project["style"] = "apple"
        project["slides"][0]["slots"]["eyebrow"] = {"value": "ПИТЬЁ", "evidence": "brief.txt:3"}
        expanded = expand(project)
        self.assertTrue(all(slide["design_role"] == "principal-apple-v1" for slide in expanded["slides"]))
        cover = expanded["slides"][0]
        eyebrow = next(layer for layer in cover["layers"] if layer.get("layout_role") == "eyebrow")
        self.assertEqual(eyebrow["size"], .018)
        product = next(layer for layer in cover["layers"] if layer["type"] == "image")
        self.assertEqual(product["shadow"]["type"], "contact")
        for slide in expanded["slides"]:
            for layer in slide["layers"]:
                if layer["type"] == "text" and layer.get("layout_role") != "eyebrow":
                    self.assertLessEqual(layer["size"], .052)

    def test_apple_rejects_weak_eyebrow_and_wide_macro(self):
        broken = copy.deepcopy(self.project)
        broken["slides"][0]["slots"]["kicker"]["value"] = "Акустика"
        with self.assertRaisesRegex(ProjectError, "uppercase eyebrow"):
            expand(broken)
        broken = copy.deepcopy(self.project)
        broken["slides"][1]["slots"]["macro"]["crop"] = [0.01, 0.1, 0.94, 0.8]
        with self.assertRaisesRegex(ProjectError, "120–160%"):
            expand(broken)

    def test_apple_pack_passes_strict_render(self):
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(
                [sys.executable, "-m", "cardcut", "render", str(EXAMPLE), "--out", directory,
                 "--preview", "--strict-layout", "--strict-color"],
                cwd=ROOT, capture_output=True, encoding="utf-8")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(len(report["files"]), 6)
            self.assertEqual(report["warnings"], [])
            self.assertTrue((Path(directory) / "preview.jpg").is_file())


if __name__ == "__main__":
    unittest.main()
