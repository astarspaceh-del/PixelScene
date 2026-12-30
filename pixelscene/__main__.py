"""Command-line entry point. Scene recipes are trusted local Python code."""

import argparse
import json
import runpy
from pathlib import Path

from .layers import compose
from .light import illuminate
from .project import project, read
from .render import ALL_STYLES, render, save_maps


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
    draw.add_argument("-s", "--style", choices=ALL_STYLES, default="ink")
    studio = commands.add_parser(
        "blender", help="Build a Blender project, Cycles clay and BVH-lit pixel layers"
    )
    studio.add_argument("recipe", type=Path, help="Trusted Python recipe or PixelScene .blend")
    studio.add_argument("preset", type=Path)
    studio.add_argument(
        "--executable", help="Blender executable, defaults to PIXELSCENE_BLENDER or PATH"
    )
    studio.add_argument("--omit", action="append", default=[], metavar="PART")
    studio.add_argument("--samples", type=int, default=8, help="Cycles samples for clay")
    studio.add_argument("--rays", type=int, default=28, help="Ambient occlusion directions")
    studio.add_argument(
        "--transport",
        choices=("atelier", "studio"),
        default="atelier",
        help="Surface-aware light transport or the earlier studio sampler",
    )
    studio.add_argument("--threads", type=int, default=2)
    mode = studio.add_mutually_exclusive_group()
    mode.add_argument("--clay-only", action="store_true")
    mode.add_argument("--review", action="store_true", help="Pause for visual review (default)")
    mode.add_argument(
        "--batch", action="store_true", help="Unreviewed export for repeats of approved recipes"
    )
    studio.add_argument("-s", "--style", choices=ALL_STYLES, default="atelier")
    review = commands.add_parser("review", help="Record a visual observation and advance one stage")
    review.add_argument("out", type=Path)
    review.add_argument("--stage", required=True, choices=("space", "light", "finish"))
    review.add_argument("--note", required=True)
    review.add_argument("--reject", action="store_true")
    review.add_argument("--executable")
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
    compare.add_argument("-s", "--style", choices=ALL_STYLES, default="ink")
    stack = commands.add_parser("compose", help="Stack saved visible PNGs using their manifest")
    stack.add_argument("folder", type=Path)
    for cmd in (geo, light, draw, stack, compare, studio):
        cmd.add_argument("-o", "--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "demo":
            from examples.demo import run

            run(args.out)
        elif args.command == "review":
            from .review import advance

            advance(args)
        elif args.command == "blender":
            from .blender import run

            run(args)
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
