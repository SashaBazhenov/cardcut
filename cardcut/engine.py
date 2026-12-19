"""Render approved asset layers. Do not generate product facts."""
import io
from itertools import combinations
import json
import os
import re
import warnings
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageChops, ImageCms, ImageColor, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

Image.MAX_IMAGE_PIXELS = 40_000_000
PROFILES = json.loads(Path(__file__).with_name("profiles.json").read_text(encoding="utf-8"))
KINDS = {"image", "text", "rect", "ellipse", "line", "shape", "path", "icon", "gradient"}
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

@lru_cache(maxsize=1)
def srgb_bytes():
    # LittleCMS creates a profile with the current timestamp. Freeze one profile
    # so exports are byte-identical across consecutive processes.
    return Path(__file__).with_name("standard-srgb.icc").read_bytes()


@lru_cache(maxsize=1)
def srgb_profile():
    return ImageCms.getOpenProfile(io.BytesIO(srgb_bytes()))


def image_at(path):
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        with Image.open(path) as source:
            src=ImageOps.exif_transpose(source)
            embedded=src.info.get("icc_profile")
            if not embedded:
                require(src.mode not in {"CMYK","LAB"},
                        f"Missing ICC profile for {src.mode} image: {path.name}. Convert it to sRGB.")
                return src.convert("RGBA")
            try:
                origin=ImageCms.getOpenProfile(io.BytesIO(embedded))
                converted=ImageCms.profileToProfile(src if src.mode in {"CMYK","LAB","L"} else src.convert("RGB"),
                                                     origin,srgb_profile(),outputMode="RGB")
            except (ImageCms.PyCMSError,OSError,ValueError) as e:
                raise ProjectError(f"Cannot read or convert the ICC profile: {path.name}. Export the source as sRGB.") from e
            alpha=src.getchannel("A") if "A" in src.getbands() else (
                src.convert("RGBA").getchannel("A") if "transparency" in src.info else None)
            result=converted.convert("RGBA")
            if alpha is not None:
                result.putalpha(alpha)
            return result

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
def load_font(size, bold, custom=None, family=None):
    options = [custom] if custom else [
        "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf"
    ]
    if family == "inter" and not custom:
        packaged=Path(__file__).with_name("fonts") / ("Inter-Bold.ttf" if bold else "Inter-Regular.ttf")
        options.insert(0,str(packaged))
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
    family=layer.get("font_family")
    require(family in (None,"inter"),"Use the built-in inter family or set a local TTF file.")
    custom=str(file_at(root,layer["font"])) if "font" in layer else None
    align=layer.get("align","left")
    require(align in {"left","center","right"},"Set text align to left, center, or right.")
    valign=layer.get("valign","top")
    require(valign in ("top","center","bottom"),"Set text valign to top, center, or bottom.")
    track=layer.get("tracking",0)
    lead=layer.get("line_spacing",.20)
    require(type(track) in (int,float) and -.03<=track<=.18,"Set tracking from -.03 to .18 em.")
    require(type(lead) in (int,float) and 0<=lead<=.65,"Set line spacing from 0 to .65 em.")
    for size in range(requested,max(8,round(requested*.65))-1,-1):
        font=load_font(size,bool(bold),custom,family)
        spacing=round(size*track)
        def length(value):
            return draw.textlength(value,font=font)+max(0,len(value)-1)*spacing
        lines=[]
        for paragraph in value.splitlines():
            line=""
            for word in paragraph.split():
                trial=(line+" "+word).strip()
                if line and length(trial)>width:
                    lines.append(line)
                    line=word
                else:
                    line=trial
            lines.append(line)
        ascent,descent=font.getmetrics()
        linegap=round(size*(1+lead))
        bounds=[draw.textbbox((0,0),line,font=font) for line in lines]
        y0=min(q[1]+j*linegap for j,q in enumerate(bounds))
        y1=max(q[3]+j*linegap for j,q in enumerate(bounds))
        lengths=[max(length(line),b[2]-b[0]) for line,b in zip(lines,bounds)]
        if max(lengths)<=width and y1-y0<=height:
            for j,line in enumerate(lines):
                off=round((width-lengths[j])*{"left":0,"center":.5,"right":1}[align])-bounds[j][0]
                y=j*linegap-y0
                if not spacing:
                    draw.text((off,y),line,font=font,fill=color)
                else:
                    for ch in line:
                        draw.text((round(off),y),ch,font=font,fill=color)
                        off+=draw.textlength(ch,font=font)+spacing
            if valign != "top":
                ink=tile.getchannel("A").getbbox()
                if ink:
                    fragment=tile.crop(ink)
                    vx=(width-fragment.width)//2 if align=="center" else ink[0]
                    vy=(height-fragment.height)//2 if valign=="center" else height-fragment.height if valign=="bottom" else ink[1]
                    tile=Image.new("RGBA",(width,height))
                    tile.alpha_composite(fragment,(vx,vy))
            return tile,size
    raise ProjectError("Text does not fit. Shorten it or use a larger box.")

