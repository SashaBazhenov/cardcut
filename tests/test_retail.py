import copy
import json
import unittest
from pathlib import Path

from cardcut.engine import ProjectError
from cardcut.templates import expand

DEMO=Path(__file__).resolve().parents[1]/"examples"/"retail"/"project.json"

class RetailTests(unittest.TestCase):
    def test_three_benefits_render_layer_contract(self):
        p=json.loads(DEMO.read_text(encoding="utf-8"))
        layers=expand(p)["slides"][0]["layers"]
        self.assertEqual(sum(x["type"]=="icon" for x in layers),3)
        self.assertEqual(sum(x["type"]=="image" for x in layers),1)
        q=copy.deepcopy(p)
        q["slides"][0]["slots"]["benefits"].append(q["slides"][0]["slots"]["benefits"][0])
        with self.assertRaisesRegex(ProjectError,"two or three"):
            expand(q)
    def test_official_mark_requires_permission(self):
        p=json.loads(DEMO.read_text(encoding="utf-8"))
        mark=dict(kind="technology",src="assets/test.png",official_source="https://example.org/owner",
            product_evidence="SKU-specific proof, synthetic test only.",authorized=False)
        p["slides"][0]["slots"]["marks"]=[mark]
        with self.assertRaisesRegex(ProjectError,"confirmed permission"):
            expand(p)
        mark["authorized"]=True
        self.assertEqual(expand(p)["slides"][0]["layers"][-1]["asset_provenance"],mark)
    def test_no_retail_fresh(self):
        p=json.loads(DEMO.read_text(encoding="utf-8"))
        p["market"]="ozon-fresh"
        with self.assertRaisesRegex(ProjectError,"Ozon Fresh"):
            expand(p)
