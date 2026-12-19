"""Make the original, fictional demonstration asset."""
from pathlib import Path
import math
from PIL import Image, ImageDraw, ImageFilter

W,H=660,900
out=Image.new("RGBA",(W,H))
body=Image.new("L",(W,H))
d=ImageDraw.Draw(body)
d.rounded_rectangle((138,218,522,843),radius=76,fill=255)
d.polygon([(148,330),(146,253),(193,191),(232,151),(427,151),(475,195),(514,248),(515,330)],fill=255)
d.rounded_rectangle((232,126,427,224),radius=22,fill=255)
cap=Image.new("L",(W,H))
ImageDraw.Draw(cap).rounded_rectangle((217,41,442,166),radius=34,fill=255)
for m,colors in ((body,(38,64,144)),(cap,(13,24,48))):
    shade=Image.new("RGB",(W,H))
    px=shade.load()
    for y in range(H):
        for x in range(130,530):
            u=(x-330)/198
            key=.68+.40*math.exp(-((u+.41)/.33)**2)+.19*math.exp(-((u-.8)/.11)**2)
            gloss=18*math.exp(-((y-230)/180)**2)*math.exp(-((u+.38)/.38)**2)
            ridges=3.5*math.cos(x*2.2) if y<165 and m is cap else 0
            px[x,y]=tuple(min(255,round(v*key+gloss+ridges+4)) for v in colors)
    out.paste(shade,(0,0),m)
soft=Image.new("RGBA",out.size)
sd=ImageDraw.Draw(soft)
sd.rounded_rectangle((158,260,170,768),radius=6,fill=(183,204,255,62))
sd.rounded_rectangle((235,155,423,161),radius=3,fill=(130,158,242,100))
out.alpha_composite(soft.filter(ImageFilter.GaussianBlur(4)))
out.save(Path(__file__).with_name("bottle.png"))
