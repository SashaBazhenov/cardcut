"""Retail cover with SKU-specific benefits and optional approved marks."""
from urllib.parse import urlparse
from .engine import require
from .vector import ICONS

MARK_KINDS={"technology","certification","origin"}

def proof_text(value, name, *, limit=48):
    require(isinstance(value,dict) and set(value)=={"value","evidence"},f"Set value and evidence for {name}.")
    require(isinstance(value["value"],str) and 0<len(value["value"].strip())<=limit,f"Keep {name} to {limit} characters.")
    require(isinstance(value["evidence"],str) and value["evidence"].strip(),f"Provide evidence for {name}.")
    return value

def official_ref(s):
    return isinstance(s,str) and urlparse(s).scheme=="https" and bool(urlparse(s).hostname)

def expand_retail(project,slide,palette):
    require(slide.get("role")=="cover" and slide.get("template")=="cover","Use retail mode on the cover only.")
    require(project.get("market")!="ozon-fresh","Use a plain product photo for Ozon Fresh.")
    slots=slide.get("slots")
    require(isinstance(slots,dict) and set(slots)<={"stage","headline","brand_logo","benefits","marks"},"Use retail cover slots: stage, headline, brand_logo, benefits and marks.")
    require(isinstance(slots.get("stage"),str) and bool(slots["stage"].strip()),"Set the full-frame product photograph path in stage.")
    side=slide.get("copy_side","right")
    require(side in {"left","right"},"Set copy_side to left or right.")
    benefits=slots.get("benefits")
    require(isinstance(benefits,list) and 2<=len(benefits)<=3,"Use two or three verified cover benefits.")
    marks=slots.get("marks",[])
    require(isinstance(marks,list) and len(marks)<=2,"Use no more than two official marks.")
    for mark in marks:
        require(isinstance(mark,dict) and set(mark)=={"kind","src","official_source","product_evidence","authorized"},"Attach the mark file, official source, SKU evidence and authorization.")
        require(mark["kind"] in MARK_KINDS,"Choose technology, certification or origin.")
        require(official_ref(mark["official_source"]) and isinstance(mark["product_evidence"],str) and mark["product_evidence"].strip() and mark["authorized"] is True,"Use an official source, proof for this SKU and confirmed permission.")
    brand=slots.get("brand_logo")
    if brand is not None:
        require(isinstance(brand,dict) and set(brand)=={"src","official_source","product_evidence","authorized"},"Attach the product brand file, official source, SKU evidence and authorization.")
        require(official_ref(brand["official_source"]) and isinstance(brand["product_evidence"],str) and brand["product_evidence"].strip() and brand["authorized"] is True,"Do not use a seller's mark as the product brand.")
    reason=slide.get("reason")
    require(isinstance(reason,str) and reason.strip(),"Explain why the retail cover is appropriate.")
    headline=proof_text(slots.get("headline"),"headline")
    theme=dict(text=palette.get("light","#F3FBFF"),accent=palette["accent"],
        panel=palette.get("deep","#122C44"),small=palette.get("wash","#E0EFFF"))
    tx=.39 if side=="right" else .075
    bx=.611 if side=="right" else .075
    L=[{"type":"image","src":slots["stage"],"box":[0,0,1,1],"fit":"cover"}]
    def text(info,box,size,color,bold=True):
        L.append({"type":"text","box":box,"size":size,"color":theme[color],"bold":bold,"tracking":-.012 if bold else 0,"line_spacing":.12,**info})
    def asset(mark,box):
        L.append({"type":"image","box":box,"src":mark["src"],"fit":"contain","asset_provenance":mark})
    if brand is not None:
        asset(brand,[tx,.075,.30,.070])
    text(headline,[tx,.172,.535,.170],.082,"text")
    seen=set()
    for i,item in enumerate(benefits):
        require(isinstance(item,dict) and set(item)<={"value","evidence","icon","label"},"Use value, evidence, and optional icon and label.")
        core=proof_text({k:v for k,v in item.items() if k in {"value","evidence"}},"benefit",limit=27)
        require(core["value"].casefold().strip() not in seen,"Do not repeat a cover benefit.")
        seen.add(core["value"].casefold().strip())
        icon=item.get("icon","check")
        require(isinstance(icon,str) and icon in ICONS,"Use a Cardmaster icon, not a simulated certification mark.")
        y=.375+i*.114
        L.append({"type":"shape","shape":"rect","box":[bx,y,.314,.094],"corners":[.14,.14,.14,.14],
          "fill":theme["panel"],"stroke":theme["small"],"stroke_width":.008,"opacity":.93})
        L.append({"type":"icon","box":[bx+.018,y+.021,.048,.042],"name":icon,"stroke":theme["accent"],"stroke_width":.065})
        text(core,[bx+.079,y+.016,.221,.047],.035,"text")
        if "label" in item:
            label={"value":item["label"],"evidence":core["evidence"]}
            text(proof_text(label,"benefit label",limit=28),[bx+.081,y+.057,.217,.033],.029,"small",False)
    for j,mark in enumerate(marks):
        # The image is moved and fitted, but not redrawn or recolored.
        asset(mark,[tx+j*.218,.806,.20,.10])
    return {"role":"cover","template_id":"retail_cover","template_reason":reason,"layers":L}