def place_text(layer,width,height,root,background,anchors):
    """Resolve the same glyph box for preview, preflight and final render."""
    x,y,w,h=box(layer,width,height)
    tile,size=text_tile(layer,w,h,height,root,background)
    ink=tile.getchannel("A").getbbox()
    require(ink is not None,"Text must have visible glyphs.")
    if "flow" in layer:
        flow=layer["flow"]
        target=flow["after"]
        require(target in anchors,"Place the text anchor before the dependent text.")
        y=anchors[target]+round(flow["gap"]*height)-ink[1]
        require(y+ink[3]<=round(flow.get("limit",1)*height),
                "Connected text does not fit before the next block. Shorten the title or caption.")
        tile=tile.crop((0,0,w,ink[3]))
    if "text_id" in layer:
        anchors[layer["text_id"]]=y+ink[3]
    return x,y,tile,size,ink


def layout_preflight(slide,width,height,root,safe_inset):
    """Reject objectively broken type geometry, not deliberate text on a photo."""
    anchors={}; occupied=[]; layers=slide["layers"]
    pad_x=round(width*safe_inset); pad_y=round(height*safe_inset)
    vertical_gap=max(2,round(height*8/1600))
    physical_tol=2  # Raster roundoff only. Do not use as usable padding.
    tol=1.5
    for index,layer in enumerate(layers,1):
        if layer["type"]!="text":
            continue
        alpha=layer.get("opacity",1)
        require(type(alpha) in (int,float) and 0<alpha<=1,f"text_hidden: layer {index}. Use visible text.")
        try:
            x,y,_,size,(left,top,right,bottom)=place_text(
                layer,width,height,root,slide.get("background","#ffffff"),anchors)
        except ProjectError as e:
            raise ProjectError(f"text_fit: layer {index}: {e}") from e
        x0,y0,x1,y1=x+left,y+top,x+right,y+bottom
        minimum=.016 if slide.get("design_role")=="principal-apple-v1" and layer.get("layout_role")=="eyebrow" else .021
        require(size>=round(height*minimum),f"text_too_small: layer {index}. Shorten the copy or widen its column.")
        require(min(x0-pad_x,y0-pad_y,width-x1-pad_x,height-y1-pad_y)>=-physical_tol,
                f"text_outside_safe_area: layer {index}. Move the text inside the safe area.")
        if layer.get("layout_role") in ("badge_label","gallery_caption"):
            require(index>=2,f"layout_pair: layer {index} has no paired component.")
            pair=layers[index-2]
            px,py,pw,ph=box(pair,width,height)
            require(abs((x0+x1)/2-(px+pw/2))<=tol,
                    f"text_off_center: layer {index}. Center it on the paired component.")
            if layer["layout_role"]=="badge_label":
                require(pair["type"]=="shape" and pair.get("radius")==.5,
                        f"badge_shape: layer {index}. Use the shared capsule component.")
                require(abs((y0+y1)/2-(py+ph/2))<=tol,
                        f"text_off_center: layer {index}. Center it vertically in the capsule.")
                require(x0>=px+round(width*.008) and x1<=px+pw-round(width*.008),
                        f"badge_text_no_padding: layer {index}. Shorten the label.")
            else:
                require(pair["type"]=="image" and y0>=py+ph,
                        f"gallery_caption_position: layer {index}. Put the label below its photo.")
        occupied.append((index,x0,y0,x1,y1))
    for (i,x0,y0,x1,y1),(j,u0,v0,u1,v1) in combinations(occupied,2):
        if min(x1,u1)<=max(x0,u0):
            continue
        gap=max(y0,v0)-min(y1,v1)
        if gap<0:
            raise ProjectError(f"text_overlap: layers {i} and {j}. Separate the text blocks.")
        if gap<vertical_gap:
            raise ProjectError(f"text_gap: layers {i} and {j}. Increase the visible vertical gap.")


