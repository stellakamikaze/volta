#!/usr/bin/env python3
"""Volta Celeste: rebuilds assets/icons/volta-celeste.png at full surface in the macOS icon shape.

macOS 26+ puts an app icon whose outline does not match the system shape inside a grey tile. The
Codex drawing (assets/icons/codex/volta-celeste-1024.png) has its own rounded square, a dark
outline and a slightly transparent body, so it was jailed. This script takes the inside of that
drawing, fills the 824 px body of the 1024 px grid with it, and cuts it with the alpha of
Herdr.icns: the same system shape macOS accepts for Herdr. The result is opaque inside the shape.
Run it by hand when the drawing changes; scripts/volta-icona builds the .icns from its output.
Needs Pillow and iconutil (macOS).
"""
import pathlib
import subprocess
import sys
import tempfile

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
ICONS = ROOT / "assets/icons"
DRAWING = ICONS / "codex/volta-celeste-1024.png"
SHAPE_ICNS = ICONS / "Herdr.icns"
OUT = ICONS / "volta-celeste.png"
GRID, BODY, MARGIN = 1024, 824, 100
# Inside of the Codex rounded square: past its outline and its corners once cut by the system shape.
CROP = 40
NIGHT = (2, 7, 17)


def system_shape() -> Image.Image:
    with tempfile.TemporaryDirectory() as t:
        iconset = pathlib.Path(t) / "shape.iconset"
        subprocess.run(["iconutil", "-c", "iconset", str(SHAPE_ICNS), "-o", str(iconset)], check=True)
        alpha = Image.open(iconset / "icon_512x512@2x.png").convert("RGBA").getchannel("A")
    if alpha.size != (GRID, GRID) or alpha.getbbox() != (MARGIN, MARGIN, GRID - MARGIN, GRID - MARGIN):
        sys.exit(f"volta-icona-forma: unexpected shape in {SHAPE_ICNS}: {alpha.size} {alpha.getbbox()}")
    return alpha


def check(path: pathlib.Path) -> int:
    """0 if path has exactly the system shape and an opaque body, else 1 with the reason."""
    icon = Image.open(path).convert("RGBA")
    if icon.size != (GRID, GRID):
        print(f"volta-icona-forma: {path} is {icon.size}, not {GRID} px", file=sys.stderr)
        return 1
    alpha, shape = icon.getchannel("A"), system_shape()
    off = sum(1 for a, s in zip(alpha.tobytes(), shape.tobytes()) if abs(a - s) > 8)
    if off:
        print(f"volta-icona-forma: {path} leaves the system shape in {off} px: macOS will jail it", file=sys.stderr)
        return 1
    print(f"volta-icona-forma: {path.name} is in the system shape")
    return 0


def main() -> None:
    if sys.argv[1:2] == ["--check"]:
        sys.exit(check(pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else OUT))
    drawing = Image.open(DRAWING).convert("RGBA")
    if drawing.size != (GRID, GRID):
        sys.exit(f"volta-icona-forma: {DRAWING} is not {GRID} px")
    inside = drawing.crop((CROP, CROP, GRID - CROP, GRID - CROP))
    flat = Image.new("RGBA", inside.size, NIGHT + (255,))
    flat.alpha_composite(inside)
    body = flat.resize((BODY, BODY), Image.LANCZOS)
    out = Image.new("RGBA", (GRID, GRID), (0, 0, 0, 0))
    out.paste(body, (MARGIN, MARGIN))
    out.putalpha(system_shape())
    out.save(OUT, optimize=True)
    print(f"volta-icona-forma: {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
