"""Render approved asset layers. Do not generate product facts."""
import io
import json
import os
import re
import warnings
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

Image.MAX_IMAGE_PIXELS = 40_000_000
PROFILES = json.loads(Path(__file__).with_name("profiles.json").read_text(encoding="utf-8"))
KINDS = {"image", "text", "rect", "ellipse", "line"}
BLOCK = re.compile(r"https?://|www\.|(?:^|\s)@[\w]+|[\w.+-]+@[\w.-]+\.\w+|[₽€$]|\d\s*(?:руб\b|р\.)|скидк|промокод|купи(?:ть|те)\b|закаж(?:и|ите)\b|бесплатная доставка|(?:\+7|8)[ ()-]*\d(?:[ ()-]*\d){9}", re.I)

class ProjectError(ValueError):
    pass

def require(ok, message):
    if not ok:
        raise ProjectError(message)

def file_at(root, filename):
    require(isinstance(filename, str) and bool(filename), "Set a project-relative file path.")
    p = (root / filename).resolve()
    require(not Path(filename).is_absolute() and p.is_relative_to(root) and p.is_file(), f"File must exist inside the project: {filename}")
    return p

def image_at(path):
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        with Image.open(path) as source:
            return ImageOps.exif_transpose(source).convert("RGBA")

def box(layer, width, height):
    value = layer.get("box")
    require(isinstance(value, list) and len(value)==4 and all(type(n) in (int,float) and 0 <= n <= 1 for n in value), "Use box: [x,y,w,h], with values from 0 to 1.")
    x,y,w,h=value
    require(x+w<=1.000001 and y+h<=1.000001 and w>0 and h>0, "Keep each box inside the card.")
    out = [round(x*width),round(y*height),round(w*width),round(h*height)]
    require(out[2]>0 and out[3]>0, "Use a box at least one pixel wide and high.")
    return out

def profile(key):
    require(isinstance(key,str) and key in ("ozon","wildberries","ozon-fresh"), "Choose a marketplace: ozon, wildberries, or ozon-fresh.")
    return PROFILES["defaults"] | PROFILES[key]

def extract(src, method="flat", tolerance=35, mask=None):
    if method == "mask":
        require(mask is not None and mask.size==src.size, "Use a mask with the same dimensions as the image.")
        alpha = mask.getchannel("A") if "A" in mask.getbands() and mask.getchannel("A").getextrema() != (255,255) else mask.convert("L")
        src.putalpha(ImageChops.multiply(src.getchannel("A"),alpha))
        return src
    if method == "ai":
        try:
            from rembg import new_session, remove
            return remove(src, session=ai_session(new_session))
        except ImportError as exc:
            raise ProjectError('Install the AI option: pip install ".[ai]".') from exc
    require(method=="flat", "Choose a cutout method: flat, mask, or ai.")
    require(type(tolerance) is int and 0<=tolerance<=120, "Set flat tolerance from 0 to 120.")
    rgb=src.convert("RGB")
    w,h=rgb.size
    outer=Image.new("RGB",(w+2,h+2))
    outer.paste(rgb,(1,1))
    # Create a connected border mask. Preserve similar colors inside the object.
    background=rgb.getpixel((0,0))
    for coords in [(0,0,w+1,0),(0,h+1,w+1,h+1),(0,0,0,h+1),(w+1,0,w+1,h+1)]:
        ImageDraw.Draw(outer).line(coords,fill=background)
    axes=[ImageChops.difference(c,Image.new("L",outer.size,ref)) for c,ref in zip(outer.split(),background)]
    delta=ImageChops.lighter(ImageChops.lighter(axes[0],axes[1]),axes[2])
    candidate=delta.point(lambda n: 0 if n<=tolerance else 255)
    ImageDraw.floodfill(candidate,(0,0),128)
    bg=candidate.crop((1,1,w+1,h+1)).point(lambda n: 0 if n==128 else 255)
    src.putalpha(ImageChops.multiply(src.getchannel("A"),bg))
    require(src.getchannel("A").getbbox() is not None, "The cutout is empty. Use a mask or change the tolerance.")
    return src

@lru_cache(maxsize=1)
def ai_session(factory):
    return factory("u2net")

def effects(image, processing):
    require(isinstance(processing,dict) and set(processing)<={"brightness","contrast","saturation","sharpness","blur"}, "Choose supported image adjustments.")
    alpha=image.getchannel("A")
    for key,cls in (("brightness",ImageEnhance.Brightness),("contrast",ImageEnhance.Contrast),("saturation",ImageEnhance.Color),("sharpness",ImageEnhance.Sharpness)):
        if key in processing:
            amount=processing[key]
            require(type(amount) in (int,float) and 0<=amount<=3, "Set each image adjustment from 0 to 3.")
            image=cls(image).enhance(amount)
    if "blur" in processing:
        radius=processing["blur"]
        require(type(radius) in (int,float) and 0<=radius<=24, "Set blur from 0 to 24 pixels.")
        image=image.filter(ImageFilter.GaussianBlur(radius))
        alpha=alpha.filter(ImageFilter.GaussianBlur(radius))
    image.putalpha(alpha)
    return image

