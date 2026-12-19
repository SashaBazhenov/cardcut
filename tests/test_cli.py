import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

EXAMPLE=Path(__file__).resolve().parents[1]/"examples"/"project.json"

def cmd(*args):
    p=subprocess.run([sys.executable,"-m","cardcut",*map(str,args)],capture_output=True,text=True)
    return p.returncode,json.loads(p.stdout)

class CardcutTest(unittest.TestCase):
    def test_intake(self):
        code,data=cmd("intake")
        self.assertEqual(code,0)
        self.assertFalse(data["ready"])
        self.assertEqual(len(data["questions"]),3)
        _,data=cmd("intake","--market","ozon","--category","home","--brief","x","--asset","y")
        self.assertTrue(data["ready"])

    def test_render_and_reproducibility(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            for out in ("a","b"):
                code,data=cmd("render",EXAMPLE,"--out",root/out)
                self.assertEqual(code,0,data)
                self.assertEqual(len(data["files"]),3)
                self.assertEqual(data["warnings"],[])
                self.assertTrue(data["manual_review_required"])
                self.assertTrue((root/out/"report.json").is_file())
            a=root/"a"/"01_cover.jpg"
            self.assertEqual(a.read_bytes(),(root/"b"/a.name).read_bytes())
            with Image.open(a) as im:
                self.assertEqual(im.size,(1200,1600))
                self.assertEqual(im.format,"JPEG")
            self.assertEqual(cmd("render",EXAMPLE,"--out",root/"a")[0],2)
            code,data=cmd("render",EXAMPLE,"--out",root/"one","--only",2)
            self.assertEqual(code,0)
            self.assertEqual([x["file"] for x in data["files"]],["02_detail.jpg"])

    def test_cutout_flat_and_mask(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            im=Image.new("RGB",(60,60),"white")
            ImageDraw.Draw(im).rectangle((18,18,41,41),fill="black")
            ImageDraw.Draw(im).point((30,30),fill="white")
            im.save(p/"in.png")
            code,data=cmd("cutout",p/"in.png",p/"out.png")
            self.assertEqual(code,0,data)
            with Image.open(p/"out.png") as result:
                self.assertEqual(result.getpixel((0,0))[3],0)
                self.assertEqual(result.getpixel((30,30))[3],255)
            mask=Image.new("L",(60,60),0)
            mask.putpixel((25,25),255)
            mask.save(p/"mask.png")
            code,data=cmd("cutout",p/"in.png",p/"matte.png","--method","mask","--mask",p/"mask.png")
            self.assertEqual(code,0,data)
            with Image.open(p/"matte.png") as result:
                self.assertEqual(result.getchannel("A").getbbox(),(25,25,26,26))

    def test_fresh_and_rejections(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            Image.new("RGB",(200,200),"white").save(p/"photo.jpg")
            project=dict(v=1,market="ozon-fresh",category="food",brief="test brief",slides=[
                dict(role="cover",layers=[dict(type="image",src="photo.jpg",box=[0,0,1,1])])])
            def save():
                (p/"project.json").write_text(json.dumps(project),encoding="utf-8")
                return p/"project.json"
            code,data=cmd("render",save(),"--out",p/"out")
            self.assertEqual(code,0,data)
            self.assertEqual(data["files"][0]["height"],1200)
            text=dict(type="text",value="750 ₽",evidence="brief",box=[.1,.2,.5,.1])
            project["slides"][0]["layers"].append(text)
            self.assertEqual(cmd("validate",save())[0],2)
            project["market"]="wildberries"
            code,data=cmd("validate",save())
            self.assertIn("promotions",data["error"])
            text["value"]="750 ml"
            self.assertEqual(cmd("validate",save())[0],0)
            project["slides"][0]["layers"][0]["src"]="../photo.jpg"
            self.assertEqual(cmd("validate",save())[0],2)
