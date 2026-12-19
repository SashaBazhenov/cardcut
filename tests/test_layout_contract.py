"""Regression cases for the typography gate, including the CLI exit and no output."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

from cardcut.components import badge
from cardcut.engine import ProjectError, inspect, layout_preflight, text_tile
from cardcut.templates import expand


def layer(value, b, **kw):
    return dict(type="text",value=value,evidence="brief.txt:1",box=b,**kw)


class LayoutContractTests(unittest.TestCase):
    def test_overlapping_layout_never_writes_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            Image.new("RGB",(120,160),"white").save(root/"sku.jpg")
            layers=[dict(type="image",src="sku.jpg",box=[0,0,1,1]),
                    layer("Товар",[.10,.22,.7,.1]),layer("Две строки",[.10,.225,.7,.1])]
            p=dict(v=1,market="ozon",category="audio",brief="brief.txt",
                   slides=[dict(role="cover",layers=layers)])
            file=root/"project.json"
            file.write_text(json.dumps(p,ensure_ascii=False),encoding="utf-8")
            for cmd in (("validate",str(file)),("render",str(file),"--out",str(root/"export"))):
                result=subprocess.run([sys.executable,"-m","cardcut",*cmd,"--strict-layout"],
                                      capture_output=True,encoding="utf-8")
                self.assertEqual(result.returncode,2,result.stdout+result.stderr)
                self.assertIn("Slide 1: text_overlap",json.loads(result.stdout)["error"])
                self.assertFalse((root/"export").exists())

    def test_label_alignment_padding_minimum_and_safe_area(self):
        root=Path(".")
        b=badge(dict(value="Тканевый фасад",evidence="brief.txt:1"),[.10,.30,.35,.07],
                "#EEEEEE","#151515")
        layout_preflight(dict(layers=b),1200,1600,root,.06)
        broken=copy.deepcopy(b)
        broken[1]["box"][1]+=.014
        with self.assertRaisesRegex(ProjectError,"text_off_center"):
            layout_preflight(dict(layers=broken),1200,1600,root,.06)
        first=layer("Text",[.08,.18,.7,.08])
        text_box,_=text_tile(first,840,128,1600,root,"#ffffff")
        l,t,r,h=text_box.getchannel("A").getbbox()
        second=layer("Text",[.08,.18+(h-t+3)/1600,.7,.08])
        cases=[
          ("text_outside_safe_area",[layer("A",[.01,.18,.7,.1])]),
          ("text_too_small",[layer("A",[.08,.18,.7,.1],size=.017)]),
          ("text_gap",[first,second]),
        ]
        for reason,layers in cases:
            with self.subTest(reason=reason),self.assertRaisesRegex(ProjectError,reason):
                layout_preflight(dict(layers=layers),1200,1600,root,.06)

    def test_store_plans_keep_gate_on_without_extra_cli_flag(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            Image.new("RGB",(120,160),"white").save(root/"sku.jpg")
            p=dict(v=1,market="ozon",category="audio",brief="brief.txt",
                   slides=[dict(role="cover",template="store_showcase",reason="Identify SKU",slots={
                      "product":"sku.jpg","headline":dict(value="Колонка",evidence="brief.txt:1"),
                   })])
            expanded=expand(p)
            inspect(expanded,root)
            duplicate=copy.deepcopy(expanded["slides"][0]["layers"][1])
            duplicate.pop("text_id",None)
            expanded["slides"][0]["layers"].append(duplicate)
            with self.assertRaisesRegex(ProjectError,"text_overlap"):
                inspect(expanded,root)
