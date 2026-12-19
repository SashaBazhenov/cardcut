"""Small, deterministic vector layer renderer and SVG exporter.

All coordinates are local to the layer and normalized to [0, 1]. Corner radii
and stroke width are fractions of the short side. SVG exports use a square
viewBox and contain only geometry, gradients and presentation attributes.
"""

import math

from PIL import Image, ImageChops, ImageColor, ImageDraw


VECTOR_TYPES = frozenset({"gradient", "shape", "path", "icon"})
ICONS = {
    "weave": (
        ("M", .21, .16), ("L", .21, .36), ("M", .21, .55), ("L", .21, .84),
        ("M", .50, .16), ("L", .50, .63), ("M", .50, .81), ("L", .50, .84),
        ("M", .79, .16), ("L", .79, .36), ("M", .79, .55), ("L", .79, .84),
        ("M", .13, .45), ("L", .40, .45), ("M", .60, .45), ("L", .87, .45),
        ("M", .13, .73), ("L", .14, .73), ("M", .30, .73), ("L", .70, .73),
        ("M", .86, .73), ("L", .87, .73),
    ),
    "shell": (
        ("M", .30, .19), ("L", .68, .19), ("Q", .82, .19, .82, .33),
        ("L", .82, .65), ("Q", .82, .81, .66, .81), ("L", .32, .81),
        ("Q", .18, .81, .18, .67), ("L", .18, .32), ("Q", .18, .19, .30, .19), ("Z",),
        ("M", .32, .30), ("L", .67, .30), ("Q", .71, .30, .71, .36),
        ("L", .71, .65),
    ),

    "wheel": (
        ("M", .50, .14), ("C", .70, .14, .86, .30, .86, .50),
        ("C", .86, .70, .70, .86, .50, .86), ("C", .30, .86, .14, .70, .14, .50),
        ("C", .14, .30, .30, .14, .50, .14), ("Z",),
        ("M", .50, .31), ("L", .50, .49),
    ),

    "check": (("M", .16, .53), ("L", .39, .75), ("L", .84, .25)),
    "grid": (
        ("M", .18, .18), ("L", .82, .18), ("L", .82, .82), ("L", .18, .82), ("Z",),
        ("M", .18, .50), ("L", .82, .50), ("M", .50, .18), ("L", .50, .82),
    ),
    "pen": (
        ("M", .18, .81), ("L", .23, .59), ("L", .65, .17),
        ("Q", .70, .12, .75, .17), ("L", .83, .25),
        ("Q", .88, .30, .83, .35), ("L", .41, .77), ("Z",),
        ("M", .56, .26), ("L", .74, .44), ("M", .23, .59), ("L", .41, .77),
    ),
    "layers": (
        ("M", .12, .38), ("L", .5, .16), ("L", .88, .38), ("L", .5, .60), ("Z",),
        ("M", .12, .54), ("L", .5, .76), ("L", .88, .54),
        ("M", .12, .69), ("L", .5, .90), ("L", .88, .69),
    ),
    "paper": (
        ("M", .27, .11), ("L", .62, .11), ("L", .79, .28), ("L", .79, .86),
        ("Q", .79, .9, .75, .9), ("L", .25, .9), ("Q", .21, .9, .21, .86),
        ("L", .21, .17), ("Q", .21, .11, .27, .11), ("Z",),
        ("M", .62, .11), ("L", .62, .29), ("L", .79, .29),
        ("M", .36, .48), ("L", .65, .48), ("M", .36, .65), ("L", .65, .65),
    ),
    "eraser": (
        ("M", .17, .61), ("L", .56, .21), ("Q", .62, .15, .68, .21),
        ("L", .83, .36), ("Q", .89, .42, .83, .48), ("L", .49, .82),
        ("L", .31, .82), ("L", .17, .68), ("Q", .13, .64, .17, .61), ("Z",),
        ("M", .36, .42), ("L", .64, .70), ("M", .49, .82), ("L", .85, .82),
    ),
    "spark": (
        ("M", .50, .12), ("Q", .53, .40, .85, .50), ("Q", .53, .56, .50, .88),
        ("Q", .45, .57, .15, .50), ("Q", .45, .44, .50, .12), ("Z",),
    ),
    "pin": (
        ("M", .50, .88), ("C", .45, .80, .20, .55, .20, .40),
        ("C", .20, .22, .33, .11, .50, .11), ("C", .67, .11, .80, .22, .80, .40),
        ("C", .80, .55, .55, .80, .50, .88), ("Z",),
        ("M", .62, .40), ("C", .62, .56, .38, .56, .38, .40),
        ("C", .38, .24, .62, .24, .62, .40), ("Z",),
    ),
    "ruler": (
        ("M", .12, .34), ("L", .88, .34), ("L", .88, .67), ("L", .12, .67), ("Z",),
        ("M", .30, .34), ("L", .30, .48), ("M", .50, .34), ("L", .50, .55),
        ("M", .70, .34), ("L", .70, .48),
    ),
    "box": (
        ("M", .14, .32), ("L", .50, .13), ("L", .86, .32), ("L", .86, .69),
        ("L", .50, .88), ("L", .14, .69), ("Z",), ("M", .14, .32), ("L", .50, .52),
        ("L", .86, .32), ("M", .50, .52), ("L", .50, .88),
    ),
    "bolt": (
        ("M", .55, .10), ("L", .21, .54), ("L", .45, .54), ("L", .39, .90),
        ("L", .79, .42), ("L", .53, .42), ("Z",),
    ),
    "shield": (
        ("M", .50, .12), ("Q", .67, .22, .80, .25), ("L", .79, .54),
        ("C", .76, .72, .66, .83, .50, .90), ("C", .34, .83, .24, .72, .21, .54),
        ("L", .20, .25), ("Q", .33, .22, .50, .12), ("Z",),
    ),
}


