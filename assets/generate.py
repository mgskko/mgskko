"""Generates the README hero: a 3D dot sphere that assembles into a name.

GitHub strips scripts from READMEs, so the 3D projection is computed here and
baked into SMIL keyframes. Standard library only: python3 assets/generate.py
"""
import math
import random
from pathlib import Path

W, H = 1200, 420
SECONDS, FRAMES = 12, 84
CAMERA = 1100
PITCH = 13           # distance between letter dots
LAYERS = (-20, 0, 20)  # letter thickness, front to back
THEMES = {"dark": ("#f0f6fc", "#ff7a45"), "light": ("#1f2328", "#e5480d")}

GLYPHS = {
    "m": ["", "", "#### ###", "##  ##  ##", "##  ##  ##", "##  ##  ##", "##  ##  ##", "", ""],
    "a": ["", "", " #####", "     ##", " ######", "##   ##", " ######", "", ""],
    "d": ["     ##", "     ##", " ######", "##   ##", "##   ##", "##   ##", " ######", "", ""],
    "i": ["##", "", "##", "##", "##", "##", "##", "", ""],
    "s": ["", "", " ######", "##", " #####", "     ##", "######", "", ""],
    "o": ["", "", " #####", "##   ##", "##   ##", "##   ##", " #####", "", ""],
    "n": ["", "", "######", "##   ##", "##   ##", "##   ##", "##   ##", "", ""],
}


def letter_dots(word):
    dots, left = [], 0
    for i, ch in enumerate(word):
        rows = GLYPHS[ch]
        for y, row in enumerate(rows):
            for x, c in enumerate(row):
                if c == "#":
                    dots.append((left + x, y, i == len(word) - 1))
        left += max(map(len, rows)) + 2
    mid = (left - 3) / 2
    return [((x - mid) * PITCH, (y - 4) * PITCH, z, last)
            for x, y, last in dots for z in LAYERS]


def smooth(x):
    x = min(1, max(0, x))
    return x * x * x * (x * (6 * x - 15) + 10)


def spin(x, y, z, yaw, tilt):
    x, z = x * math.cos(yaw) + z * math.sin(yaw), z * math.cos(yaw) - x * math.sin(yaw)
    y, z = y * math.cos(tilt) - z * math.sin(tilt), z * math.cos(tilt) + y * math.sin(tilt)
    return x, y, z


def project(x, y, z):
    s = CAMERA / (CAMERA + z)
    return W / 2 + x * s, H / 2 + y * s, s


def build(word):
    random.seed(7)
    text = letter_dots(word)
    n = len(text)
    sphere = []
    for i in range(n):  # Fibonacci sphere: evenly spread points
        y = 1 - 2 * (i + .5) / n
        r, a = math.sqrt(1 - y * y), i * math.pi * (3 - math.sqrt(5))
        sphere.append((165 * r * math.cos(a), 165 * y, 165 * r * math.sin(a)))
    random.shuffle(sphere)

    tracks = []
    for (tx, ty, tz, last), ball in zip(text, sphere):
        lag = .07 * (tx / 700 + .5) + random.uniform(0, .03)
        pts = []
        for f in range(FRAMES + 1):
            t = f / FRAMES
            mix = smooth((t - .24 - lag) / .16) - smooth((t - .80 - lag * .8) / .11)
            a = spin(*ball, 4 * math.pi * t, .35)
            b = spin(tx, ty, tz, .42 * math.sin(4 * math.pi * (t - .335)), -.12)
            burst = 1 + .55 * math.sin(math.pi * mix)
            x, y, s = project(*(p + (q - p) * mix for p, q in zip((c * burst for c in a), b)))
            depth = (s - .85) / .33          # ~0 far side, ~1 near side
            size = (1.2 + 5 * depth) * (1 - mix) + (5 if tz == LAYERS[0] else 2.4) * s * mix
            pts.append((x, y, max(1, size)))
        tracks.append((tz, last, pts))
    return sorted(tracks, key=lambda t: -t[0])  # back layers are painted first


def num(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def svg(tracks, ink, accent, word, still=False):
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" '
           f'aria-label="{word}"><title>{word}</title>']
    for tz, last, pts in tracks:
        style = f'fill="{accent if last else ink}"'
        if tz != LAYERS[0]:
            style += ' opacity=".4"'
        x, y, r = pts[round(FRAMES * .585) if still else 0]
        if still:
            out.append(f'<circle {style} cx="{num(x)}" cy="{num(y)}" r="{num(r)}"/>')
            continue
        out.append(f'<circle {style} cx="{num(x)}" cy="{num(y)}" r="{num(r)}">')
        for name, k in (("cx", 0), ("cy", 1), ("r", 2)):
            fmt = num if k == 2 else (lambda v: str(round(v)))
            out.append(f'<animate attributeName="{name}" dur="{SECONDS}s" repeatCount="indefinite" '
                       f'values="{";".join(fmt(p[k]) for p in pts)}"/>')
        out.append("</circle>")
    return "".join(out) + "</svg>\n"


if __name__ == "__main__":
    word, here = "maddison", Path(__file__).parent
    tracks = build(word)
    for theme, colors in THEMES.items():
        (here / f"hero-{theme}.svg").write_text(svg(tracks, *colors, word))
        (here / f"hero-{theme}-still.svg").write_text(svg(tracks, *colors, word, still=True))
