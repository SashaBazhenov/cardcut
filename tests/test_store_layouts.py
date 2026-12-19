import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from cardcut.engine import ProjectError
from cardcut.templates import catalog, expand

PROJECT=Path(__file__).resolve().parents[1]/"examples"/"store"/"collection.json"

class StoreTests(unittest.TestCase):
    def test_all_five_layouts_render(self):
        with tempfile.TemporaryDirectory() as out:
            p=subprocess.run([sys.executable,"-m","cardcut","render",str(PROJECT),"--out",out,"--preview"],capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            r=json.loads(p.stdout)
            self.assertEqual([s["template"] for s in r["files"]],["store_showcase","store_tone","store_macro","store_split","store_pattern"])
            self.assertEqual(r["warnings"],[])
            self.assertTrue((Path(out)/"preview.jpg").is_file())
    def test_no_macro_cover_and_no_unverified_swatches(self):
        p=json.loads(PROJECT.read_text(encoding="utf-8"))
        p["slides"][2]["role"]="cover"
        with self.assertRaisesRegex(ProjectError,"for: detail"):
            expand(p)
        p["slides"][2]["role"]="detail"
        p["slides"][0]["slots"]["swatches"]=[{"hex":"#334455","evidence":" "},{"hex":"#444444","evidence":"Client"}]
        with self.assertRaisesRegex(ProjectError,"source"):
            expand(p)
    def test_discovery_and_fresh_gate(self):
        self.assertIn("store_pattern",catalog())
        p=json.loads(PROJECT.read_text(encoding="utf-8"))
        p["market"]="ozon-fresh"
        with self.assertRaisesRegex(ProjectError,"Ozon Fresh"):
            expand(p)
