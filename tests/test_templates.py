import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]/"examples"
SAMPLE=BASE/"template-project.json"

def cmd(*args):
    p=subprocess.run([sys.executable,"-m","cardcut",*map(str,args)],capture_output=True,text=True)
    return p.returncode,json.loads(p.stdout)

class TemplateTests(unittest.TestCase):
    def test_list_plan_and_render(self):
        code,data=cmd("templates")
        self.assertEqual(code,0)
        self.assertEqual(list(data)[:5],["cover","benefit","specs","scenario","kit"])
        code,project=cmd("plan",SAMPLE)
        self.assertEqual(code,0,project)
        self.assertTrue(all("layers" in s and "template" not in s for s in project["slides"]))
        with tempfile.TemporaryDirectory() as root:
            code,report=cmd("render",SAMPLE,"--out",root)
            self.assertEqual(code,0,report)
            self.assertEqual([f["template"] for f in report["files"]],list(data)[:5])
            self.assertEqual(report["warnings"],[])
            self.assertTrue(all(f["reason"] for f in report["files"]))
    def test_missing_slot_unknown_id_and_fresh(self):
        sample=json.loads(SAMPLE.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"p.json"
            def validate():
                p.write_text(json.dumps(sample),encoding="utf-8")
                return cmd("validate",p)
            slide=sample["slides"][0]
            slide["template"]="unknown"
            self.assertIn("known template",validate()[1]["error"])
            slide["template"]="cover"
            sample["market"]="ozon-fresh"
            self.assertIn("Ozon Fresh",validate()[1]["error"])
            slide["slots"]={}
            self.assertIn("required",validate()[1]["error"])
