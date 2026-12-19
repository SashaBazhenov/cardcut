"""Expand agent-selected templates into regular Cardcut layers."""
import json
from pathlib import Path
from PIL import ImageColor
from .engine import ProjectError, require

CATALOG = json.loads(Path(__file__).with_name("templates.json").read_text(encoding="utf-8"))
DEFAULT = {"paper":"#EEEDFF", "ink":"#171538", "accent":"#2920DE",
           "wash":"#DCD7FA", "on_accent":"#FFFFFF"}

def catalog(name=None):
    if name is None:
        return {k:{x:y for x,y in v.items() if x!="layers"} for k,v in CATALOG.items()}
    require(isinstance(name,str) and name in CATALOG, "Choose a known template.")
    return CATALOG[name]

def expand(project):
    require(isinstance(project,dict) and project.get("v")==1,"Set project version v to 1.")
    theme=project.get("theme",{})
    require(isinstance(theme,dict) and set(theme)<=set(DEFAULT),"Use a known theme color.")
    palette=DEFAULT|theme
    for color in palette.values():
        try:
            require(isinstance(color,str) and len(color)==7 and color.startswith("#"),"Use #RRGGBB theme colors.")
            ImageColor.getrgb(color)
        except ValueError:
            raise ProjectError("Use #RRGGBB theme colors.") from None
    slides=project.get("slides")
    require(isinstance(slides,list),"Provide a list of slides.")
    result=[]
    for slide in slides:
        require(isinstance(slide,dict),"Use an object for each slide.")
        if "template" not in slide:
            result.append(slide)
            continue
        name=slide["template"]
        require(isinstance(name,str) and name in CATALOG,"Choose a known template.")
        rule=catalog(name)
        require("layers" not in slide,"Use a template or manual layers, not both.")
        require(slide.get("role") in rule["roles"],f"Use a supported slide role for {name}.")
        reason=slide.get("reason")
        require(isinstance(reason,str) and reason.strip(),f"Explain why you selected {name}.")
        slots=slide.get("slots",{})
        require(isinstance(slots,dict) and set(rule["required"])<=set(slots)<=set(rule["required"]+rule["optional"]),f"Check the required and optional slots for {name}.")
        auto_clean=project.get("market")=="ozon-fresh"
        if auto_clean:
            require(name=="cover" and set(slots)=={"product"},"Ozon Fresh accepts only the clean, product-only cover template. Use manual photo-only layers for detail slides.")
        if name=="cover" and "headline" not in slots:
            require("signal" not in slots,"Omit all overlays for a clean cover.")
            layers=[build({"type":"image","slot":"product","box":[.06,.06,.88,.88]},slots,palette)]
            require(not (auto_clean and (set(layers[0])-{"type","src","fit","box"})),"Use the original photo without cutout or adjustments for Ozon Fresh.")
            result.append({"role":slide["role"],"background":"#FFFFFF","layers":layers,"template_id":name,"template_reason":reason})
            continue
        layers=[]
        for entry in rule["layers"]:
            if "when" in entry and entry["when"] not in slots:
                continue
            layers.append(build(entry,slots,palette))
        result.append({"role":slide["role"],"background":palette["paper"],"layers":layers,"template_id":name,"template_reason":reason})
    return project|{"slides":result}

def build(entry,slots,palette):
    kind=entry["type"]
    layer={key:(palette[value[1:]] if isinstance(value,str) and value.startswith("$") else value)
           for key,value in entry.items() if key not in {"slot","when"}}
    slot=entry.get("slot")
    if slot is None:
        return layer
    value=slots[slot]
    if kind=="image":
        if isinstance(value,str):
            layer["src"]=value
        else:
            require(isinstance(value,dict) and "src" in value and set(value)<={"src","trim","cutout","adjust","fit"},f"Use an image path or an image object in {slot}.")
            layer.update(value)
    else:
        require(isinstance(value,dict) and set(value)=={"value","evidence"},f"Set value and evidence in {slot}.")
        layer.update(value)
    return layer
