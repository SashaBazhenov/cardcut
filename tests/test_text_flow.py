import json
import unittest
from pathlib import Path

from PIL import ImageChops
from cardcut.engine import ProjectError, scene, inspect
from cardcut.templates import expand

DEMO=Path(__file__).resolve().parents[1]/"examples"/"store"/"collection.json"

class FlowTests(unittest.TestCase):
    def test_gap_between_actual_glyphs(self):
        for value in ["TITLE", "TITLE\nSECOND LINE"]:
            picture,_=scene({"background":"#FFFFFF","layers":[
                dict(type="text",box=[.084,.11,.68,.25],value=value,size=.05,color="#FF0000",text_id="heading"),
                dict(type="text",box=[.084,.50,.67,.08],value="CAPTION",size=.03,color="#0000FF",
                    flow=dict(after="heading",gap=28/1600,limit=.45))
            ]},1200,1600,Path("."))
            r,g,b=picture.split()
            title=ImageChops.subtract(r,b).getbbox()
            caption=ImageChops.subtract(b,r).getbbox()
            self.assertIsNotNone(title)
            self.assertIsNotNone(caption)
            self.assertEqual(caption[1]-title[3],28)

    def test_all_store_flows(self):
        p=json.loads(DEMO.read_text(encoding="utf-8"))
        slides=expand(p)["slides"]
        for s in slides:
            ids=[x for x in s["layers"] if x.get("text_id")=="store-headline"]
            flows=[x for x in s["layers"] if "flow" in x]
            self.assertEqual(len(ids),1)
            self.assertEqual(len(flows),1)
            self.assertEqual(flows[0]["flow"]["after"],"store-headline")
            self.assertEqual(flows[0]["flow"]["gap"],28/1600)
        flows[0]["flow"]["after"]="unknown"
        p["slides"]=slides
        with self.assertRaisesRegex(ProjectError,"earlier"):
            inspect(p,DEMO.parent)
