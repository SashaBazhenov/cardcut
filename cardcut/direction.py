"""A compact handoff. The calling model owns strategy and image generation."""
from .art import STYLES
from .engine import require

def create_direction(market,category,product,brand_source=None):
    require(all(isinstance(v,str) and v.strip() for v in (market,category,product)),"Set the marketplace, category, and product.")
    if market=="ozon-fresh":
        tasks=[{"id":"approved_photo","kind":"photo","prompt":"Use the approved product photo. Do not generate a replacement for publication.","file":"assets/product.jpg"}]
    else:
        tasks=[
          {"id":"plate","kind":"background","file":"assets/plate.jpg","prompt":f"Create an empty premium studio setting for {product}. Derive the backdrop from the product materials at 5–10% saturation. Use soft directional daylight, a subtle rim light, and a real surface with gentle ambient occlusion. Reserve 35–40% quiet negative space for text. Do not paint in the product, marks, or text."},
          {"id":"hero","kind":"product","file":"assets/product.png","prompt":f"Select the approved Hero 3/4 View of {product} when available. Preserve shape, color, markings, and visible parts exactly. Remove only the background. Keep clean alpha edges. Ground the cutout with a soft directional contact shadow at composition time; never make it float."},
          {"id":"detail","kind":"proof","file":"assets/detail.jpg","prompt":"Create a Material Macro of one verified detail at 120–160% scale. Fill the frame with the real texture, machining, weave, or chamfer and let the edge bleed naturally. Use soft key light and subtle rim separation. Do not shrink the whole product or invent a result or measurement."},
          {"id":"context","kind":"scene","file":"assets/context.jpg","prompt":f"Place the approved view of {product} into a plausible Scale in Context scene. Match perspective, true scale, soft key light, rim separation, and a directional contact shadow. Keep the product sharp and distinct from the background. Preserve 35–40% quiet space and do not imply that props come in the box."},
        ]
    selection={
        "identify":["store_showcase","cover"],
        "place_or_use":["store_lifestyle","scenario"],
        "recognize_shape":["store_hero_crop","store_tone"],
        "prove_one_feature":["store_feature_demo","store_macro"],
        "show_compatibility":["store_pairing"],
        "compare_states":["store_feature_gallery"],
        "select_an_option":["store_customization","store_lineup","store_choice_stack"],
        "compare_variants":["store_compare","store_lineup"],
        "scan_specs":["store_table","store_photo_table"],
        "read_without_photo":["store_copy"],
        "scan_features":["store_feature_notes","store_icon_list"],
        "explain_visually":["store_illustrated"],
        "show_materials":["store_material_story","store_split","store_macro"],
        "show_package_contents":["kit"],
    }
    if market=="ozon-fresh":
        selection={"identify":["cover"]}
    layouts=list(dict.fromkeys([name for group in selection.values() for name in group]+([] if market=="ozon-fresh" else ["benefit","specs","store_pattern"])))
    return {
        "market":market,"category":category,"product":product,
        "role":{"id":"principal-apple-v1","default_style":"apple","template_family":"Store",
                "negative_space_min":.35,"macro_scale":[1.2,1.6],
                "typography":{"eyebrow":[.016,.018],"headline":[.042,.052],"micro_copy":[.020,.024]},
                "hairline":{"height":.0015,"color":"#D2D2D7"}},
        "audit_first":["Inspect lighting, camera angle, alpha edges, and background quality.","Match every image to the approved SKU and variant.","Recommend a template family only after the audit."],
        "shot_list":["Hero 3/4 View","Material Macro","Scale in Context","Lineup Comparison"],
        "curation_policy":"Curate the required views before layout. Generate only missing scenes. Preserve the exact approved product and never invent a finish, feature, accessory, or measurement.",
        "brand_source":brand_source,
        "brand_policy":"Use a confirmed client brand guide. Otherwise define an original palette, type scale and icon weight. Do not borrow brand marks.",
        "layouts":layouts,"select_by_question":selection,
        "presets":list(STYLES),
        "density":{"cover_facts":0 if market=="ozon-fresh" else [0,3],"benefit_facts":1,"spec_values":[2,4],"scenario_facts":1,"kit_rows":[1,4]},
        "sequence":["cover"] if market=="ozon-fresh" else ["identify","prove_one_feature","place_or_use","show_materials_or_package_if_supported"],
        "cover_policy":"Use the whole product. Add two or three short proven facts only if the selected profile and brief permit them. Omit unverified claims and marks.",
        "shot_policy":"Give each slide a different buyer question and specific evidence. Use an approved photo when it helps; use copy or tables for factual detail. If the next slide only repeats the same point, omit it. Never force a fixed slide count.",
        "gaps":"List facts without evidence. Do not render them.",
        "image_tasks":tasks,"review":["Check product identity.","Check key light, rim separation, alpha edges, and physical contact shadows.","Check that at least 35% of the composition remains quiet and unobstructed.","Check eyebrow, headline, and micro-copy hierarchy.","Check badge areas.","Check every fact.","Review 240 px previews."],
        "published_assets_require_manual_review":True,
    }
