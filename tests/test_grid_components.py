"""Behavior tests for the shared grid and gallery, option and table recipes."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image, ImageDraw

from cardcut.components import GRID, badge, contrast
from cardcut.engine import ProjectError, inspect, text_tile
from cardcut.templates import expand


def claim(value):
    return dict(value=value,evidence="brief.txt:1")


def item(index, label):
    return {"image": f"{index}.png", "label": claim(label)}


def card(name, role="detail", **slots):
    return dict(template=name,role=role,reason="Use the template to show the specified details.",
                slots=dict(headline=claim("Выбор варианта"),**slots))


def project(cover, *details, market="ozon"):
    return dict(v=1,category="test",brief="brief.txt",market=market,slides=[cover,*details])


class GridTests(unittest.TestCase):
    def test_grid_edges_and_capsule_optical_center(self):
        row=GRID.row(3,.2,.07)
        self.assertAlmostEqual(GRID.span(0,12)[0],GRID.inset)
        self.assertAlmostEqual(GRID.span(0,12)[1],GRID.width)
        self.assertAlmostEqual(row[-1][0]+row[-1][2],1-GRID.inset)
        self.assertAlmostEqual(row[1][0]-sum((row[0][0],row[0][2])),GRID.gutter)
        for label in ("Ёж", "Светлый оттенок", "Тканевый\nфасад"):
            for canvas_width, canvas_height in ((1200,1600),(900,1200)):
                bg,t=badge(claim(label),row[0],"#66707F","#668080")
                self.assertEqual(bg["radius"],.5)
                self.assertGreaterEqual(contrast(t["color"],bg["fill"]),4.5)
                tile,_=text_tile(t,round(t["box"][2]*canvas_width),round(t["box"][3]*canvas_height),
                                 canvas_height,Path("."),"#000000")
                left,top,right,bottom=tile.getchannel("A").getbbox()
                self.assertLessEqual(abs(left+right-tile.width),1)
                self.assertLessEqual(abs(top+bottom-tile.height),1)

    def test_gallery_pairs_and_lineup_baseline(self):
        entries=[item(i,label) for i,label in enumerate(["Общий вид","Наконечник","Ластик"])]
        for name,slot in (("store_feature_gallery","items"),("store_lineup","options")):
            p=project(card("store_showcase","cover",product="0.png"),card(name,**{slot:entries}))
            layers=expand(p)["slides"][1]["layers"]
            pics=[l for l in layers if l["type"]=="image"]
            labels=[l for l in layers if l["type"]=="text" and l.get("valign")=="center"]
            for pic,label in zip(pics,labels):
                self.assertAlmostEqual(pic["box"][0]+pic["box"][2]/2,label["box"][0]+label["box"][2]/2)
                self.assertGreater(label["box"][1],pic["box"][1])
            if name=="store_lineup":
                self.assertEqual(len({p["box"][1]+p["box"][3] for p in pics}),1)
                self.assertTrue(all(p["anchor"]=="bottom" for p in pics))
            else:
                self.assertTrue(all(p["clip_radius"]>0 for p in pics))

    def test_text_only_policy_and_tables(self):
        clean=dict(role="cover",layers=[dict(type="image",src="0.png",fit="contain",box=[0,0,1,1])])
        table=card("store_compare",columns=[claim("A"),claim("B")],rows=[
            dict(label=claim("Материал"),values=[claim("Металл"),claim("Ткань")]),
            dict(label=claim("Отделка"),values=[claim("Глянец"),claim("Матовая")]),
        ])
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            Image.new("RGB",(200,200)).save(root/"0.png")
            p=expand(project(clean,table))
            self.assertTrue(p["slides"][1]["content_only"])
            inspect(p,root)
            with self.assertRaisesRegex(ProjectError,"plain-photo"):
                expand(project(clean,table,market="ozon-fresh"))
            with self.assertRaisesRegex(ProjectError,"for: detail"):
                expand(project(table|dict(role="cover")))
            table["slots"]["rows"][0]["values"].pop()
            with self.assertRaisesRegex(ProjectError,"cell count"):
                expand(project(clean,table))

    def test_render_new_recipes_through_cli_for_both_profiles(self):
        pair=[dict(label=claim(key),value=claim(value)) for key,value in [
            ("Корпус","Медный оттенок"),("Фасад","Тканевая панель")]]
        choices=[dict(title=row["label"],body=row["value"]) for row in pair]
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for i in range(2):
                im=Image.new("RGBA",(240,320))
                ImageDraw.Draw(im).ellipse((55+i*20,50,190,245),fill="#8e5344")
                im.save(root/f"{i}.png")
            for market,dimensions in (("ozon",(1200,1600)),("wildberries",(900,1200))):
                p=project(card("store_showcase","cover",product="0.png"),
                    card("store_lineup",options=[item(0,"Медь"),item(1,"Золото")]),
                    card("store_choice_stack",choices=choices),
                    card("store_copy",sections=choices),
                    card("store_table",rows=pair),
                    card("store_compare",columns=[claim("Один"),claim("Два")],
                         rows=[dict(label=row["label"],values=[row["value"]]*2) for row in pair]),
                    card("store_photo_table",scene="0.png",rows=pair),
                    card("store_icon_list",product="0.png",features=[dict(icon="wheel",label=claim("Диск")),dict(icon="box",label=claim("Корпус"))]),
                    market=market)
                p["export"]=dict(width=dimensions[0],height=dimensions[1])
                filename=root/"p.json"
                filename.write_text(json.dumps(p,ensure_ascii=False),encoding="utf-8")
                run=subprocess.run([sys.executable,"-m","cardcut","render",str(filename),
                                    "--out",str(root/market),"--preview"],capture_output=True,encoding="utf-8")
                self.assertEqual(run.returncode,0,run.stdout+run.stderr)
                out=json.loads(run.stdout)
                self.assertEqual(out["warnings"],[])
                self.assertEqual(len(out["files"]),8)
                self.assertEqual((out["files"][0]["width"],out["files"][0]["height"]),dimensions)
