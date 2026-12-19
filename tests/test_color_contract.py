"""Tests for the UI palette and the card renderer's separate sRGB/color contract."""
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image, ImageCms
from cardcut.components import contrast
from cardcut.engine import ProjectError, image_at, save_bytes, srgb_profile
from cardcut.templates import expand


class ColorContractTests(unittest.TestCase):
    def test_semantic_tokens_in_all_four_modes(self):
        palettes=json.loads((Path(__file__).resolve().parents[1]/"design"/"ui-colors.json").read_text(encoding="utf-8"))
        self.assertEqual(set(palettes),{"light","dark","lightIncreased","darkIncreased"})
        for mode,p in palettes.items():
            with self.subTest(mode=mode):
                for surface in ("canvas","surface","raised"):
                    for role in ("text","secondary","link"):
                        self.assertGreaterEqual(contrast(p[role],p[surface]),7 if mode.endswith("Increased") else 4.5)
                    for role in ("action","focus","controlBorder"):
                        self.assertGreaterEqual(contrast(p[role],p[surface]),4.5 if mode.endswith("Increased") else 3)
                for fg,bg in (("ready","readySurface"),("blocked","blockedSurface"),("pending","pendingSurface"),
                              ("onSelected","selected"),("onAction","action")):
                    self.assertGreaterEqual(contrast(p[fg],p[bg]),7 if mode.endswith("Increased") else 4.5)
                self.assertEqual(len({p[k] for k in ("ready","pending","blocked")}),3)

    def test_export_embeds_srgb_and_input_preserves_alpha(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            for fmt in ("jpeg","png","webp"):
                data=save_bytes(Image.new("RGB",(90,90),"#707055"),fmt,94,500000,80)
                with Image.open(io.BytesIO(data)) as im:
                    self.assertIn("sRGB",ImageCms.getProfileDescription(
                        ImageCms.getOpenProfile(io.BytesIO(im.info["icc_profile"]))))
            source=Image.new("RGBA",(20,20),(50,80,70,120))
            source.save(root/"tagged.png",icc_profile=srgb_profile().tobytes())
            self.assertEqual(image_at(root/"tagged.png").getpixel((2,2)),(50,80,70,120))
            Image.new("CMYK",(30,30)).save(root/"no_profile.jpg")
            with self.assertRaisesRegex(ProjectError,"Missing ICC profile"):
                image_at(root/"no_profile.jpg")

    def test_text_contrast_rejected_on_real_photo_backdrop(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            # A white band under the text; the rest of the asset stays dark.
            from PIL import ImageDraw
            pic=Image.new("RGB",(90,120),"#181818")
            ImageDraw.Draw(pic).rectangle((0,20,89,48),fill="white")
            pic.save(root/"scene.png")
            layers=[dict(type="image",src="scene.png",box=[0,0,1,1],fit="cover"),
                    dict(type="text",value="TITLE",color="#FFFFFF",evidence="brief.txt:1",
                         box=[.1,.21,.8,.1])]
            settings=dict(v=1,market="ozon",category="audio",brief="brief.txt",
                          slides=[dict(role="cover",layers=layers)])
            project=root/"p.json"
            args=[sys.executable,"-m","cardcut","render",str(project),"--out",str(root/"out"),"--strict-color"]
            def run():
                project.write_text(json.dumps(settings),encoding="utf-8")
                return subprocess.run(args,capture_output=True,encoding="utf-8")
            bad=run()
            self.assertEqual(bad.returncode,2,bad.stdout+bad.stderr)
            self.assertIn("text_contrast",bad.stdout)
            self.assertFalse((root/"out").exists())
            layers.insert(1,dict(type="rect",fill="#000000",opacity=.8,box=[0,.17,1,.2]))
            good=run()
            self.assertEqual(good.returncode,0,good.stdout+good.stderr)

    def test_store_swatches_require_distinct_labels(self):
        draft=dict(v=1,market="ozon",category="audio",brief="brief.txt",slides=[
            dict(role="cover",template="store_showcase",reason="Identify SKU",slots={
                "product":"sku.png","headline":dict(value="Колонка",evidence="brief.txt:1"),
                "swatches":[{"hex":"#222222","evidence":"brief.txt:2"},
                            {"hex":"#EEEEEE","evidence":"brief.txt:3"}]
            })])
        with self.assertRaisesRegex(ProjectError,"swatch with a name"):
            expand(draft)
        opts=draft["slides"][0]["slots"]["swatches"]
        opts[0]["label"]="Графит"
        opts[1]["label"]="Мел"
        texts=[x["value"] for x in expand(draft)["slides"][0]["layers"] if x["type"]=="text"]
        self.assertTrue({"Графит","Мел"}<=set(texts))
