"""Object-led editorial layouts. The marketplace owns all prices and interface chrome."""
from pathlib import Path
from PIL import ImageColor
from .engine import ProjectError, profile, require, text_tile
from .components import GRID, TYPE_GAP, MODULE_GAP, badge, glyph, luminosity as luminance, readable, surface
from .vector import ICONS

GAP = TYPE_GAP
TEXT_ONLY = {"store_copy", "store_table", "store_compare", "store_choice_stack", "store_feature_notes"}
COMMON = ["caption", "kicker"]


def recipe(required, use, *, cover=False, extra=()):
    return {"roles": ["cover", "detail"] if cover else ["detail"],
            "required": ["headline", *required], "optional": COMMON + list(extra), "use": use}


STORE = {
    "store_showcase": recipe(["product"], "Identify the full SKU on a neutral field. Use real marks only.",
                             cover=True, extra=["swatches", "placement", "features", "brand"]),
    "store_tone": recipe(["product"], "Let one complete object bridge two color planes.", cover=True),
    "store_macro": recipe(["macro"], "Show an edge-to-edge photograph of one detail."),
    "store_split": recipe(["product","texture1","texture2"], "Show the object and two distinct material samples."),
    "store_pattern": recipe(["product","texture1"], "Frame one product with cropped repeat texture, not cloned units."),
    "store_lifestyle": recipe(["scene"], "Use a full scene for context, with copy over a protected dark field.", extra=["product"]),
    "store_hero_crop": recipe(["product"], "Show one intentional, edge-led crop of an already identified product."),
    "store_feature_demo": recipe(["demo"], "Show visible evidence of a function; do not use an unrelated product shot."),
    "store_pairing": recipe(["product","companion","note"], "Show a relationship. State inclusion or compatibility precisely."),
    "store_feature_gallery": recipe(["items"], "Show three to six distinct evidenced views or features."),
    "store_customization": recipe(["product","options"], "Present verified finishes with a common image baseline.", extra=["primary_label"]),
    "store_lineup": recipe(["options"], "Compare two to six full variants on a shared visual scale."),
    "store_choice_stack": recipe(["choices"], "Explain two to four actual configurations in aligned option rows.", extra=["note"]),
    "store_copy": recipe(["sections"], "Explain a point with typography and no product image."),
    "store_table": recipe(["rows"], "Present a compact key/value specification table without a photograph.", extra=["note"]),
    "store_compare": recipe(["columns","rows"], "Compare two or three variants on the same verified specifications.", extra=["note"]),
    "store_photo_table": recipe(["scene","rows"], "Place a legible specification sheet over a context photo."),
    "store_icon_list": recipe(["product","features"], "Pair a product with original icons and verified feature rows."),
    "store_material_story": recipe(["product","macro","detail_title","detail_body"],
                                    "Connect a real material close-up to the full SKU.", extra=["icon"]),
    "store_feature_notes": recipe(["sections"], "Explain verified features as an icon, title and short text per group."),
    "store_illustrated": recipe(["product","illustration"], "Use an approved diagram alongside a recognizable product."),
}
COLORS = dict(paper="#F8F8F7", wash="#CED9F0", deep="#96AFDB", ink="#18222E",
              muted="#4A5A6B", light="#F8FAFD", accent="#BF4630", panel="#FFFFFF")
IMG_KEYS={"src","trim","cutout","adjust","focus","crop"}


legible = readable


def copy_value(v, key, cap):
    require(isinstance(v,dict) and set(v)=={"value","evidence"} and
            all(isinstance(t,str) and t.strip() for t in v.values()),f"Set text and evidence for {key}.")
    require(len(v["value"])<=cap,f"Keep {key} at or below {cap} characters.")
    return v


def image_spec(v):
    if isinstance(v,str):
        v={"src":v}
    require(isinstance(v,dict) and "src" in v and isinstance(v["src"],str) and v["src"].strip()
            and set(v)<=IMG_KEYS,"Use an image path or local image object.")
    return dict(v)


