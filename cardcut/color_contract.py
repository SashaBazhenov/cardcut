"""Contrast of intended text fill against the composed backdrop under its glyphs."""
from PIL import Image, ImageColor


def linear(ch):
    t=ch/255
    return t/12.92 if t<=.04045 else ((t+.055)/1.055)**2.4


LINEAR=tuple(linear(x) for x in range(256))


def luma(r,g,b):
    return .2126*LINEAR[r]+.7152*LINEAR[g]+.0722*LINEAR[b]


def ratio(first,second):
    return (max(first,second)+.05)/(min(first,second)+.05)


def text_contrast(canvas,tile,x,y,color,opacity):
    """Check every pixel in the ink core; exclude antialiased fringe.

    Respect fill alpha and layer opacity. Test the actual image/scrim under the
    glyph, not a theme swatch. Do not claim visual review of subsequent layers.
    """
    mask=tile.getchannel("A")
    peak=mask.getextrema()[1]
    if not peak:
        return 1.0
    mask=mask.point(lambda a: 255 if a>=max(1,round(.85*peak)) else 0)
    left,top,right,bottom=mask.getbbox()
    rgba=canvas.crop((x+left,y+top,x+right,y+bottom))
    backing=Image.new("RGBA",rgba.size,"#FFFFFF")
    backing.alpha_composite(rgba)
    r,g,b,a=ImageColor.getcolor(color,"RGBA")
    op=opacity*a/255
    solid=luma(r,g,b)
    low=float("inf")
    for covered,pixel in zip(mask.crop((left,top,right,bottom)).getdata(),backing.getdata()):
        if not covered:
            continue
        br,bg,bb,_=pixel
        luminance=luma(br,bg,bb)
        ink=solid if op==1 else luma(round(r*op+br*(1-op)),
                                      round(g*op+bg*(1-op)),round(b*op+bb*(1-op)))
        low=min(low,ratio(ink,luminance))
        if low==1.0:
            break
    return low
