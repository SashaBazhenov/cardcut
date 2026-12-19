"""Behavior, failure cases and a real CLI render. Assets are synthetic fixtures."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image,ImageChops,ImageDraw
from cardcut.engine import ProjectError, scene
from cardcut.store_layouts import STORE, GAP, legible, luminance
from cardcut.templates import expand


def cue(value):
    return {"value":value,"evidence":"brief.txt:1"}


def slide(name, **slots):
    return {"role":"cover" if name=="store_showcase" else "detail","template":name,
            "reason":"Demonstrate one confirmed physical feature.",
            "slots":dict(headline=cue("Предмет крупным планом"),**slots)}


def project(slides):
    return {"v":1,"style":"studio","category":"audio","market":"ozon","brief":"brief.txt","slides":slides}


def entry(src,label):
    return {"image":src,"label":cue(label)}


class WatchRecipes(unittest.TestCase):
    def test_evidence_and_cover_gates(self):
        for name,cfg in STORE.items():
            if "cover" not in cfg["roles"]:
                s=slide(name); s["role"]="cover"
                with self.assertRaisesRegex(ProjectError,"for: detail"):
                    expand(project([s]))
        bad=[
            slide("store_showcase",product={"src":"a","crop":[0,0,.8,.8]}),
            slide("store_showcase",product="a",brand={"src":"x","evidence":"client","authorization":False}),
            slide("store_showcase",product="a",features=[cue("one")]),
            slide("store_showcase",product="a",features=[cue("one"),cue("one")]),
            slide("store_feature_gallery",items=[entry("a","one"),entry("a","two"),entry("z","three")]),
            slide("store_pairing",product="x",companion="y",note={"value":"Compatible","evidence":""}),
            slide("store_customization",product="a",options=[entry("a","one")]),
        ]
        for s in bad:
            with self.subTest(template=s["template"]),self.assertRaises(ProjectError): expand(project([s]))

    def test_preferred_contrast_and_measured_header(self):
        for bg in ("#FFFFFF","#000000","#777777","#A4DF88"):
            ratio=(max(luminance(bg),luminance(legible(bg,bg)))+.05)/(min(luminance(bg),luminance(legible(bg,bg)))+.05)
            self.assertGreaterEqual(ratio,4.5)
        self.assertEqual(legible("#222222","#FFFFFF"),"#222222")
        def stage(extra):
            s=slide("store_macro",macro="a",**extra)
            return next(x["box"][1] for x in expand(project([s]))["slides"][0]["layers"] if x["type"]=="image")
        self.assertGreater(stage({"kicker":cue("Форма"),"caption":cue("Медный корпус")}),stage({})+.055)

    def test_optical_trim_and_focal_crop(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            im=Image.new("RGBA",(160,160),(0,0,0,0)); d=ImageDraw.Draw(im)
            d.point((1,1),fill=(255,255,255,1)); d.rectangle((75,65,104,114),fill="#FF0000")
            d.rectangle((90,65,104,114),fill="#0000FF"); im.save(root/"sku.png")
            orig={"type":"image","src":"sku.png","trim":True,"box":[0,0,1,1],"fit":"contain"}
            def pixel_bounds(**changes):
                render,_=scene({"background":"#FFFFFF","layers":[orig|changes]},240,320,root)
                return ImageChops.invert(render.getchannel("G")).point(lambda x:255 if x>125 else 0).getbbox()
            old=pixel_bounds(); new=pixel_bounds(trim_alpha=16)
            self.assertGreater(new[2]-new[0],(old[2]-old[0])*2)
            self.assertGreater(new[3]-new[1],(old[3]-old[1])*2)
            r,_=scene({"background":"#FFFFFF","layers":[orig|dict(trim_alpha=16,crop_after_trim=True,crop=[.55,.15,.30,.64])]},240,320,root)
            self.assertEqual(r.getpixel((120,160)),(0,0,255))

    def test_every_new_recipe_through_cli(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); (root/"brief.txt").write_text("Synthetic SKU properties. Approved for this test.",encoding="utf-8")
            for i,col in enumerate(("#D34028","#416D51","#37669C","#514174")):
                im=Image.new("RGBA",(240,320),(0,0,0,0))
                ImageDraw.Draw(im).rounded_rectangle((50,30,195,300),18,fill=col)
                im.save(root/f"v{i}.png")
            imgs=[f"v{i}.png" for i in range(4)]
            items=[entry(src,label) for src,label in zip(imgs,("Корпус","Ткань","Диск","Крепление"))]
            slides=[
                slide("store_showcase",product=imgs[0],features=[cue("Медный корпус"),cue("Ручной диск")],
                      brand=dict(src=imgs[1],authorization=True,evidence="brief.txt:1")),
                slide("store_lifestyle",scene=imgs[1],product=imgs[0]),
                slide("store_hero_crop",product={"src":imgs[0],"focus":[.60,.25],"crop":[.05,.05,.90,.90]}),
                slide("store_feature_demo",demo=imgs[1]),
                slide("store_pairing",product=imgs[0],companion=imgs[1],note=cue("В комплекте нет подставки")),
                slide("store_feature_gallery",items=items[:3]),
                slide("store_customization",product=imgs[0],options=items),
                slide("store_illustrated",product=imgs[0],illustration=imgs[2])]
            for s in slides: s["slots"]["caption"]=cue("Цвет и рисунок")
            p=root/"p.json"; p.write_text(json.dumps(project(slides),ensure_ascii=False),encoding="utf-8")
            cmd=[sys.executable,"-m","cardcut","render",str(p),"--out",str(root/"out"),"--preview"]
            proc=subprocess.run(cmd,capture_output=True,encoding="utf-8",env=dict(os.environ,PYTHONIOENCODING="utf-8"))
            self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
            data=json.loads(proc.stdout)
            self.assertEqual(data["warnings"],[])
            self.assertEqual(len(data["files"]),8)
            self.assertTrue((root/"out"/"preview.jpg").is_file())
