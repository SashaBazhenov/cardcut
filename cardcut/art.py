"""Compose art-directed layouts without embedding product facts."""
from .engine import require
from .components import badge

STYLES = {
 "apple": {"paper":"#F5F5F7","ink":"#1D1D1F","accent":"#BF4800","wash":"#E8ECEF",
           "on_accent":"#FFFFFF","deep":"#1D1D1F","muted":"#6E6E73","panel":"#FFFFFF","light":"#F5F5F7"},
 "editorial": {"paper":"#F4F4E9","ink":"#12271F","accent":"#C8EE9D","wash":"#DDE9D7",
               "on_accent":"#152B20","deep":"#153B30","muted":"#4D6358","panel":"#FFFFFF","light":"#F3FCED"},
 "studio": {"paper":"#F4F2EE","ink":"#1E2431","accent":"#BBCDFF","wash":"#DDDDEB",
            "on_accent":"#1D2744","deep":"#232D47","muted":"#525B73","panel":"#FFFFFF","light":"#F7F7FF"},
 "workshop":{"paper":"#F0EADD","ink":"#24251C","accent":"#E0EE78","wash":"#E4DDC8",
             "on_accent":"#24251C","deep":"#353A29","muted":"#5F604E","panel":"#FFFDF4","light":"#F3F8E6"},
}
OPTIONAL={"eyebrow","logo","background","detail","icon","subhead"}