def objects(entries,key,min_n,max_n):
    require(isinstance(entries,list) and min_n<=len(entries)<=max_n,f"Supply {min_n} to {max_n} verified {key}.")
    seen=set()
    for v in entries:
        require(isinstance(v,dict) and set(v)=={"image","label"},f"Set one image and evidenced label per {key} entry.")
        spec=image_spec(v["image"]); label=copy_value(v["label"],key,24)
        identity=(spec["src"],repr(spec.get("crop")))
        require(identity not in seen,f"Use distinct images or distinct source crops for {key}.")
        seen.add(identity)
    require(len({v["label"]["value"].strip().casefold() for v in entries})==len(entries),f"Use distinct labels for {key}.")
    return entries


def build_store(project,slide,palette):
    require(project.get("market")!="ozon-fresh","Use the plain-photo profile for Ozon Fresh.")
    name=slide["template"]; cfg=STORE[name]; slots=slide.get("slots")
    apple=project.get("style")=="apple"
    cover=slide.get("role")=="cover"
    require(slide.get("role") in cfg["roles"],f"Use {name} for: {', '.join(cfg['roles'])}.")
    require("layers" not in slide,"Use a template or manual layers, not both.")
    require(isinstance(slots,dict) and set(cfg["required"])<=set(slots)<=set(cfg["required"]+cfg["optional"]),f"Check the slots for {name}.")
    if apple and name in {"store_macro","store_material_story","store_hero_crop"}:
        key="product" if name=="store_hero_crop" else "macro"
        crop=image_spec(slots[key]).get("crop")
        require(isinstance(crop,list) and len(crop)==4 and all(type(v) in (int,float) for v in crop),
                f"Use an explicit normalized crop for the Apple macro view in {name}.")
        require(all(.625<=crop[i]<=.834 for i in (2,3)),
                "Use a 62.5–83.3% source crop window, equivalent to 120–160% macro scale.")
    reason=slide.get("reason")
    require(isinstance(reason,str) and reason.strip(),"Explain why you selected the layout.")
    c=COLORS|palette
    layers=[]
    # Measure at final raster size so line breaks and reserved stages agree.
    export=project.get("export",{})
    require(isinstance(export,dict),"Set export to an object.")
    rules=profile(project.get("market"))
    width,height=export.get("width",rules["width"]),export.get("height",rules["height"])
    require(type(width) is int and type(height) is int and 200<=width<=4320 and 200<=height<=5760,
            "Use the allowed marketplace export dimensions.")
    def rect(b,col):
        layers.append(dict(type="rect",box=b,fill=c.get(col,col)))
    def panel(b,col,radius=.095,stroke=None):
        layers.append(surface(b,c.get(col,col),radius=radius,stroke=c.get(stroke,stroke)))
    def pic(v,b,fit="contain",*,silhouette=False,hero=False,radius=0,anchor="center"):
        v=image_spec(v)
        if silhouette:
            v.setdefault("trim",True)
            if v["trim"]: v["trim_alpha"]=16
            if cover: require("crop" not in v,"Keep the complete product on a cover. Use a crop on a detail slide.")
        if hero and "crop" in v: v["crop_after_trim"]=True
        grounding={}
        if apple and silhouette and fit=="contain":
            if anchor=="center": anchor="bottom"
            grounding["shadow"]={"type":"contact","opacity":.24}
        layers.append(dict(type="image",box=b,fit=fit,clip_radius=radius,anchor=anchor,**grounding,**v))
    def asset(k,b,*args,**kw):
        pic(slots[k],b,*args,**kw)
    def make_text(v,box,size,fg,bg,bold=False,**extra):
        role=extra.get("layout_role")
        if apple:
            if role=="eyebrow":
                size=.018
            elif extra.get("text_id")=="store-headline":
                size=max(.042,min(size,.052))
            elif size<.042:
                size=.024 if bold and size>=.034 else .022
        typography=dict(tracking=-.013 if bold else 0,line_spacing=.10,font_family="inter")
        typography.update(extra)
        return dict(type="text",box=box,size=size,color=legible(c.get(fg,fg),c.get(bg,bg)),bold=bold,**v,**typography)
    def label(v,b,size,fg,bg,bold=False,**kwargs):
        layers.append(make_text(v,b,size,fg,bg,bold,**kwargs))
    def centered(v,b,size,fg,bg,bold=True,**data):
        label(v,b,size,fg,bg,bold,align="center",valign="center",**data)
    def grid_cell(start,count,y,h):
        x,w=GRID.span(start,count)
        return [x,y,w,h]
    def rule(x,y,w,bg="panel"):
        # A divider is not a content container. Apple role uses the specified hairline token.
        layers.append(dict(type="rect",box=[x,y,w,.0015 if apple else .00145],
                           fill="#D2D2D7" if apple else legible(c["muted"],c[bg]),opacity=1 if apple else .22))
    def icon(name,center,size,fg,bg):
        require(isinstance(name,str) and name in ICONS,"Choose a supported Cardmaster icon.")
        layers.append(glyph(name,center,size,width/height,legible(c[fg],c[bg])))
    def measure(layer):
        _,_,w,h=layer["box"]
        tile,_=text_tile(layer,round(width*w),round(height*h),height,Path("."),"#fff")
        ink=tile.getchannel("A").getbbox()
        return (ink[3]-ink[1])/height if ink else 0
    def header(y,bg,*,size=.063,width=GRID.width,x=GRID.inset,add=True,inverse=False):
        here=y; group=[]
        main="light" if inverse else "ink"
        second="light" if inverse else "muted"
        if "kicker" in slots:
            tag_copy=copy_value(slots["kicker"],"kicker",26)
            if apple:
                require(len(tag_copy["value"].split())<=2 and tag_copy["value"]==tag_copy["value"].upper(),
                        "Use an uppercase eyebrow of one or two words for the Apple role.")
            tag=make_text(tag_copy,[x,here,width,.039],.018 if apple else .026,second,bg,True,
                          tracking=.08 if apple else -.013,layout_role="eyebrow")
            group.append(tag); here+=measure(tag)+.019
        headline=copy_value(slots["headline"],"headline",48)
        if apple:
            require(len(headline["value"].split())<=4,"Keep the Apple hero headline to four words or fewer.")
        head=make_text(headline,[x,here,width,.18],size,main,bg,
                       True,text_id="store-headline")
        group.append(head); here+=measure(head)
        if "caption" in slots:
            here+=GAP
            cap=make_text(copy_value(slots["caption"],"caption",78),[x,here,width,.095],.032,second,bg,
                          flow=dict(after="store-headline",gap=GAP,limit=.94))
            group.append(cap); here+=measure(cap)
        # A drawn box should not reserve empty rows below the actual copy. Leave
        # a very small rasterization tolerance when the profile scales the canvas.
        for layer in group:
            layer["box"][3]=min(layer["box"][3],measure(layer)+.004)
        if add: layers.extend(group)
        return here
    def head_stage(bg,*,inverse=False,size=.063):
        y=.167 if cover and project.get("market")=="ozon" else .071
        end=header(y,bg,size=size,inverse=inverse)
        return round(end+.043,5)
    def variants(y):
        raw=slots.get("swatches",[])
        require(isinstance(raw,list) and (not raw or 2<=len(raw)<=5),"Use two to five verified variations or omit swatches.")
        seen=set(); names=set()
        for (x,_,w,_),v in zip(GRID.row(len(raw),y,.052) if raw else [],raw):
            require(isinstance(v,dict) and set(v)=={"hex","label","evidence"},
                    "Confirm each swatch with a name and a source. Use a variant lineup for long color names.")
            name=copy_value({"value":v["label"],"evidence":v["evidence"]},"swatch label",10)
            key=name["value"].casefold().strip()
            require(key not in names,"Name each swatch distinctly."); names.add(key)
            col=v["hex"]; require(isinstance(col,str) and len(col)==7 and col.startswith("#"),"Use #RRGGBB for swatches.")
            try: ImageColor.getrgb(col)
            except ValueError: raise ProjectError("Use #RRGGBB for swatches.") from None
            require(col.lower() not in seen,"Use distinct verified swatches."); seen.add(col.lower())
            dx=.026; dh=dx*width/height
            layers.append(dict(type="shape",shape="ellipse",box=[x+w/2-dx/2,y,dx,dh],
                               fill=col,stroke=legible(c["muted"],c["panel"]),stroke_width=.040))
            centered(name,[x,y+dh+.004,w,.0265],.023,"ink","panel")
    if name=="store_showcase":
        rect([0,0,1,1],"panel"); place=slots.get("placement","bottom")
        require(place in ("bottom","top"),"Set placement to bottom or top.")
        facts=slots.get("features",[])
        if "features" in slots:
            require(isinstance(facts,list) and 2<=len(facts)<=3,"Use two or three verified cover features.")
            for v in facts: copy_value(v,"feature",22)
            require(len({v["value"].strip().casefold() for v in facts})==len(facts),"Use distinct cover features.")
        top=.048
        if "brand" in slots:
            brand=slots["brand"]
            require(isinstance(brand,dict) and set(brand)=={"src","evidence","authorization"} and
                    all(isinstance(brand[k],str) and brand[k].strip() for k in ("src","evidence")) and
                    brand["authorization"] is True,"Use an approved logo file, source and authorization: true.")
            top=.16 if cover and project.get("market")=="ozon" else .059
            pic(brand["src"],[.07,top,.21,.055]); top+=.082
        bottom=.84 if facts else .935
        usable_bottom=bottom-(.06 if slots.get("swatches") else 0)
        depth=header(.0,"panel",size=.052,add=False)
        if place=="bottom":
            y=bottom-depth
            end=header(y,"panel",size=.052)
            field_end=y-.026
            if slots.get("swatches"): field_end-=.045; variants(field_end+.012)
            asset("product",[.055,top,.89,field_end-top],silhouette=True)
        else:
            start=max(top,.164 if cover and project.get("market")=="ozon" else .07)
            end=header(start,"panel",size=.057)
            asset("product",[.045,end+.022,.91,usable_bottom-end-.022],silhouette=True)
            if slots.get("swatches"): variants(usable_bottom+.009)
        if facts:
            for b,v in zip(GRID.row(len(facts),.867,.067),facts):
                layers.extend(badge(v,b,c["wash"],c["ink"],size=.022 if apple else (.024 if len(facts)==2 else .026)))
    elif name=="store_tone":
        rect([0,0,1,1],"wash"); stage=head_stage("wash",size=.067)
        seam=stage+(1-stage)*.59; rect([0,seam,1,1-seam],"deep")
        asset("product",[.048,stage,.904,.966-stage],silhouette=True)
    elif name=="store_macro":
        rect([0,0,1,1],"paper"); stage=head_stage("paper")
        asset("macro",[0,stage,1,1-stage],"cover")
    elif name=="store_split":
        rect([0,0,1,1],"wash"); stage=head_stage("wash")
        h=1-stage
        rect([0,stage,.635,h],"panel")
        asset("product",[.034,stage+.035,.568,h-.07],silhouette=True)
        asset("texture1",[.635,stage,.365,h*.42],"cover")
        asset("texture2",[.635,stage+h*.42,.365,h*.58],"cover")
    elif name=="store_pattern":
        rect([0,0,1,1],"deep"); stage=head_stage("deep",inverse=True)
        # Repeat the material in a narrow spine; keep the true product silhouette on a quiet plane.
        rect([0,stage,1,1-stage],"wash")
        for i in range(3):
            asset("texture1",[0,stage+i*(1-stage)/3,.30,(1-stage)/3],"cover")
        asset("product",[.244,stage+.02,.715,.96-stage],silhouette=True)
    elif name=="store_lifestyle":
        asset("scene",[0,0,1,1],"cover")
        # Even over a white source pixel this top zone is at most #4A4A4A.
        # Fade the scrim below the last line of type, instead of boxing the copy.
        c["light"]="#FFFFFF"
        end=header(.07,"#4A4A4A",inverse=True,add=False)+.017
        layers.append(dict(type="rect",box=[0,0,1,end],fill="#000000",opacity=.71))
        layers.append(dict(type="gradient",box=[0,end,1,.185],
                           gradient={"from":"#000000B5","to":"transparent","direction":"vertical"}))
        if "product" in slots:
            y=max(.335,end+.019)
            asset("product",[.435,y,.49,.875-y],silhouette=True)
        header(.07,"#4A4A4A",inverse=True)
    elif name=="store_hero_crop":
        rect([0,0,1,1],"paper"); stage=head_stage("paper",size=.07)
        asset("product",[0,stage,1,1-stage],"cover",silhouette=True,hero=True)
    elif name=="store_feature_demo":
        rect([0,0,1,1],"paper"); stage=head_stage("paper")
        asset("demo",[.07,stage,.86,.923-stage],"cover",radius=.065)
    elif name=="store_pairing":
        rect([0,0,1,1],"panel"); stage=head_stage("panel")
        h=.818-stage
        asset("product",[.055,stage+.24*h,.382,h*.74],silhouette=True)
        asset("companion",[.455,stage,.51,h],silhouette=True)
        rule(.07,.846,.86)
        label(copy_value(slots["note"],"note",78),[.07,.866,.86,.068],.030,"muted","panel")
    elif name=="store_feature_gallery":
        entries=objects(slots["items"],"items",3,6)
        rect([0,0,1,1],"ink")
        stage=head_stage("ink",inverse=True)
        n=len(entries); bottom=.935
        if n==3:
            # One context view; two evidence close-ups. Captions hold the same
            # center axis as their own photo, not the edge of a larger image box.
            first=(bottom-stage)*.51
            boxes=[grid_cell(0,12,stage,first),
                   *GRID.row(2,stage+first+MODULE_GAP,bottom-stage-first-MODULE_GAP)]
        else:
            cols=2 if n==4 else 3
            h=(bottom-stage-MODULE_GAP)/2
            boxes=[]
            for idx in (0,1):
                row=GRID.row(cols,stage+idx*(h+MODULE_GAP),h)
                count=min(cols,n-idx*cols)
                shift=(1-count/cols)*.5*(GRID.width+GRID.gutter)
                boxes.extend([[x+shift,y,w,ht] for x,y,w,ht in row[:count]])
        for (x,y,w,h),v in zip(boxes,entries):
            ph=h-.061
            panel([x,y,w,ph],"deep",.085)
            pic(v["image"],[x,y,w,ph],"cover",radius=.085)
            centered(v["label"],[x,y+ph+.006,w,.05],.030 if len(entries)<=4 else .027,
                     "light","ink",layout_role="gallery_caption")
    elif name in ("store_customization","store_lineup"):
        options=objects(slots["options"],"options",2,4 if name=="store_customization" else 6)
        rect([0,0,1,1],"wash")
        stage=head_stage("wash")
        if name=="store_customization":
            lead=image_spec(slots["product"])
            primary=slots.get("primary_label")
            if primary is not None:
                options=objects([{"image":lead,"label":copy_value(primary,"primary label",24)},*options],"options",3,5)
            else:
                # Older files may already list the hero among options.
                if not any(image_spec(v["image"])==lead for v in options):
                    options=[{"image":lead,"label":None},*options]
        count=len(options)
        bottom=.928
        max_cols=3
        nrows=(count+max_cols-1)//max_cols
        rowsizes=(count,) if nrows==1 else ((count+1)//2,count//2)
        rowh=min(.55,(bottom-stage-MODULE_GAP*(nrows-1))/nrows)
        start=stage+max(0,(bottom-stage-rowh*nrows-MODULE_GAP*(nrows-1))*.43)
        offset=0
        for r,n in enumerate(rowsizes):
            y=start+r*(rowh+MODULE_GAP)
            # Full-width photo family when there is one row; a centered
            # shortened row below, without upscaling its individual products.
            boxes=GRID.row(max(rowsizes),y,rowh)
            shift=(max(rowsizes)-n)*(boxes[0][2]+GRID.gutter)/2
            for (x,y,w,h),v in zip(boxes[:n],options[offset:offset+n]):
                x+=shift
                panel([x,y,w,h],"panel",.10)
                foot=.078 if nrows==1 else .065
                pic(v["image"],[x+.023,y+.032,w-.046,h-foot-.060],"contain",silhouette=True,anchor="bottom")
                rule(x+.029,y+h-foot,w-.058)
                if v["label"] is not None:
                    centered(v["label"],[x+.012,y+h-foot,w-.024,foot],.026,"ink","panel")
            offset+=n
    elif name in ("store_copy","store_choice_stack"):
        is_copy=name=="store_copy"; key="sections" if is_copy else "choices"
        entries=slots[key]
        require(isinstance(entries,list) and 2<=len(entries)<=4,f"Use two to four {key}.")
        rect([0,0,1,1],"paper")
        start=head_stage("paper",size=.071)
        bottom=.865 if "note" in slots else .923
        gap=MODULE_GAP; h=(bottom-start-(len(entries)-1)*gap)/len(entries)
        seen=set()
        for b,v in zip((grid_cell(0,12,start+i*(h+gap),h) for i in range(len(entries))),entries):
            require(isinstance(v,dict) and {"title","body"}<=set(v)<=({"title","body"} if is_copy else {"title","body","tag"}),"Give each entry a title and body. Only choices support a tag.")
            title=copy_value(v["title"],"row title",28); body=copy_value(v["body"],"row description",92)
            key=title["value"].strip().casefold()
            require(key not in seen,"Use distinct row titles."); seen.add(key)
            x,y,w,h=b; tag=v.get("tag"); inner=w-.072
            if not is_copy:
                panel(b,"panel",radius=.03 if apple else .14,stroke="wash")
            elif y>start+.001:
                rule(x,y-.012,w,"paper")
            bg="paper" if is_copy else "panel"
            tx=x if is_copy else x+.036
            copyw=(w if is_copy else inner)-(.205 if tag else 0)
            if tag:
                layers.extend(badge(copy_value(tag,"row tag",15),
                                    [x+w-.211,y+(h-.057)/2,.175,.057],c["wash"],c["ink"],size=.022 if apple else .025))
            t=make_text(title,[tx,0,copyw,.064],.040,"ink",bg,True)
            d=make_text(body,[tx,0,copyw,.095],.030,"muted",bg)
            th,dh=measure(t),measure(d); gap_copy=.014
            require(th+dh+gap_copy<=h-.026,"Shorten the row copy to fit the grid.")
            ty=y+(h-th-dh-gap_copy)/2
            t["box"][1]=ty; t["box"][3]=th+.004
            d["box"][1]=ty+th+gap_copy; d["box"][3]=dh+.004
            layers.extend((t,d))
        if "note" in slots:
            label(copy_value(slots["note"],"option note",92),[.07,.889,.86,.049],.026,"muted","paper")
    elif name in ("store_table","store_compare","store_photo_table"):
        photo=name=="store_photo_table"; matrix=name=="store_compare"; rows=slots["rows"]
        require(isinstance(rows,list) and 2<=len(rows)<=5,"Use two to five specification rows.")
        columns=slots.get("columns",[])
        if matrix:
            require(isinstance(columns,list) and 2<=len(columns)<=3,"Set two or three comparison columns.")
            columns=[copy_value(v,"column header",19) for v in columns]
            require(len({v["value"].strip().casefold() for v in columns})==len(columns),"Use distinct column headings.")
        if photo:
            asset("scene",[0,0,1,1],"cover")
            end=header(.07,"#494949",inverse=True,add=False)+.025
            layers.append(dict(type="rect",box=[0,0,1,end],fill="#000000",opacity=.72))
            layers.append(dict(type="gradient",box=[0,end,1,.18],
                               gradient={"from":"#000000B8","to":"transparent","direction":"vertical"}))
            header(.07,"#494949",inverse=True)
            height_table=.073*len(rows)+.058
            stage=max(end+.06,.936-height_table)
            require(stage+height_table<=.943,"Shorten the headline or use fewer photo table rows.")
        else:
            rect([0,0,1,1],"paper")
            stage=head_stage("paper",size=.069)
            end_limit=.86 if "note" in slots else .923
            height_table=end_limit-stage
        tx,tw=GRID.span(0,12)
        panel([tx,stage,tw,height_table],"panel",.03 if apple else .048)
        left=tx+.034; inner=tw-.068
        body_start=stage+.030; body_end=stage+height_table-.030
        keyw=inner*(.32 if matrix else .48)
        if matrix:
            headh=.073
            vw=(inner-keyw)/len(columns)
            for j,v in enumerate(columns):
                centered(v,[left+keyw+j*vw+.006,body_start,vw-.012,headh],.029,"ink","panel")
            body_start+=headh
        prev=set()
        h=(body_end-body_start)/len(rows)
        for i,v in enumerate(rows):
            keys={"label","values"} if matrix else {"label","value"}
            require(isinstance(v,dict) and set(v)==keys,"Set a label and verified values for each row.")
            y=body_start+i*h
            if i or matrix: rule(left,y,inner)
            key=copy_value(v["label"],"row label",28)
            word=key["value"].casefold().strip()
            require(word not in prev,"Do not repeat a specification row."); prev.add(word)
            label(key,[left,y+.007,keyw-.016,h-.014],.025 if matrix else .030,"muted","panel",False,valign="center")
            if matrix:
                values=v["values"]
                require(isinstance(values,list) and len(values)==len(columns),"Match table cell count to column count.")
                for j,value in enumerate(values):
                    centered(copy_value(value,"comparison value",24),
                             [left+keyw+j*vw+.006,y+.007,vw-.012,h-.014],.028,"ink","panel")
            else:
                label(copy_value(v["value"],"specification value",36),
                      [left+keyw+.008,y+.007,inner-keyw-.008,h-.014],.030,"ink","panel",True,
                      align="right",valign="center")
        if "note" in slots:
            label(copy_value(slots["note"],"table note",92),[.07,.893,.86,.042],.026,"muted","paper")
    elif name=="store_icon_list":
        entries=slots["features"]
        require(isinstance(entries,list) and 2<=len(entries)<=5,"Use two to five illustrated feature rows.")
        rect([0,0,1,1],"panel")
        start=head_stage("panel")
        stage_end=.52 if len(entries)>=4 else .56
        require(start+.06<stage_end,"Shorten the header to leave space for the product.")
        panel([.07,start,.86,stage_end-start],"paper",.09)
        asset("product",[.108,start+.023,.784,stage_end-start-.046],silhouette=True)
        stack=stage_end+.022
        row_h=(.927-stack)/len(entries)
        seen=set()
        for i,v in enumerate(entries):
            require(isinstance(v,dict) and set(v)=={"icon","label"},"Set an icon and one verified label per row.")
            text=copy_value(v["label"],"feature label",54)
            key=text["value"].casefold().strip()
            require(key not in seen,"Use distinct features."); seen.add(key)
            y=stack+i*row_h
            if i: rule(.07,y,.86)
            icon(v["icon"],(.116,y+row_h/2),.036,"ink","panel")
            label(text,[.176,y+.009,.754,row_h-.018],.030,"ink","panel",True,valign="center")
    elif name=="store_material_story":
        rect([0,0,1,1],"paper")
        stage=head_stage("paper")
        field=grid_cell(0,12,stage,.927-stage)
        x,y,w,h=field
        mediah=h*.66
        # Outer radius and inset share pixel units so the photo follows the frame.
        pad=.013*height
        innerx=pad/width
        innerw=w-2*innerx
        radius=.047*width
        panel(field,"panel",radius=radius/min(w*width,h*height))
        photo=[x+innerx,y+pad/height,innerw,mediah]
        inner_radius=max(0,radius-pad)/min(innerw*width,mediah*height)
        require(image_spec(slots["product"])!=image_spec(slots["macro"]),
                "Use a distinct real material view or source crop.")
        asset("macro",photo,"cover",radius=inner_radius)
        lower=y+mediah+pad/height+.026
        remain=y+h-lower-.027
        inner=x+.034
        productw=.235
        tex=inner+productw+.042
        capw=x+w-.039-tex
        asset("product",[inner,lower,productw,remain],silhouette=True)
        start=lower
        if "icon" in slots:
            icon(slots["icon"],(tex+.024,start+.018),.034,"ink","panel")
            start+=.048
        title=make_text(copy_value(slots["detail_title"],"detail title",32),[tex,start,capw,.077],
                        .036,"ink","panel",True)
        th=measure(title)
        body=make_text(copy_value(slots["detail_body"],"detail body",85),
                       [tex,start+th+.016,capw,.089],.029,"muted","panel")
        bh=measure(body)
        require(start+th+.016+bh<=lower+remain,"Shorten the material note or header.")
        title["box"][3]=th+.004
        body["box"][3]=bh+.004
        layers.extend([title,body])
    elif name=="store_feature_notes":
        entries=slots["sections"]
        require(isinstance(entries,list) and 2<=len(entries)<=4,"Use two to four icon and text groups.")
        rect([0,0,1,1],"paper")
        stage=head_stage("paper",size=.073)
        gap=MODULE_GAP
        h=(.925-stage-gap*(len(entries)-1))/len(entries)
        require(h>=.13,"Shorten the page header or use fewer sections.")
        seen=set()
        for i,v in enumerate(entries):
            require(isinstance(v,dict) and set(v)=={"icon","title","body"},"Give each group an icon, title and evidence-based body.")
            title=copy_value(v["title"],"feature title",30)
            key=title["value"].strip().casefold()
            require(key not in seen,"Use distinct feature titles."); seen.add(key)
            x,y,w,_=grid_cell(0,12,stage+i*(h+gap),h)
            panel([x,y,w,h],"panel",.13)
            tx=x+.144
            tw=w-.185
            t=make_text(title,[tx,0,tw,.063],.036,"ink","panel",True)
            b=make_text(copy_value(v["body"],"feature body",88),[tx,0,tw,.080],.029,"muted","panel")
            th,bh=measure(t),measure(b)
            inside_gap=.013
            require(th+bh+inside_gap<=h-.025,"Shorten the group copy or omit a group.")
            start=y+(h-th-bh-inside_gap)/2
            t["box"][1]=start;t["box"][3]=th+.004
            b["box"][1]=start+th+inside_gap;b["box"][3]=bh+.004
            icon(v["icon"],(x+.073,start+th/2),.041,"ink","panel")
            layers.extend([t,b])
    else:  # store_illustrated
        rect([0,0,1,1],"paper"); stage=head_stage("paper")
        asset("illustration",[.055,stage,.89,.57*(1-stage)],"contain")
        seam=stage+.62*(1-stage); rect([0,seam,1,1-seam],"wash")
        asset("product",[.07,seam+.012,.86,.97-seam],silhouette=True)
    return dict(role=slide["role"],template_id=name,template_reason=reason,background=c["paper"],layers=layers,layout_contract="store-v1",
                **({"design_role":"principal-apple-v1"} if apple else {}),
                **({"content_only":True} if name in TEXT_ONLY else {}))
