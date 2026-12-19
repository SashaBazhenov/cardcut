"""Advisory composition checks. Do not infer product facts from copy or art."""

import json
import re
from collections import Counter


def normalize(text):
    return " ".join(re.findall(r"\w+", text.casefold()))


def inspect_design(project, expanded):
    problems = []
    cards = []
    previous = None
    headlines = {}
    details = []

    def add(code, number, message):
        problems.append({"code": code, "slide": number, "message": message})

    for i, (brief, slide) in enumerate(zip(project["slides"], expanded["slides"]), 1):
        template = slide.get("template_id", "manual")
        texts = [l for l in slide["layers"] if l["type"] == "text"]
        assets = Counter(
            (l["src"], json.dumps(l.get("crop")), json.dumps(l.get("focus")))
            for l in slide["layers"] if l["type"] == "image"
        )
        # Repeating decoration must not count as independent evidence.
        fingerprint = (template, tuple(sorted(assets)))
        if slide["role"] != "cover" and assets:
            details.append(frozenset(assets))
        if previous == fingerprint and fingerprint[1]:
            add("adjacent_visual_repeat", i, "This slide repeats the preceding layout and view. Show different evidence or omit it.")
        previous = fingerprint
        headline = brief.get("slots", {}).get("headline") if isinstance(brief.get("slots"), dict) else None
        if isinstance(headline, dict) and isinstance(headline.get("value"), str):
            key = normalize(headline["value"])
            if key and key in headlines:
                add("repeated_headline", i, f"This headline repeats slide {headlines[key]}. Give each slide one distinct buyer question.")
            if key:
                headlines.setdefault(key, i)
        if any(count >= 4 for count in assets.values()):
            add("repeated_image_tile", i, "The same crop is tiled four or more times. Use repetition only if it explains the product.")
        if template in {"store_feature_demo", "store_hero_crop", "store_lifestyle"} and not assets:
            add("missing_visual_proof", i, "Add a relevant product asset before approving this slide.")
        cards.append({"index": i, "template": template, "image_views": len(assets), "text_layers": len(texts)})

    if len(details) >= 3:
        anchors = Counter(view for views in details for view in views)
        dominant = max(anchors.values())
        if dominant >= 3 and dominant * 4 >= 3 * len(details):
            add("pack_view_reused", None, "One source view appears on most detail slides. Add a different angle or scene, or shorten the pack.")
    return {
        "cards": cards,
        "findings": problems,
        "review_at_width_px": 240,
        "manual_checks": ["Verify SKU identity and facts.", "Check actual foreground contrast and crop.", "Inspect each card at 240 px.", "Check overlays and rules on the selected marketplace."],
        "manual_review_required": True,
    }
