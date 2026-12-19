"""Shared layout components for static marketplace cards."""
from dataclasses import dataclass

from PIL import ImageColor


@dataclass(frozen=True)
class Grid:
    """Symmetric 12-column grid, with explicit gutters and text edges."""
    inset: float = .07
    gutter: float = .018
    columns: int = 12

    @property
    def width(self):
        return 1 - 2 * self.inset

    def span(self, start, count):
        if not (0 <= start < self.columns and 1 <= count <= self.columns-start):
            raise ValueError("Keep the column span within the grid.")
        pitch = (self.width + self.gutter) / self.columns
        return self.inset + start * pitch, count * pitch - self.gutter

    def row(self, count, y, height):
        if not 1 <= count <= self.columns:
            raise ValueError("Use a positive column count within the grid.")
        width = (self.width - (count - 1) * self.gutter) / count
        return [[self.inset+i*(width+self.gutter), y, width, height] for i in range(count)]


GRID = Grid()

# Vertical rhythm at 1600px. Keep dense type groups closer than card modules.
TYPE_GAP = 28/1600
MODULE_GAP = 32/1600


def luminosity(color):
    channels = [n/255 for n in ImageColor.getrgb(color)[:3]]
    return sum(weight * (n / 12.92 if n <= .04045 else ((n+.055)/1.055)**2.4)
               for weight, n in zip((.2126,.7152,.0722), channels))


def contrast(first, second):
    light, dark = sorted((luminosity(first), luminosity(second)), reverse=True)
    return (light + .05) / (dark + .05)


def readable(preferred, surface):
    """Preserve the brand color if it passes 4.5:1; otherwise use black/white."""
    return next(color for color in (preferred, "#181818", "#FFFFFF", "#000000")
                if contrast(color, surface) >= 4.5)


def surface(box, fill, *, radius=.095, stroke=None):
    return dict(type="shape", shape="rect", box=list(box), fill=fill,
                radius=radius, **({"stroke":stroke, "stroke_width":.012} if stroke else {}))


def badge(info, box, fill, foreground, *, size=.026, typography=None):
    """Use a capsule with consistent side insets and optical text centering."""
    x,y,w,h=box
    return [surface(box,fill,radius=.5),
            dict(type="text",box=[x+.012,y,w-.024,h],**info, size=size,
                 color=readable(foreground,fill),bold=True,font_family="inter",
                 align="center",valign="center",line_spacing=.10,layout_role="badge_label",**(typography or {}))]


def glyph(name, center, height, canvas_ratio, color):
    """Place original monochrome glyphs on the same optical axis."""
    x,y=center
    width=height/canvas_ratio
    return dict(type="icon",box=[x-width/2,y-height/2,width,height],
                name=name,stroke=color,stroke_width=.067,optical=True)
