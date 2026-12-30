"""Command-line entry point. Scene recipes are trusted local Python code."""

import argparse
import json
import runpy
from pathlib import Path

from .layers import compose
from .light import illuminate
from .project import project, read
from .render import STYLES, render, save_maps


def main():
    parser = argparse.ArgumentParser(prog="python -m pixelscene")
    commands = parser.add_subparsers(dest="command", required=True)
    demo = commands.add_parser("demo", help="Generate the example, comparisons and proof report")
    demo.add_argument("-o", "--out", type=Path, default=Path("build"))
    geo = commands.add_parser("project", help="Run a trusted scene recipe and project its geometry")
    geo.add_argument("recipe", type=Path)
    geo.add_argument("--omit", action="append", default=[], metavar="PART")
    light = commands.add_parser("light", help="Compute light passes for a projection")
    light.add_argument("geometry", type=Path)
    light.add_argument("preset", type=Path)
    light.add_argument("--maps", type=Path, help="Preview light channels before painting")
    draw = commands.add_parser("render", help="Paint a matched projection and light file")
    draw.add_argument("geometry", type=Path)
    draw.add_argument("lighting", type=Path)
    draw.add_argument("-s", "--style", choices=STYLES, default="ink")
    compare = commands.add_parser(
        "compare", help="Measure part removal, transparency and cast shadows"
    )
    compare.add_argument("recipe", type=Path)
    compare.add_argument("preset", type=Path)
    compare.add_argument("--omit", action="append", required=True, metavar="PART")
    compare.add_argument(
        "--receiver",
        action="append",
        default=[],
        metavar="PART",
        help="Limit sunlight counts to these retained parts",
    )
    compare.add_argument(
        "--min-cosine", type=float, default=0.1, help="Count only cosine > threshold (default 0.1)"
    )
    compare.add_argument("-s", "--style", choices=STYLES, default="ink")
    stack = commands.add_parser("compose", help="Stack saved visible PNGs using their manifest")
    stack.add_argument("folder", type=Path)
    for cmd in (geo, light, draw, stack, compare):
        cmd.add_argument("-o", "--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "demo":
            from examples.demo import run

            run(args.out)
        elif args.command == "project":
            recipe = runpy.run_path(str(args.recipe))
            project(recipe["build"](), args.out, args.omit)
        elif args.command == "light":
            illuminate(args.geometry, args.preset, args.out)
            if args.maps:
                save_maps(read(args.out), args.maps)
        elif args.command == "render":
            render(args.geometry, args.lighting, args.out, args.style)
        elif args.command == "compare":
            from .compare import run

            scene = runpy.run_path(str(args.recipe))["build"]()
            report = run(
                scene,
                args.preset,
                args.out,
                args.omit,
                args.style,
                receivers=args.receiver,
                min_cosine=args.min_cosine,
            )
            print(json.dumps(report))
            return
        else:
            args.out.parent.mkdir(exist_ok=True, parents=True)
            compose(args.folder).save(args.out)
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
    print(args.out)


if __name__ == "__main__":
    main()