def _num(value, name, maximum=1):
    if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= maximum:
        raise ValueError(f"{name} must be a number between 0 and {maximum}")
    return float(value)


def _color(value, name):
    if value is None or value == "none":
        return None
    if value == "transparent":
        return (0, 0, 0, 0)
    if not isinstance(value, str) or len(value) > 64:
        raise ValueError(f"{name} must be a CSS color")
    try:
        return ImageColor.getcolor(value, "RGBA")
    except ValueError as e:
        raise ValueError(f"{name}: {e}") from None


def _gradient(value):
    if value is None:
        return None
    if not isinstance(value, dict):
        raise ValueError("gradient must be an object with from, to and direction")
    start = _color(value.get("from", value.get("start")), "gradient.from")
    end = _color(value.get("to", value.get("end")), "gradient.to")
    direction = value.get("direction", "vertical")
    if not isinstance(direction, str):
        raise ValueError("invalid gradient direction")
    direction = {
        "x": "horizontal", "y": "vertical", "left-right": "horizontal",
        "top-bottom": "vertical", "tl-br": "diagonal",
    }.get(direction, direction)
    if not start or not end or direction not in ("horizontal", "vertical", "diagonal"):
        raise ValueError("gradient requires two colors and horizontal, vertical or diagonal direction")
    return start, end, direction


def _commands(value):
    if not isinstance(value, (list, tuple)) or not 1 <= len(value) <= 256:
        raise ValueError("path commands must contain 1–256 commands")
    arity = {"M": 2, "L": 2, "Q": 4, "C": 6, "Z": 0}
    result = []
    has_move = False
    for row in value:
        if not isinstance(row, (list, tuple)) or not row or not isinstance(row[0], str):
            raise ValueError("invalid path command")
        name = row[0]
        if name not in arity or len(row) != 1 + arity[name]:
            raise ValueError(f"invalid path command: {name!r}")
        if name == "M":
            has_move = True
        if not has_move:
            raise ValueError("each path starts with M")
        result.append((name, *[_num(v, "path coordinate") for v in row[1:]]))
        if name == "Z":
            has_move = False
    return result


