"""
Fancy gradient banner for anuj-smm - cfonts block font painted with a
smooth diagonal "fire" gradient (true-color ANSI).

If cfonts is not installed for some reason, a simple centered box is
printed instead so the menu never crashes.
"""
import os
import re
import shutil

# cfonts calls colorama.init() when it doesn't detect truecolor support,
# and colorama STRIPS ANSI escapes from non-tty output (and degrades them
# on old consoles) - our gradient would vanish. Force cfonts' truecolor
# path (skips colorama.init) BEFORE importing it, then undo any wrap.
os.environ.setdefault("ENABLE_TRUECOLOR", "1")

try:
    from cfonts import render as _cf_render
except ImportError:                     # pragma: no cover
    _cf_render = None
else:
    try:
        import colorama
        colorama.deinit()               # no-op unless cfonts wrapped stdout
    except Exception:                   # pragma: no cover
        pass

RESET = "\033[0m"


def fg(r, g, b):
    return f"\033[38;2;{r};{g};{b}m"


def term_width():
    return shutil.get_terminal_size((80, 24)).columns


def strip_ansi(s):
    return re.sub(r"\033\[[0-9;]*m", "", s)


PALETTES = {
    "fire": [
        (220,  30,  30),
        (240,  75,  15),
        (255, 120,   0),
        (255, 165,   0),
        (255, 205,   0),
        (245, 230,  40),
        (200, 230,  70),
        (140, 220,  90),
        ( 60, 200,  60),
    ],
    "firelite": [
        (255,  70,  70),
        (255, 115,  55),
        (255, 160,  45),
        (255, 195,  60),
        (255, 225,  90),
        (235, 238, 110),
        (190, 232, 130),
        (130, 225, 130),
        (100, 215, 100),
    ],
    "firedeep": [
        (140,  20,  20),
        (175,  45,  10),
        (210,  85,   0),
        (225, 130,   0),
        (235, 175,   0),
        (215, 200,  25),
        (155, 185,  45),
        ( 90, 165,  50),
        ( 30, 140,  45),
    ],
    "firepastel": [
        (255, 135, 135),
        (255, 160, 130),
        (255, 185, 128),
        (255, 205, 135),
        (255, 225, 150),
        (235, 235, 160),
        (205, 233, 175),
        (175, 228, 175),
        (150, 220, 150),
    ],
}


def lerp(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def sample_gradient(stops, t):
    if t <= 0.0:
        return stops[0]
    if t >= 1.0:
        return stops[-1]

    n = len(stops) - 1
    pos = t * n
    i = int(pos)
    local = pos - i

    # smoothstep - no hard banding between palette stops
    s = local * local * (3.0 - 2.0 * local)

    r, g, b = lerp(stops[i], stops[i + 1], s)
    return (int(round(r)), int(round(g)), int(round(b)))


def _fallback_box(text):
    """Plain centered box used only when cfonts is unavailable."""
    bar = "  " + "=" * (len(text) + 6)
    rows = [bar, f"   {text}", bar]
    pad = max(0, (term_width() - len(bar)) // 2)
    return [(" " * pad) + r for r in rows]


def render_banner(text="ANUJ", palette="fire", font="block",
                  direction="diagonal"):
    if _cf_render is None:
        return _fallback_box(text)

    stops = PALETTES.get(palette, PALETTES["fire"])
    raw = _cf_render(text, font=font, colors=["white", "white"],
                     align="center")
    lines = raw.splitlines()

    plains = [strip_ansi(l) for l in lines]
    max_len = max((len(l) for l in plains), default=0)
    plains = [l.ljust(max_len) for l in plains]

    # bounding box of the actual glyph pixels
    min_col, max_col = max_len, 0
    min_row, max_row = len(plains), 0
    for r, line in enumerate(plains):
        for c, ch in enumerate(line):
            if ch != " ":
                if c < min_col:
                    min_col = c
                if c > max_col:
                    max_col = c
                if r < min_row:
                    min_row = r
                if r > max_row:
                    max_row = r

    if max_col < min_col:
        return [""]

    span_w = max(1, max_col - min_col)
    span_h = max(1, max_row - min_row)

    out = []
    for r, line in enumerate(plains):
        buf = []
        for c, ch in enumerate(line):
            if ch == " ":
                buf.append(" ")
                continue

            tx = (c - min_col) / span_w
            ty = (r - min_row) / span_h

            if direction == "vertical":
                t = ty
            elif direction == "horizontal":
                t = tx
            else:
                t = (tx + ty) / 2.0

            R, G, B = sample_gradient(stops, t)
            buf.append(fg(R, G, B) + ch + RESET)
        out.append("".join(buf))

    block_w = max(len(strip_ansi(l)) for l in out)
    pad = max(0, (term_width() - block_w) // 2)
    return [(" " * pad) + l for l in out]


def show_banner(text="ANUJ", palette="fire", direction="diagonal"):
    banner = render_banner(text, palette=palette, direction=direction)
    print()
    for line in banner:
        print(line)
    print()


if __name__ == "__main__":
    show_banner("ANUJ", palette="fire", direction="diagonal")