def scene(slide,width,height,root,*,strict_color=False):
    content=slide["layers"]
    canvas=Image.new("RGBA",(width,height),slide.get("background","#ffffff"))
    actual_text=[]
    anchors={}
    for index,layer in enumerate(content,1):
        kind=layer["type"]
        x,y,w,h=box(layer,width,height)
        tile=Image.new("RGBA",(w,h))
        alpha=layer.get("opacity",1)
        require(type(alpha) in (int,float) and 0<=alpha<=1,"Set opacity from 0 to 1.")
        if kind=="image":
            src=image_at(file_at(root,layer["src"]))
            def crop_asset(im):
                l,t,cw,ch=box({"box":layer["crop"]},im.width,im.height)
                return im.crop((l,t,l+cw,t+ch))
            if "crop" in layer and not layer.get("crop_after_trim"):
                src=crop_asset(src)
            if "cutout" in layer:
                cut=layer["cutout"]
                require(isinstance(cut,dict),"Set cutout to an object.")
                mask=image_at(file_at(root,cut["file"])) if cut.get("method")=="mask" else None
                src=extract(src,cut.get("method","flat"),cut.get("tolerance",35),mask)
            if layer.get("trim",False):
                channel=src.getchannel("A")
                if "trim_alpha" in layer:
                    threshold=layer["trim_alpha"]
                    require(type(threshold) is int and 1<=threshold<=255,"Use a silhouette threshold from 1 to 255.")
                    channel=channel.point(lambda value: 255 if value>=threshold else 0)
                bounds=channel.getbbox()
                require(bounds is not None,"The image is empty.")
                if "trim_alpha" in layer:
                    # Keep the antialiased edge; ignore near-invisible noise far outside the silhouette.
                    bounds=(max(0,bounds[0]-2),max(0,bounds[1]-2),min(src.width,bounds[2]+2),min(src.height,bounds[3]+2))
                src=src.crop(bounds)
            if "crop" in layer and layer.get("crop_after_trim"):
                src=crop_asset(src)
            src=effects(src,layer.get("adjust",{}))
            fit=layer.get("fit","contain")
            require(fit in ("contain","cover"),"Set image fit to contain or cover.")
            focus=layer.get("focus",[.5,.5])
            require(isinstance(focus,list) and len(focus)==2 and all(type(v) in (int,float) and 0<=v<=1 for v in focus),"Use a focus point from 0 to 1.")
            src=ImageOps.fit(src,(w,h),Image.Resampling.LANCZOS,centering=tuple(focus)) if fit=="cover" else ImageOps.contain(src,(w,h),Image.Resampling.LANCZOS)
            radius=layer.get("clip_radius",0)
            require(type(radius) in (int,float) and 0<=radius<=.5,"Set image corner radius from 0 to .5.")
            if radius:
                mask=Image.new("L",src.size)
                ImageDraw.Draw(mask).rounded_rectangle((0,0,src.width-1,src.height-1),radius=round(min(src.size)*radius),fill=255)
                src.putalpha(ImageChops.multiply(src.getchannel("A"),mask))
            if alpha<1:
                src.putalpha(src.getchannel("A").point(lambda v:round(v*alpha)))
            anchor=layer.get("anchor","center")
            require(anchor in ("top","center","bottom"),"Set image anchor to top, center or bottom.")
            offset_y={"top":0,"center":(h-src.height)//2,"bottom":h-src.height}[anchor]
            dest=(x+(w-src.width)//2,y+offset_y)
            shadow=layer.get("shadow",False)
            if shadow:
                require(shadow is True or isinstance(shadow,dict),"Set shadow to true or a contact-shadow object.")
                if isinstance(shadow,dict):
                    require(set(shadow)<={"type","opacity","blur"} and shadow.get("type")=="contact",
                            "Use shadow type contact with optional opacity and blur.")
                    opacity=shadow.get("opacity",.24)
                    blur=shadow.get("blur",max(3,width//180))
                    require(type(opacity) in (int,float) and 0<opacity<=.5,"Set contact-shadow opacity above 0 and at most 0.5.")
                    require(type(blur) is int and 1<=blur<=80,"Set contact-shadow blur from 1 to 80 pixels.")
                    alpha=src.getchannel("A"); bounds=alpha.getbbox()
                    if bounds:
                        floor_y=dest[1]+bounds[3]
                        center_x=dest[0]+(bounds[0]+bounds[2])//2+round(width*.006)
                        shadow_w=max(4,round((bounds[2]-bounds[0])*.72))
                        shadow_h=max(3,round(src.height*.045))
                        sh=Image.new("L",canvas.size)
                        ImageDraw.Draw(sh).ellipse((center_x-shadow_w//2,floor_y-shadow_h//2,
                                                   center_x+shadow_w//2,floor_y+shadow_h//2),
                                                  fill=round(255*opacity))
                        shading=Image.new("RGBA",canvas.size,(29,29,31,0))
                        shading.putalpha(sh.filter(ImageFilter.GaussianBlur(blur)))
                        canvas.alpha_composite(shading)
                else:
                    blur=max(3,width//110)
                    sh=Image.new("L",canvas.size)
                    sh.paste(src.getchannel("A"),(dest[0]+blur//2,dest[1]+blur))
                    shading=Image.new("RGBA",canvas.size,(20,24,37,0))
                    shading.putalpha(sh.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: v*35//100))
                    canvas.alpha_composite(shading)
            canvas.alpha_composite(src,dest)
            continue
        if kind=="text":
            x,y,tile,size,_=place_text(layer,width,height,root,slide.get("background","#fff"),anchors)
            actual_text.append(size)
        elif kind in {"shape","path","icon","gradient"}:
            from .vector import render_vector
            tile=render_vector(layer,w,h,width,root)
            if kind=="icon" and layer.get("optical"):
                a=tile.getchannel("A")
                b=a.point(lambda v: 255 if v>24 else 0).getbbox()
                if b:
                    # Optical normalization: match the longest visible dimension,
                    # preserve the original aspect, and keep all strokes in frame.
                    b=(max(0,b[0]-1),max(0,b[1]-1),min(w,b[2]+1),min(h,b[3]+1))
                    mark=ImageOps.contain(tile.crop(b),(max(1,round(w*.81)),max(1,round(h*.81))),Image.Resampling.LANCZOS)
                    tile=Image.new("RGBA",(w,h))
                    tile.alpha_composite(mark,((w-mark.width)//2,(h-mark.height)//2))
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
        if kind=="text" and strict_color:
            from .color_contract import text_contrast
            low=text_contrast(canvas,tile,x,y,layer.get("color","#161a22"),alpha)
            require(low>=4.5,
                    f"text_contrast: layer {index}: {low:.2f}:1 < 4.5:1. Use a contrasting text color or a solid panel.")
        if alpha<1:
            tile.putalpha(tile.getchannel("A").point(lambda v:round(v*alpha)))
        canvas.alpha_composite(tile,(x,y))
    rgb=Image.new("RGB",canvas.size,"white")
    rgb.paste(canvas,mask=canvas.getchannel("A"))
    return rgb,actual_text

def inspect(project,root,*,strict=False,only=None):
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
        text_detail=(i>1 and not rules.get("photo_only") and slide.get("content_only") is True
                     and any(isinstance(layer,dict) and layer.get("type")=="text" for layer in layers))
        require(text_detail or any(isinstance(layer,dict) and layer.get("type")=="image" for layer in layers),
                "Add a product image, or use a text-only layout for a detail slide.")
        text_ids=set()
        for layer in layers:
            require(isinstance(layer,dict) and layer.get("type") in KINDS,"Choose a supported layer type.")
            x,y,w,h=box(layer,width,height); kind=layer["type"]
            if rules.get("photo_only"):
                require(len(layers)==1 and kind=="image" and not (set(layer)-{"type","src","box","fit"}),"Ozon fresh photo-only mode accepts one image without effects or graphic overlays.")
            if kind in {"shape","path","icon","gradient"}:
                from .vector import export_svg
                export_svg(layer)
            if kind=="image":
                file_at(root,layer.get("src"))
            if kind=="text":
                if "flow" in layer:
                    flow=layer["flow"]
                    require(isinstance(flow,dict) and {"after","gap"}<=set(flow)<={"after","gap","limit"},"Define a text flow reference and gap.")
                    require(isinstance(flow["after"],str) and flow["after"] in text_ids,"Place a named text anchor earlier in the slide.")
                    for field,low,high in (("gap",0,.2),("limit",.05,1)):
                        q=flow.get(field,1)
                        require(type(q) in (int,float) and low<=q<=high,"Use a normalized text gap and limit.")
                if "text_id" in layer:
                    key=layer["text_id"]
                    require(isinstance(key,str) and bool(key.strip()) and key not in text_ids,"Use a unique non-empty text anchor name.")
                    text_ids.add(key)
                value=layer.get("value")
                require(isinstance(value,str) and value.strip(),"Add text to each text layer.")
                require(not BLOCK.search(value),f"Remove prices, promotions, contact data or calls to action (slide {i}).")
                require(isinstance(layer.get("evidence"),str) and layer["evidence"].strip(),f"Add an evidence reference for the text (slide {i}).")
                margin=rules["safe_inset"]
                if min(x/width,y/height,1-(x+w)/width,1-(y+h)/height)<margin-.001:
                    notes.append({"slide":i,"code":"text_near_edge"})
                if i==1 and market=="ozon" and y/height<.16 and x/width<.28:
                    notes.append({"slide":i,"code":"review_ozon_badge_area"})
        if (only is None or i==only) and (strict or project.get("strict_layout") is True or slide.get("layout_contract")=="store-v1"):
            try:
                layout_preflight(slide,width,height,root,rules["safe_inset"])
            except ProjectError as e:
                raise ProjectError(f"Slide {i}: {e}") from e
    return width,height,fmt,quality,notes

def save_bytes(image,fmt,quality,budget,quality_floor):
    for q in list(range(quality,quality_floor-1,-3))+[quality_floor]:
        out=io.BytesIO()
        image.save(out,fmt.upper(),icc_profile=srgb_bytes(),**({"optimize":True} if fmt=="png" else {"quality":q}))
        if out.tell() <= budget:
            return out.getvalue()
        if fmt=="png":
            break
    raise ProjectError("The file exceeds the profile size limit. Use JPEG or reduce dimensions.")

def render(project,root,outdir,only=None,preview=False,*,strict=False,strict_color=False):
    width,height,fmt,quality,notes=inspect(project,root,strict=strict,only=only)
    rules=profile(project["market"])
    slides=project["slides"]
    require(only is None or 1<=only<=len(slides),"Select an existing slide.")
    # Build every requested image before writing. Do not overwrite source files.
    output=[]
    for i,slide in enumerate(slides,1):
        if only is not None and i!=only:
            continue
        try:
            image,sizes=scene(slide,width,height,root,
                              strict_color=strict_color or slide.get("layout_contract")=="store-v1")
        except ProjectError as e:
            raise ProjectError(f"Slide {i}: {e}") from e
        text_layers=(layer for layer in slide["layers"] if layer["type"]=="text")
        if any(size/height<.021 and layer.get("layout_role")!="eyebrow" for size,layer in zip(sizes,text_layers)):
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
    if preview:
        preview_path=outdir/"preview.jpg"
        require(not preview_path.exists() and not preview_path.is_symlink(),"Use a new output directory. The preview already exists.")
        report["preview"]=preview_path.name
    for name,data,_ in output:
        with (outdir/name).open("xb") as f:
            f.write(data)
    if preview:
        cols=min(5,len(output));rows=(len(output)+cols-1)//cols
        h=round(height*240/width)
        sheet=Image.new("RGB",(cols*252+12,rows*(h+12)+12),"#182620")
        for j,(_,data,_) in enumerate(output):
            with Image.open(io.BytesIO(data)) as thumbnail:
                sheet.paste(thumbnail.resize((240,h),Image.Resampling.LANCZOS),(12+(j%cols)*252,12+(j//cols)*(h+12)))
        with preview_path.open("xb") as f:
            sheet.save(f,"JPEG",quality=92,icc_profile=srgb_bytes())
    with (outdir/"report.json").open("x",encoding="utf-8") as f:
        json.dump(report,f,ensure_ascii=False,indent=2)
    return report