def _geometry(layer):
    kind = layer.get("type")
    fill = _color(layer.get("fill"), "fill")
    if kind == "icon":
        name = layer.get("name", layer.get("icon"))
        if not isinstance(name, str) or name not in ICONS:
            raise ValueError("unknown built-in icon")
        stroke = _color(layer.get("stroke", layer.get("color", "#141c2c")), "stroke")
        width = _num(layer.get("stroke_width", .064), "stroke_width", .5)
        return "path", _commands(ICONS[name]), fill, stroke, width, None
    stroke = _color(layer.get("stroke"), "stroke")
    width = _num(layer.get("stroke_width", .012), "stroke_width", .5)
    grad = _gradient(layer.get("gradient")) if kind != "gradient" else _gradient(layer.get("gradient", layer))
    if kind == "gradient":
        return "rect", [0.] * 4, fill, None, 0., grad
    if kind == "path":
        return "path", _commands(layer.get("commands", layer.get("path", layer.get("d")))), fill, stroke, width, grad
    if kind != "shape":
        raise ValueError("unknown vector layer type")
    shape = layer.get("shape", "rect")
    if shape in ("rect", "rounded_rect", "roundrect"):
        radii = layer.get("corners", layer.get("radius", 0))
        if isinstance(radii, dict):
            if not radii.keys() <= {"tl", "tr", "br", "bl"}:
                raise ValueError("corners may contain tl, tr, br, bl")
            radii = [radii.get(c, 0) for c in ("tl", "tr", "br", "bl")]
        if type(radii) in (float, int):
            radii = [radii] * 4
        if not isinstance(radii, (list, tuple)) or len(radii) != 4:
            raise ValueError("corners must contain four radii ordered tl, tr, br, bl")
        return "rect", [_num(r, "corner radius", .5) for r in radii], fill, stroke, width, grad
    if shape in ("ellipse", "circle"):
        return "ellipse", None, fill, stroke, width, grad
    if shape == "polygon":
        pts = layer.get("points")
        if not isinstance(pts, (list, tuple)) or not 3 <= len(pts) <= 256:
            raise ValueError("polygon must contain 3–256 points")
        commands = []
        for i, point in enumerate(pts):
            if not isinstance(point, (list, tuple)) or len(point) != 2:
                raise ValueError("polygon points must be coordinate pairs")
            commands.append(("M" if i == 0 else "L", *point))
        return "path", _commands(commands + [("Z",)]), fill, stroke, width, grad
    raise ValueError("shape must be rect, ellipse or polygon")


def _round_commands(x0, y0, x1, y1, radii):
    tl, tr, br, bl = radii
    return [
        ("M", x0 + tl, y0), ("L", x1 - tr, y0), ("Q", x1, y0, x1, y0 + tr),
        ("L", x1, y1 - br), ("Q", x1, y1, x1 - br, y1),
        ("L", x0 + bl, y1), ("Q", x0, y1, x0, y1 - bl),
        ("L", x0, y0 + tl), ("Q", x0, y0, x0 + tl, y0), ("Z",),
    ]


def _flatten(commands, w=1, h=1):
    contours = []
    points = []
    start = None
    for cmd, *args in commands:
        pts = [(args[i] * w, args[i + 1] * h) for i in range(0, len(args), 2)]
        if cmd == "M":
            if points:
                contours.append((points, False))
            start = pts[0]
            points = [start]
        elif cmd == "L":
            points.append(pts[0])
        elif cmd in ("Q", "C"):
            p = points[-1], *pts
            length = sum(math.dist(a, b) for a, b in zip(p, p[1:]))
            count = max(8, min(60, math.ceil(length / 10)))
            for i in range(1, count + 1):
                t = i / count
                u = 1 - t
                factors = (u*u, 2*u*t, t*t) if cmd == "Q" else (u**3, 3*u*u*t, 3*u*t*t, t**3)
                points.append(tuple(sum(v[d] * n for v, n in zip(p, factors)) for d in (0, 1)))
        else:
            points.append(start)
            contours.append((points, True))
            points = []
    if points:
        contours.append((points, False))
    return contours


def _ellipse_points(width, height, inset):
    rx, ry = max(0, (width - 1) / 2 - inset), max(0, (height - 1) / 2 - inset)
    cx, cy = (width - 1) / 2, (height - 1) / 2
    return [(cx + rx * math.cos(n * math.tau / 128), cy + ry * math.sin(n * math.tau / 128)) for n in range(129)]


def _raster_gradient(grad, size):
    start, end, direction = grad
    basis = Image.linear_gradient("L")
    if direction == "horizontal":
        basis = basis.transpose(Image.Transpose.ROTATE_90)
    if direction == "diagonal":
        a = basis.resize(size, Image.Resampling.BILINEAR)
        b = basis.transpose(Image.Transpose.ROTATE_90).resize(size, Image.Resampling.BILINEAR)
        basis = ImageChops.add(a, b, scale=2)
    else:
        basis = basis.resize(size, Image.Resampling.BILINEAR)
    return Image.merge("RGBA", tuple(basis.point([round(a + (b-a) * i/255) for i in range(256)]) for a, b in zip(start, end)))


def _color_mask(size, mask, color_or_grad, gradient=False):
    tile = _raster_gradient(color_or_grad, size) if gradient else Image.new("RGBA", size, color_or_grad)
    tile.putalpha(ImageChops.multiply(tile.getchannel("A"), mask))
    return tile