@lru_cache(maxsize=128)
def load_font(size, bold, custom=None):
    options = [custom] if custom else [
        "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf"
    ]
    for value in options:
        try:
            return ImageFont.truetype(value,size)
        except OSError:
            continue
    raise ProjectError("Install DejaVu Sans or set the project font to a local TTF file.")

def text_tile(layer,width,height,canvas_height,root,background):
    value=layer.get("value")
    require(isinstance(value,str) and value.strip() and len(value)<=300,"Enter 1 to 300 characters per text layer.")
    scale=layer.get("size",.035)
    require(type(scale) in (int,float) and .01<=scale<=.15,"Set text size from 0.01 to 0.15 of the card height.")
    requested=max(9,round(scale*canvas_height))
    color=layer.get("color","#161a22")
    tile=Image.new("RGBA",(width,height))
    draw=ImageDraw.Draw(tile)
    bold=layer.get("bold",False)
    custom=str(file_at(root,layer["font"])) if "font" in layer else None
    align=layer.get("align","left")
    require(align in {"left","center","right"},"Set text align to left, center, or right.")
    for size in range(requested,max(8,round(requested*.65))-1,-1):
        font=load_font(size,bool(bold),custom)
        lines=[]
        for paragraph in value.splitlines():
            line=""
            for word in paragraph.split():
                trial=(line+" "+word).strip()
                if line and draw.textlength(trial,font=font)>width:
                    lines.append(line)
                    line=word
                else:
                    line=trial
            lines.append(line)
        spacing=max(3,size//5)
        rendered="\n".join(lines)
        b=draw.multiline_textbbox((0,0),rendered,font=font,spacing=spacing,align=align)
        if b[2]-b[0]<=width and b[3]-b[1]<=height:
            offset=(width-(b[2]-b[0])) * {"left":0,"center":.5,"right":1}[align]
            draw.multiline_text((round(offset)-b[0],-b[1]),rendered,font=font,fill=color,spacing=spacing,align=align)
            return tile,size
    raise ProjectError("Text does not fit. Shorten it or use a larger box.")

def scene(slide,width,height,root):
    content=slide["layers"]
    canvas=Image.new("RGBA",(width,height),slide.get("background","#ffffff"))
    actual_text=[]
    for layer in content:
        kind=layer["type"]
        x,y,w,h=box(layer,width,height)
        tile=Image.new("RGBA",(w,h))
        if kind=="image":
            src=image_at(file_at(root,layer["src"]))
            if "cutout" in layer:
                cut=layer["cutout"]
                require(isinstance(cut,dict),"Set cutout to an object.")
                mask=image_at(file_at(root,cut["file"])) if cut.get("method")=="mask" else None
                src=extract(src,cut.get("method","flat"),cut.get("tolerance",35),mask)
            if layer.get("trim",False):
                bounds=src.getchannel("A").getbbox()
                require(bounds is not None,"The image is empty.")
                src=src.crop(bounds)
            src=effects(src,layer.get("adjust",{}))
            fit=layer.get("fit","contain")
            require(fit in ("contain","cover"),"Set image fit to contain or cover.")
            src=ImageOps.fit(src,(w,h),Image.Resampling.LANCZOS) if fit=="cover" else ImageOps.contain(src,(w,h),Image.Resampling.LANCZOS)
            dest=(x+(w-src.width)//2,y+(h-src.height)//2)
            if layer.get("shadow",False):
                blur=max(3,width//110)
                sh=Image.new("L",canvas.size)
                sh.paste(src.getchannel("A"),(dest[0]+blur//2,dest[1]+blur))
                shading=Image.new("RGBA",canvas.size,(20,24,37,0))
                shading.putalpha(sh.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: v*35//100))
                canvas.alpha_composite(shading)
            canvas.alpha_composite(src,dest)
            continue
        if kind=="text":
            tile,size=text_tile(layer,w,h,height,root,slide.get("background","#fff"))
            actual_text.append(size)
        else:
            draw=ImageDraw.Draw(tile)
            fill=layer.get("fill","#d9e0ec")
            shape=(0,0,w-1,h-1)
            if kind=="rect":
                draw.rounded_rectangle(shape,radius=min(w//2,h//2,round(width*layer.get("radius",0))),fill=fill)
            elif kind=="ellipse":
                draw.ellipse(shape,fill=fill)
            elif kind=="line":
                draw.line((0,h//2,w-1,h//2),fill=fill,width=max(1,min(w,h)))
        canvas.alpha_composite(tile,(x,y))
    rgb=Image.new("RGB",canvas.size,"white")
    rgb.paste(canvas,mask=canvas.getchannel("A"))
    return rgb,actual_text

def inspect(project,root):
    require(isinstance(project,dict) and project.get("v")==1,"Set project version v to 1.")
    require(isinstance(project.get("brief"),str) and bool(project["brief"].strip()),"Add the client brief or its local reference to the project.")
    market=project.get("market")
    rules=profile(market)
    cfg=project.get("export",{})
    require(isinstance(cfg,dict),"Set export to an object.")
    width,height=cfg.get("width",rules["width"]),cfg.get("height",rules["height"])
    category=project.get("category")
    require(isinstance(category,str) and category.strip(),"Set a product category.")
    minimum=rules.get("fashion_min",rules["min"]) if category=="fashion" else rules["min"]
    require(type(width) is int and type(height) is int and minimum[0]<=width<=4320 and minimum[1]<=height<=5760,f"Use dimensions from {minimum[0]}×{minimum[1]} to 4320×5760.")
    a,b=rules.get("ratio",[3,4])
    require(width*b==height*a,f"Use the Cardcut profile ratio {a}:{b}.")
    fmt=cfg.get("format",rules["format"])
    require(fmt in rules["formats"],"Use jpeg, png or webp.")
    quality=cfg.get("quality",rules["quality"])
    require(type(quality) is int and rules.get("quality_min",80)<=quality<=100,"Set a valid export quality.")
    slides=project.get("slides")
    require(isinstance(slides,list) and 1<=len(slides)<=rules["max_slides"],"Add 1 to 30 cards.")
    notes=[]
    if market=="ozon" and len(slides)<3:
        notes.append({"code":"recommended_extra_images"})
    for i,slide in enumerate(slides,1):
        require(isinstance(slide,dict) and slide.get("role")==("cover" if i==1 else "detail"),"Put one cover first. Set the other roles to detail.")
        layers=slide.get("layers")
        require(isinstance(layers,list) and 1<=len(layers)<=120,"Use 1 to 120 layers per slide.")
        require(any(isinstance(layer,dict) and layer.get("type")=="image" for layer in layers),"Add a product image to each slide.")
        for layer in layers:
            require(isinstance(layer,dict) and layer.get("type") in KINDS,"Choose a supported layer type.")
            x,y,w,h=box(layer,width,height); kind=layer["type"]
            if rules.get("photo_only"):
                require(len(layers)==1 and kind=="image" and not (set(layer)-{"type","src","box","fit"}),"Ozon fresh photo-only mode accepts one image without effects or graphic overlays.")
            if kind=="image":
                file_at(root,layer.get("src"))
            if kind=="text":
                value=layer.get("value")
                require(isinstance(value,str) and value.strip(),"Add text to each text layer.")
                require(not BLOCK.search(value),f"Remove prices, promotions, contact data or calls to action (slide {i}).")
                require(isinstance(layer.get("evidence"),str) and layer["evidence"].strip(),f"Add an evidence reference for the text (slide {i}).")
                margin=rules["safe_inset"]
                if min(x/width,y/height,1-(x+w)/width,1-(y+h)/height)<margin-.001:
                    notes.append({"slide":i,"code":"text_near_edge"})
                if i==1 and market=="ozon" and y/height<.16 and x/width<.28:
                    notes.append({"slide":i,"code":"review_ozon_badge_area"})
    return width,height,fmt,quality,notes

def save_bytes(image,fmt,quality,budget,quality_floor):
    for q in list(range(quality,quality_floor-1,-3))+[quality_floor]:
        out=io.BytesIO()
        image.save(out,fmt.upper(),**({"optimize":True} if fmt=="png" else {"quality":q}))
        if out.tell() <= budget:
            return out.getvalue()
        if fmt=="png":
            break
    raise ProjectError("The file exceeds the profile size limit. Use JPEG or reduce dimensions.")

def render(project,root,outdir,only=None):
    width,height,fmt,quality,notes=inspect(project,root)
    rules=profile(project["market"])
    slides=project["slides"]
    require(only is None or 1<=only<=len(slides),"Select an existing slide.")
    # Build every requested image before writing. Do not overwrite source files.
    output=[]
    for i,slide in enumerate(slides,1):
        if only is not None and i!=only:
            continue
        image,sizes=scene(slide,width,height,root)
        if any(size/height < .021 for size in sizes):
            notes.append({"slide":i,"code":"small_text_mobile_review"})
        name=f"{i:02d}_{slide['role']}.{('jpg' if fmt=='jpeg' else fmt)}"
        payload=save_bytes(image,fmt,quality,rules["max_bytes"],rules.get("quality_min",80))
        output.append((name,payload,slide))
    outdir.mkdir(parents=True,exist_ok=True)
    records=[]
    for name,data,slide in output:
        path=outdir/name
        require(not path.exists() and not path.is_symlink(),"Use a new output directory. Cardcut does not overwrite files.")
        record={"file":name,"role":slide["role"],"bytes":len(data),"width":width,"height":height}
        if slide.get("template_id"):
            record.update(template=slide["template_id"],reason=slide["template_reason"])
        records.append(record)
    report={"market":project["market"],"profile_revision":PROFILES["revision"],"files":records,"warnings":notes,"manual_review_required":True}
    require(not (outdir/"report.json").exists() and not (outdir/"report.json").is_symlink(),"Use a new output directory. The report already exists.")
    for name,data,_ in output:
        with (outdir/name).open("xb") as f:
            f.write(data)
    with (outdir/"report.json").open("x",encoding="utf-8") as f:
        json.dump(report,f,ensure_ascii=False,indent=2)
    return report
