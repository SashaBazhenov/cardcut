import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

from PIL import Image
from cardcut.vector import export_svg, render_vector

DEMO=Path(__file__).resolve().parents[1]/"examples"/"editorial"/"project.json"

def command(*args):
    p=subprocess.run([sys.executable,"-m","cardcut",*map(str,args)],capture_output=True,text=True)
    return p.returncode,json.loads(p.stdout)

class ArtTests(unittest.TestCase):
    def test_art_directed_series(self):
        with tempfile.TemporaryDirectory() as t:
            code,report=command("render",DEMO,"--out",t,"--preview")
            self.assertEqual(code,0,report)
            self.assertEqual(len(report["files"]),5)
            self.assertEqual(report["warnings"],[])
            with Image.open(Path(t)/"preview.jpg") as im:
                self.assertEqual(im.size,(1272,344))
            for item in report["files"]:
                self.assertEqual((item["width"],item["height"]),(1200,1600))
    def test_art_brief_and_svg(self):
        code,result=command("art-brief","ozon","--category","stationery","--product","Pencil")
        self.assertEqual(code,0,result)
        self.assertEqual([a["id"] for a in result["image_tasks"]],["plate","hero","detail","context"])
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"icon.svg"
            code,result=command("svg","--icon","eraser","--out",p)
            self.assertEqual(code,0,result)
            self.assertTrue(ElementTree.parse(p).getroot().tag.endswith("svg"))
    def test_shape_path_and_gradient(self):
        shape=dict(type="shape",shape="rect",fill="#C8EE9D",corners=[.23,0,.32,.1],stroke="#183329",stroke_width=.02)
        im=render_vector(shape,200,100,1200,Path("."))
        self.assertLess(im.getpixel((0,0))[3],255)
        self.assertEqual(im.getpixel((100,50))[3],255)
        for layer in (
            dict(type="path",commands=[["M",.15,.7],["C",.30,.2,.62,.2,.85,.7],["Z"]],fill="#658B68"),
            dict(type="gradient",gradient={"from":"#243931","to":"#DDECDA","direction":"diagonal"}),
        ):
            self.assertEqual(render_vector(layer,160,100,1200,Path(".")).size,(160,100))
            self.assertTrue(ElementTree.fromstring(export_svg(layer)).tag.endswith("svg"))