def render_vector(layer, w, h, canvas_width=None, root=None):
    """Return an antialiased RGBA tile. The caller composites it and sets opacity."""
    if not isinstance(layer, dict):
        raise ValueError("vector layer must be an object")
    if type(w) is not int or type(h) is not int or w < 1 or h < 1:
        raise ValueError("vector layer dimensions must be positive integers")
    kind, geometry, fill, stroke, stroke_width, grad = _geometry(layer)
    antialias = max(1, min(4, math.isqrt(7_000_000 // max(1, w * h))))
    width, height = w * antialias, h * antialias
    size = width, height
    short = min(size)
    line_width = max(1, round(stroke_width * short))
    if kind == "rect":
        inset = min(line_width / 2, max(0, (short - 1) / 2)) if stroke and stroke_width else 0
        box = (inset, inset, width - 1 - inset, height - 1 - inset)
        radii = [min(r * short, max(0, (short - 1) / 2 - inset)) for r in geometry]
        contours = _flatten(_round_commands(*box, radii))
    elif kind == "ellipse":
        contours = [(_ellipse_points(width, height, line_width / 2 if stroke and stroke_width else 0), True)]
    else:
        contours = _flatten(geometry, width - 1, height - 1)
    tile = Image.new("RGBA", size)
    if fill is not None or grad:
        mask = Image.new("1", size)
        for points, _ in contours:
            if len(points) >= 3:
                part = Image.new("1", size)
                ImageDraw.Draw(part).polygon(points, fill=1)
                mask = ImageChops.logical_xor(mask, part)
        tile.alpha_composite(_color_mask(size, mask.convert("L"), grad or fill, bool(grad)))
    if stroke and stroke_width:
        mask = Image.new("L", size)
        draw = ImageDraw.Draw(mask)
        for points, closed in contours:
            if len(points) < 2:
                continue
            draw.line(points, fill=255, width=line_width, joint="curve")
            cap = line_width / 2
            for x, y in points[:1] if closed else (points[0], points[-1]):
                draw.ellipse((x - cap, y - cap, x + cap, y + cap), fill=255)
        tile.alpha_composite(_color_mask(size, mask, stroke))
    return tile.resize((w, h), Image.Resampling.LANCZOS) if antialias > 1 else tile


def _hex(rgba):
    return "#%02x%02x%02x" % rgba[:3]


def _svg_path(commands):
    return " ".join(str(row[0]) + (" " + " ".join(f"{x:.4g}" for x in row[1:]) if len(row) > 1 else "") for row in commands)


def export_svg(layer):
    """Serialize a vector layer to standalone SVG, with no arbitrary XML input."""
    if not isinstance(layer, dict):
        raise ValueError("vector layer must be an object")
    shape, geometry, fill, stroke, width, gradient = _geometry(layer)
    opacity = _num(layer.get("opacity", 1), "opacity")
    style = [f'opacity="{opacity:.5g}"', 'fill-rule="evenodd"']
    defs = ""
    if gradient:
        start, end, direction = gradient
        x2, y2 = {"horizontal": (100, 0), "vertical": (0, 100), "diagonal": (100, 100)}[direction]
        stops = "".join(
            f'<stop offset="{i}" stop-color="{_hex(c)}" stop-opacity="{c[3]/255:.5g}"/>'
            for i, c in enumerate((start, end))
        )
        defs = f'<defs><linearGradient id="g" x1="0%" y1="0%" x2="{x2}%" y2="{y2}%">{stops}</linearGradient></defs>'
        style.append('fill="url(#g)"')
    elif fill:
        style += [f'fill="{_hex(fill)}"', f'fill-opacity="{fill[3]/255:.5g}"']
    else:
        style.append('fill="none"')
    if stroke and width:
        style += [f'stroke="{_hex(stroke)}"', f'stroke-opacity="{stroke[3]/255:.5g}"',
                  f'stroke-width="{width:.5g}"', 'stroke-linecap="round"', 'stroke-linejoin="round"']
    attrs = " ".join(style)
    inset = width / 2 if stroke and width else 0
    if shape == "ellipse":
        geom = f'<ellipse cx=".5" cy=".5" rx="{.5-inset:.5g}" ry="{.5-inset:.5g}" {attrs}/>'
    else:
        path = geometry
        if shape == "rect":
            path = _round_commands(inset, inset, 1-inset, 1-inset, [min(r, .5-inset) for r in geometry])
        geom = f'<path d="{_svg_path(path)}" {attrs}/>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1">{defs}{geom}</svg>\n'
