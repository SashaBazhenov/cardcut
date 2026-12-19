"""Run the newly authored examples through the same strict CLI as production."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from cardcut.vector import export_svg


class EditorialResourceTests(unittest.TestCase):
    def test_store_cards_pass_full_layout_and_color_gates(self):
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as td:
            for stem in ("store_material_story","store_feature_notes"):
                result=subprocess.run([sys.executable,"-m","cardcut","render",
                                       str(root/"examples"/"design-system"/f"{stem}.json"),
                                       "--out",str(Path(td)/stem),"--only","2",
                                       "--strict-layout","--strict-color"],
                                      cwd=root,capture_output=True,encoding="utf-8")
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                self.assertEqual(json.loads(result.stdout)["files"][0]["template"],stem)

    def test_original_material_glyphs_export_to_svg(self):
        paths=[export_svg({"type":"icon","name":name}) for name in ("weave","shell","wheel")]
        self.assertEqual(len(set(paths)),3)
        self.assertTrue(all("<path" in glyph and 'stroke-linecap="round"' in glyph for glyph in paths))
