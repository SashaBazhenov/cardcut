"""A compact handoff. The calling model owns strategy and image generation."""
from .art import STYLES
from .engine import require

def create_direction(market,category,product,brand_source=None):
    require(all(isinstance(v,str) and v.strip() for v in (market,category,product)),"Set the marketplace, category, and product.")
    if market=="ozon-fresh":
        tasks=[{"id":"approved_photo","kind":"photo","prompt":"Use the approved product photo. Do not generate a replacement for publication.","file":"assets/product.jpg"}]
    else:
        tasks=[
          {"id":"plate","kind":"background","file":"assets/plate.jpg","prompt":f"Make a quiet, plausible background for {product}. Keep the product area and type area free. No products, marks or lettering."},
          {"id":"hero","kind":"product","file":"assets/product.png","prompt":f"Use the approved image of {product}. Preserve shape, color, markings and visible parts. Make a clean isolated product view. Leave transparent space around the object."},
          {"id":"detail","kind":"proof","file":"assets/detail.jpg","prompt":"Show one verified feature at a useful scale. Keep the product design unchanged. Do not invent a result or measurement."},
          {"id":"context","kind":"scene","file":"assets/context.jpg","prompt":f"Put {product} in a plausible place of use. Keep the product sharp and distinct from the background. Match perspective and contact shadow. Reserve a quiet area for text. Do not imply props come in the box."},
        ]
    return {
        "market":market,"category":category,"product":product,
        "brand_source":brand_source,
        "brand_policy":"Use a confirmed client brand guide. Otherwise define an original palette, type scale and icon weight. Do not borrow brand marks.",
        "layouts":["cover"] if market=="ozon-fresh" else ["cover","benefit","specs","scenario","kit"],
        "presets":list(STYLES),
        "density":{"cover_facts":1,"benefit_facts":1,"spec_values":[2,4],"scenario_facts":1,"kit_rows":[1,4]},
        "gaps":"List facts without evidence. Do not render them.",
        "image_tasks":tasks,"review":["Check product identity.","Check product separation and lighting.","Check badge areas.","Check every fact.","Review 240 px previews."],
        "published_assets_require_manual_review":True,
    }