def variations(name,slots,c,style):
    L=[]
    def base(kind,box,**kwargs): L.append({"type":kind,"box":box,**kwargs})
    def shape(box,fill,corners=(.12,.12,.12,.12),stroke=None):
        base("shape",box,shape="rect",fill=c[fill],corners=list(corners),**({"stroke":c[stroke],"stroke_width":.007} if stroke else {}))
    def grad(box,start,end,direction="vertical",opacity=1):
        base("gradient",box,gradient={"from":c[start],"to":c[end],"direction":direction},opacity=opacity)
    def text(slot,box,size=.038,color="ink",weight=True,align="left",tracking=0):
        if slot not in slots:return
        v=slots[slot]
        require(isinstance(v,dict) and set(v)=={"value","evidence"},f"Set value and evidence for {slot}.")
        extra={}
        if style=="apple":
            if slot=="eyebrow":
                require(len(v["value"].split())<=2 and v["value"]==v["value"].upper(),
                        "Use an uppercase eyebrow of one or two words for the Apple role.")
                size=.018; tracking=.08; extra["layout_role"]="eyebrow"
            elif slot=="headline":
                require(len(v["value"].split())<=4,"Keep the Apple hero headline to four words or fewer.")
                size=max(.042,min(size,.052))
            else:
                size=.024 if weight and size>=.034 else .022
        base("text",box,size=size,color=c[color],bold=weight,align=align,tracking=tracking,line_spacing=.11,**v,**extra)
    def image(slot,box,fit="contain",rounded=0,shadow=False):
        if slot not in slots:return
        value=slots[slot]
        val={"src":value} if isinstance(value,str) else value
        require(isinstance(val,dict) and "src" in val and set(val)<={"src","trim","cutout","adjust","fit","focus"}, f"Use an image path or image object for {slot}.")
        options={"fit":fit,"shadow":shadow,"clip_radius":rounded}
        if style=="apple" and slot in {"product","flatlay"} and val.get("fit",fit)=="contain":
            options["shadow"]={"type":"contact","opacity":.24}
            options["anchor"]="bottom"
        base("image",box,**(options|val))
    def icon(name,box,color="ink"):
        base("icon",box,name=name,stroke=c[color],stroke_width=.067,optical=True)
    def rule(x,y,w,color="muted"):
        if style=="apple":
            base("rect",[x,y,w,.0015],fill="#D2D2D7")
        else:
            shape([x,y,w,.0025],color,(0,0,0,0))
    def pill(slot,box,color="accent",ink="ink",size=.030):
        if slot not in slots:return
        v=slots[slot]
        require(isinstance(v,dict) and set(v)=={"value","evidence"},f"Set value and evidence for {slot}.")
        L.extend(badge(v,box,c[color],c[ink],size=size))
    def smallhead():
        if "logo" in slots:
            image("logo",[.075,.072,.22,.06])
        else:
            text("eyebrow",[.075,.075,.79,.055],.029,"muted",True,tracking=.065)

    if name=="cover" and style=="workshop":
        grad([0,0,1,1],"deep","ink","diagonal")
        image("background",[0,.34,1,.66],"cover")
        if "logo" in slots:
            image("logo",[.325,.072,.23,.061])
        else:
            text("eyebrow",[.325,.072,.6,.053],.028,"accent",True,tracking=.065)
        text("headline",[.08,.166,.84,.153],.083,"light")
        image("product",[.195,.34,.721,.55],shadow=True)
        pill("signal",[.072,.85,.58,.081],"accent","ink",.031)
    elif name=="cover" and style=="studio":
        grad([0,0,1,1],"paper","wash","vertical")
        if "logo" in slots:
            image("logo",[.325,.079,.235,.06])
        else:
            text("eyebrow",[.325,.075,.605,.06],.029,"muted",True,tracking=.06)
        text("headline",[.086,.172,.841,.153],.081)
        shape([.068,.33,.86,.529],"panel",(.18,.18,.18,.18))
        image("background",[.078,.345,.63,.49],"cover",.11)
        image("product",[.095,.357,.575,.477],shadow=True)
        if "signal" in slots:
            shape([.667,.467,.235,.263],"deep",(.22,.22,.22,.22))
            icon("pen",[.726,.502,.11,.08],"accent")
            text("signal",[.695,.61,.178,.087],.031,"light",True,"center")
        rule(.087,.902,.826,"muted")
    elif name=="cover":
        grad([0,0,1,1],"paper","wash","diagonal")
        shape([.065,.30,.87,.59],"wash",(.19,.19,.13,.13))
        if "background" in slots:
            image("background",[.065,.30,.87,.59],"cover",.10)
        else:
            base("ellipse",[.2,.33,.63,.49],fill=c["light"],opacity=.56)
        if "logo" not in slots: rule(.075,.148,.85)
        if "logo" in slots:
            image("logo",[.345,.073,.23,.061])
        else:
            text("eyebrow",[.325,.075,.599,.055],.029,"muted",True,tracking=.065)
        text("headline",[.075,.17,.85,.123],.083)
        image("product",[.10,.31,.80,.56],shadow=True)
        pill("signal",[.075,.855,.54,.081])
    elif name=="benefit":
        grad([0,0,1,1],"paper","wash","vertical")
        smallhead()
        text("headline",[.075,.153,.85,.149],.073)
        image("proof",[.065,.325,.865,.548],"cover",.10)
        shape([.615,.626,.306,.29],"deep",(.15,.15,.15,.15))
        icon(slots.get("icon","eraser"),[.654,.650,.081,.064],"accent")
        text("caption",[.651,.737,.235,.145],.032,"light")
    elif name=="specs":
        grad([0,0,1,1],"deep","ink","diagonal")
        text("eyebrow",[.075,.078,.85,.055],.027,"light" if style=="apple" else "accent",True,tracking=.065)
        text("headline",[.075,.152,.85,.136],.073,"light")
        shape([.065,.282,.87,.379],"wash",(.14,.14,.14,.14))
        image("product",[.13,.292,.74,.354],shadow=True)
        shape([.065,.688,.87,.242],"panel",(.12,.12,.12,.12))
        for i,u in enumerate([.713,.764,.815,.866],1):
            key=f"fact{i}"
            if key not in slots:continue
            if i>1:rule(.109,u-.012,.78,"wash")
            if f"label{i}" in slots:
                text(f"label{i}",[.112,u,.415,.04],.027,"muted",False)
                text(key,[.535,u,.353,.046],.032,"ink",True)
            else:
                icon(("grid","pen","layers","check")[i-1],[.11,u,.05,.039],"muted")
                text(key,[.187,u,.714,.046],.032)
    elif name=="scenario":
        image("context",[0,0,1,1],"cover")
        shape([.064,.065,.87,.236],"paper",(.13,.13,.13,.13))
        text("eyebrow",[.096,.095,.78,.052],.027,"muted",True,tracking=.065)
        text("headline",[.096,.155,.78,.135],.071)
        pill("caption",[.067,.838,.82,.096],"panel","ink",.034)
    elif name=="kit":
        grad([0,0,1,1],"paper","wash","diagonal")
        smallhead()
        text("headline",[.075,.154,.85,.12],.076)
        count=sum(f"item{i}" in slots for i in range(1,5))
        start=.891-(count-1)*.052
        shape([.07,.279,.86,start-.31],"panel",(.17,.17,.17,.17))
        image("flatlay",[.105,.303,.79,start-.373],shadow=True)
        for row,i in enumerate(j for j in range(1,5) if f"item{j}" in slots):
            u=start+row*.052
            if f"item{i}" not in slots:continue
            shape([.073,u,.855,.047],"deep" if i==1 else "panel",(.25,.25,.25,.25))
            icon("check",[.098,u+.008,.049,.033],"accent" if i==1 else "muted")
            text(f"item{i}",[.165,u+.008,.715,.037],.028,"light" if i==1 else "ink")
    return L
