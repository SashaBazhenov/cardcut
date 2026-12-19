import json
import subprocess
import sys
import unittest
from pathlib import Path

from cardcut.design_review import inspect_design


ROOT = Path(__file__).resolve().parents[1]


class ReviewTests(unittest.TestCase):
    def test_reports_repeat_but_not_distinct_closeup(self):
        sources = [{"type":"image", "src":"sku.png"}, {"type":"image", "src":"sku.png", "crop":[0,.2,1,.5]}]
        lead = {"slots":{"headline":{"value":"Один вид"}}}
        copy = {"slots":{"headline":{"value":"Один  вид!"}}}
        differing = {"slots":{"headline":{"value":"Фактура"}}}
        p = {"slides":[lead,copy,differing]}
        s = {"role":"detail","template_id":"store_macro"}
        expanded = {"slides":[s|{"layers":[sources[j]]} for j in [0,0,1]]}
        review = inspect_design(p,expanded)
        self.assertEqual([(v["code"],v["slide"]) for v in review["findings"]],
                         [("adjacent_visual_repeat",2),("repeated_headline",2)])

    def test_cli_review_and_direction_respect_photo_only(self):
        result = subprocess.run([sys.executable,"-m","cardcut","review",str(ROOT/"examples/store/collection.json")],
                                capture_output=True,text=True,cwd=ROOT)
        report = json.loads(result.stdout)
        self.assertEqual(result.returncode,0,report)
        self.assertTrue(report["manual_review_required"])
        self.assertEqual(report["review_at_width_px"],240)
        result = subprocess.run([sys.executable,"-m","cardcut","art-brief","ozon-fresh","--category","food","--product","Example"],
                                capture_output=True,text=True,cwd=ROOT)
        report = json.loads(result.stdout)
        self.assertEqual(report["layouts"],["cover"])
        self.assertEqual(report["density"]["cover_facts"],0)
