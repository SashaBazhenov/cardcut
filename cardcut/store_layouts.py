"""Object-led compositions. No prices, UI controls or marketplace graphics."""
from PIL import ImageColor
from .engine import require

STORE={
 "store_showcase":{"roles":["cover","detail"],"required":["product","headline"],
    "optional":["caption","kicker","swatches"],
    "use":"A neutral product display with text anchored below the specimen."},
 "store_tone":{"roles":["cover","detail"],"required":["product","headline"],
    "optional":["caption","kicker"],
    "use":"A full product on a two-tone stage. The object bridges the color boundary."},
 "store_macro":{"roles":["detail"],"required":["macro","headline"],
    "optional":["caption","kicker"],
    "use":"An edge-led detail photograph with one upper typographic block."},
 "store_split":{"roles":["detail"],"required":["product","texture1","texture2","headline"],
    "optional":["caption","kicker"],
    "use":"A product anchor and two texture crops in a separate right column."},
 "store_pattern":{"roles":["detail"],"required":["product","texture1","headline"],
    "optional":["caption","kicker"],
    "use":"An editorial field of repeated material. Show one product, not a fake quantity."},
}

def build_store(project,slide,palette):
    require(project.get("market")!="ozon-fresh","Use the plain-photo profile for Ozon Fresh.")
    name=slide["template"]; cfg=STORE[name]; slots=slide.get("slots")
    require(slide.get("role") in cfg["roles"],f"Use {name} for: {', '.join(cfg['roles'])}.")
    require("layers" not in slide,"Use a template or manual layers, not both.")
    require(isinstance(slots,dict) and set(cfg["required"])<=set(slots)<=set(cfg["required"]+cfg["optional"]),f"Check the slots for {name}.")
    reason=slide.get("reason")
    require(isinstance(reason,str) and reason.strip(),"Explain why you selected the layout.")
    colors={"paper":"#F8F8F7","wash":"#CED9F0","deep":"#96AFDB","ink":"#18222E",
      "muted":"#4A5A6B","light":"#F8FAFD","accent":"#BF4630","panel":"#FFFFFF"} | palette
    layers=[]
    def text(k,b,z,color="ink",bold=True,limit=.389):
        if k not in slots:return
        v=slots[k]
        require(isinstance(v,dict) and set(v)=={"value","evidence"} and all(isinstance(t,str) and t.strip() for t in v.values()),f"Set text and evidence for {k}.")
        char_limit={"headline":48,"caption":78,"kicker":26}[k]
        require(len(v["value"])<=char_limit,f"Keep {k} at or below {char_limit} characters.")
        meta={"text_id":"store-headline"} if k=="headline" else {}
        if k=="caption":
            meta={"flow":{"after":"store-headline","gap":28/1600,"limit":limit}}
        layers.append(dict(type="text",box=b,size=z,bold=bold,color=colors[color],tracking=-.018 if k=="headline" else 0,line_spacing=.16,**v,**meta))
    def image(k,b,fit="contain",shadow=False):
        v=slots[k]
        if isinstance(v,str):v={"src":v}
        require(isinstance(v,dict) and "src" in v and set(v)<={"src","trim","cutout","adjust","focus","crop"},"Use an image path or a product image object.")
        layers.append(dict(type="image",box=b,fit=fit,shadow=shadow,**v))
    def rect(b,color):
        layers.append(dict(type="rect",box=b,fill=colors[color]))
    def swatches(y):
        raw=slots.get("swatches",[])
        require(isinstance(raw,list) and (not raw or 2<=len(raw)<=5),"Use two to five verified variations or omit swatches.")
        for i,v in enumerate(raw):
            require(isinstance(v,dict) and set(v)=={"hex","evidence"} and isinstance(v["evidence"],str) and v["evidence"].strip(),"Confirm the source of each color option.")
            color=v["hex"]
            require(isinstance(color,str) and len(color)==7 and color.startswith("#"),"Use #RRGGBB for swatches.")
            ImageColor.getrgb(color)
            x=.50+(i-(len(raw)-1)/2)*.045-.013
            layers.append(dict(type="ellipse",box=[x,y,.026,.0195],fill=color))
    if name=="store_showcase":
        rect([0,0,1,1],"panel")
        image("product",[.13,.115,.74,.535],shadow=True)
        swatches(.667)
        text("kicker",[.079,.72,.84,.045],.025,"accent")
        text("headline",[.079,.784,.84,.078],.052)
        text("caption",[.079,.874,.84,.057],.030,"muted",False,limit=.94)
    elif name=="store_tone":
        rect([0,0,1,1],"wash")
        rect([0,.681,1,.319],"deep")
        lower=.081 if slide["role"]=="cover" and "kicker" in slots else 0
        text("kicker",[.08,.081+lower,.84,.050],.025,"muted")
        text("headline",[.08,.164+lower,.84,.115],.074)
        text("caption",[.08,.286+lower,.84,.064],.039,"ink",False,limit=.405+lower*.35)
        image("product",[.149,.411+lower*.35,.702,.519-lower*.35],shadow=True)
    elif name=="store_macro":
        rect([0,0,1,1],"paper")
        text("kicker",[.08,.083,.84,.052],.025,"muted")
        text("headline",[.08,.153,.84,.115],.070)
        text("caption",[.08,.274,.84,.079],.037,"muted",False)
        image("macro",[0,.405,1,.595],"cover")
    elif name=="store_split":
        rect([0,0,1,1],"wash")
        text("kicker",[.08,.079,.84,.055],.025,"muted")
        text("headline",[.08,.150,.84,.110],.070)
        text("caption",[.08,.272,.84,.090],.037,"ink",False)
        rect([0,.418,.625,.582],"deep")
        image("product",[.045,.467,.54,.471],shadow=True)
        image("texture1",[.625,.418,.375,.291],"cover")
        image("texture2",[.625,.709,.375,.291],"cover")
    else:
        rect([0,0,1,1],"deep")
        text("kicker",[.08,.076,.84,.05],.025,"light")
        text("headline",[.08,.148,.84,.126],.075,"light")
        text("caption",[.08,.285,.84,.084],.037,"light",False)
        for row in range(2):
            for col in range(3):
                image("texture1",[.012+col*.331,.419+row*.288,.316,.276],"cover")
        image("product",[.24,.447,.52,.482],shadow=True)
    return dict(role=slide["role"],template_id=name,template_reason=reason,background=colors["paper"],layers=layers)
