import argparse
import json
import sys
from pathlib import Path
from PIL import Image
from .engine import PROFILES, ProjectError, extract, image_at, inspect, profile, render

from .templates import catalog, expand

INTAKE = [
    "Which marketplace: Ozon, Wildberries, or Ozon Fresh?",
    "What is the product category?",
    "Provide product photos and the client brief: Figma link, local path, TXT, cloud link, or chat attachments.",
]
MARKETS = ("ozon","wildberries","ozon-fresh")

def emit(data):
    print(json.dumps(data,ensure_ascii=True,separators=(",",":")))

def main(argv=None):
    parser=argparse.ArgumentParser(description="Make marketplace cards without a GUI.")
    sub=parser.add_subparsers(dest="cmd",required=True)
    p=sub.add_parser("intake",help="Collect required inputs before rendering.")
    p.add_argument("--market",choices=MARKETS)
    p.add_argument("--category")
    p.add_argument("--brief")
    p.add_argument("--asset",action="append",default=[])
    p=sub.add_parser("templates",help="List templates or show one template.")
    p.add_argument("name",nargs="?")
    p=sub.add_parser("plan",help="Expand template selections to an editable layer project.")
    p.add_argument("project",type=Path)
    p=sub.add_parser("rules",help="Return the selected export profile.")
    p.add_argument("market",choices=MARKETS)
    for command in ("validate","render"):
        p=sub.add_parser(command)
        p.add_argument("project",type=Path)
        if command=="render":
            p.add_argument("--out",required=True,type=Path)
            p.add_argument("--only",type=int,help="Render one slide by its 1-based index.")
    p=sub.add_parser("cutout",help="Remove a background and write a transparent PNG.")
    p.add_argument("source",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--method",choices=("flat","mask","ai"),default="flat")
    p.add_argument("--mask",type=Path)
    p.add_argument("--tolerance",type=int,default=35)
    args=parser.parse_args(argv)
    try:
        if args.cmd=="intake":
            questions=[]
            if not args.market: questions.append(INTAKE[0])
            if not args.category: questions.append(INTAKE[1])
            if not args.brief or not args.asset: questions.append(INTAKE[2])
            emit({"ready":not questions,"questions":questions,"market":args.market,"category":args.category,"brief":args.brief,"assets":args.asset})
            return 0
        if args.cmd=="templates":
            emit(catalog(args.name))
            return 0
        if args.cmd=="rules":
            emit({"revision":PROFILES["revision"],"market":args.market,**profile(args.market)})
            return 0
        if args.cmd=="cutout":
            if args.output.suffix.lower()!=".png":
                raise ProjectError("Use a PNG output path for the cutout.")
            result=extract(image_at(args.source),args.method,args.tolerance,image_at(args.mask) if args.mask else None)
            args.output.parent.mkdir(parents=True,exist_ok=True)
            with args.output.open("xb") as f:
                result.save(f,"PNG")
            emit({"file":str(args.output),"width":result.width,"height":result.height})
            return 0
        project=json.loads(args.project.read_text(encoding="utf-8"))
        project=expand(project)
        root=args.project.resolve().parent
        if args.cmd=="plan":
            inspect(project,root)
            emit(project)
            return 0
        if args.cmd=="validate":
            width,height,fmt,q,notes=inspect(project,root)
            emit({"valid":True,"width":width,"height":height,"format":fmt,"quality":q,"warnings":notes,"manual_review_required":True})
        else:
            emit(render(project,root,args.out,args.only))
        return 0
    except (ValueError,TypeError,KeyError,OSError,Image.DecompressionBombWarning,Image.DecompressionBombError) as exc:
        emit({"error":str(exc)})
        return 2

if __name__=="__main__":
    sys.exit(main())
