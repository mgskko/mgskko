"""Generates every picture in the README, all drawn with the same 3D dots.

GitHub strips scripts from READMEs, so the 3D projection is computed here and
baked into SMIL keyframes. Standard library only: python3 assets/generate.py
"""
import math
import random
from pathlib import Path

W = 1200
CAMERA = 1100
PITCH = 15.5           # distance between letter dots
LAYERS = (-20, 0, 20)  # letter thickness, front to back
THEMES = {
    "dark": {"ink": "#f0f6fc", "soft": "#9198a1", "accent": "#ff7a45"},
    "light": {"ink": "#1f2328", "soft": "#59636e", "accent": "#d1410c"},
}
FONT = "-apple-system,'Apple SD Gothic Neo','Segoe UI','Malgun Gothic','Noto Sans KR','Noto Sans CJK KR',sans-serif"

# Posts per field on https://mgskko.github.io/categories/
POSTS_AS_OF = "2026년 12월 기준"
POSTS = [("코딩테스트", 98), ("데이터", 41), ("AI · ML", 28), ("CS", 18), ("개발", 15)]

GLYPHS = {
    "m": ["", "", "#### ###", "##  ##  ##", "##  ##  ##", "##  ##  ##", "##  ##  ##", "", ""],
    "g": ["", "", " ######", "##   ##", "##   ##", "##   ##", " ######", "     ##", " #####"],
    "s": ["", "", " ######", "##", " #####", "     ##", "######", "", ""],
    "k": ["##", "##", "##  ##", "## ##", "####", "## ##", "##  ##", "", ""],
    "o": ["", "", " #####", "##   ##", "##   ##", "##   ##", " #####", "", ""],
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


def project(x, y, z, cx, cy):
    s = CAMERA / (CAMERA + z)
    return cx + x * s, cy + y * s, s


def fibonacci_sphere(n, radius):
    pts = []
    for i in range(n):
        y = 1 - 2 * (i + .5) / n
        r, a = math.sqrt(1 - y * y), i * math.pi * (3 - math.sqrt(5))
        pts.append((radius * r * math.cos(a), radius * y, radius * r * math.sin(a)))
    return pts


# Each scene returns dots as (color, opacity, [(x, y, r) per frame]), back to front.

def hero(frames=84):
    """A sphere that assembles into the name and back."""
    random.seed(7)
    text = letter_dots("mgskko")
    sphere = fibonacci_sphere(len(text), 165)
    random.shuffle(sphere)
    dots = []
    for (tx, ty, tz, last), ball in sorted(zip(text, sphere), key=lambda d: -d[0][2]):
        lag = .07 * (tx / 700 + .5) + random.uniform(0, .03)
        front = tz == LAYERS[0]
        pts = []
        for f in range(frames + 1):
            t = f / frames
            mix = smooth((t - .24 - lag) / .16) - smooth((t - .80 - lag * .8) / .11)
            a = spin(*ball, 4 * math.pi * t, .35)
            b = spin(tx, ty, tz, .42 * math.sin(4 * math.pi * (t - .335)), -.12)
            burst = 1 + .55 * math.sin(math.pi * mix)
            x, y, s = project(*(p * burst + (q - p * burst) * mix for p, q in zip(a, b)), W / 2, 205)
            depth = (s - .85) / .33  # ~0 far side, ~1 near side
            size = (1.2 + 5 * depth) * (1 - mix) + (5.9 if front else 2.8) * s * mix
            pts.append((x, y, max(1, size)))
        dots.append(("accent" if last else "ink", 1 if front else .4, pts))
    return dots


def football(cx, cy, radius=135, frames=48):
    """A spinning ball; its twelve pentagons are the accent dots."""
    g = (1 + math.sqrt(5)) / 2
    n = math.sqrt(1 + g * g)
    corners = [c for a in (-1, 1) for b in (-g, g)
               for c in ((0, a / n, b / n), (a / n, b / n, 0), (b / n, 0, a / n))]
    dots = []
    for p in fibonacci_sphere(620, radius):
        patch = max(sum(u * v for u, v in zip(p, c)) for c in corners) / radius > .945
        pts = []
        for f in range(frames + 1):
            x, y, z = spin(*p, 2 * math.pi * f / frames, .4)
            sx, sy, _ = project(x, y, z, cx, cy)
            facing = max(0, -z / radius)
            pts.append((sx, sy, (7 if patch else 3.6) * min(1, facing * 1.6)))
        dots.append(("accent" if patch else "ink", 1 if patch else .75, pts))
    return dots


def court(cx, cy, frames=64):
    """A futsal court whose players trade places over four quarters."""
    a, b, step = 210, 115, 15
    lines = [(x, z) for x in range(-a, a + 1, step) for z in (-b, b)]
    lines += [(x, -b + 230 * i / 16) for x in (-a, 0, a) for i in range(1, 16)]
    lines += [(38 * math.cos(k * math.pi / 8), 38 * math.sin(k * math.pi / 8)) for k in range(16)]
    for side in (-1, 1):
        lines += [(side * (a - 62 * math.cos(k * math.pi / 10)), 62 * math.sin(k * math.pi / 10))
                  for k in range(-4, 5)]
    # keeper, back, left, right, front, two on the bench
    slots = [(-185, 0), (-105, 0), (10, -78), (10, 78), (120, 0), (-40, 165), (40, 165)]
    after = {0: 0, 1: 2, 2: 4, 4: 5, 5: 1, 3: 6, 6: 3}  # back to the start after 4 quarters

    def view(x, h, z, t):
        x, y, z = spin(x, h, z, .32 * math.sin(2 * math.pi * t), -.85)
        return project(x, y, z, cx, cy)

    dots = []
    for x, z in lines:
        pts = [view(x, 0, z, f / frames) for f in range(frames + 1)]
        dots.append(("ink", .55, [(px, py, 2.9 * s) for px, py, s in pts]))
    for start in range(len(slots)):
        pts = []
        for f in range(frames + 1):
            quarter, part = divmod(4 * f / frames, 1)
            here = start
            for _ in range(int(quarter) % 4):
                here = after[here]
            m = smooth((part - .5) / .5)
            (x0, z0), (x1, z1) = slots[here], slots[after[here]]
            hop = 34 * math.sin(math.pi * m) if here != after[here] else 0
            x, y, s = view(x0 + (x1 - x0) * m, 14 + hop, z0 + (z1 - z0) * m, f / frames)
            pts.append((x, y, 13 * s))
        dots.append(("accent" if start == 5 else "ink", 1, pts))
    return dots


def posts(left, top, gap, frames=24):
    """One dot per post, two rows per field, with a wave running through."""
    dots = []
    for row, (_, count) in enumerate(POSTS):
        for i in range(count):
            x, y = left + i // 2 * 15.5, top + row * gap + (i % 2 * 15.5 - 7.75)
            pts = []
            for f in range(frames + 1):
                wave = math.sin(2 * math.pi * (f / frames - x / 700 - row * .06))
                pts.append((x, y - 2.5 * wave, 4.7 + 1.5 * wave))
            dots.append(("accent" if row == 0 else "ink", 1, pts))
    return dots


def num(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def label(x, y, size, color, text, weight=400, anchor="start"):
    return (x, y, size, color, text, weight, anchor)


def caption(x, title, lines, link):
    return [label(x, 128, 50, "ink", title, 700),
            *(label(x, 190 + 46 * i, 33, "soft", line) for i, line in enumerate(lines)),
            label(x, 304, 31, "accent", link, 600)]


def svg(name, height, seconds, dots, labels, colors, still_at=None):
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height}" role="img" '
           f'aria-label="{name}" font-family="{FONT}">']
    for color, opacity, pts in dots:
        style = f'fill="{colors[color]}"' + (f' opacity="{opacity}"' if opacity < 1 else "")
        x, y, r = pts[0 if still_at is None else round((len(pts) - 1) * still_at)]
        out.append(f'<circle {style} cx="{num(x)}" cy="{num(y)}" r="{num(r)}"')
        if still_at is not None:
            out.append("/>")
            continue
        out.append(">")
        for attr, k in (("cx", 0), ("cy", 1), ("r", 2)):
            values = [num(p[k]) if k == 2 or height < 400 else str(round(p[k])) for p in pts]
            if len(set(values)) > 1:
                out.append(f'<animate attributeName="{attr}" dur="{seconds}s" '
                           f'repeatCount="indefinite" values="{";".join(values)}"/>')
        out.append("</circle>")
    for x, y, size, color, text, weight, anchor in labels:
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
                   f'text-anchor="{anchor}" fill="{colors[color]}">{text}</text>')
    return "".join(out) + "</svg>\n"


def scenes():
    total = sum(n for _, n in POSTS)
    yield ("hero", 490, 12, hero(),
           [label(W / 2, 455, 36, "soft", "배우고, 기록하고, 데이터로 돌아봐요", anchor="middle")], .585)
    yield ("futsal", 380, 10, football(290, 190),
           caption(560, "버니즈 FC 애널리틱스",
                   ["엑셀로 2년을 버티던 풋살 기록,", "직접 만든 앱으로 옮겼어요"], "저장소 보기"), 0)
    yield ("lineup", 380, 14, court(890, 185),
           caption(90, "라인업 생성기",
                   ["프롬프트로 풀다 포기하고,", "4쿼터 로테이션 솔버를 짰어요"], "만든 과정 읽기"), 0)
    rows = []
    for i, (field, count) in enumerate(POSTS):
        y = 206 + i * 58
        rows += [label(90, y + 11, 31, "ink", field),
                 label(300 + (count + 1) // 2 * 15.5 + 12, y + 11, 31, "soft", str(count))]
    yield ("blog", 560, 5, posts(300, 206, 58),
           [label(90, 90, 50, "ink", "Study Note", 700),
            label(90, 142, 33, "soft", f"글 {total}개를 썼어요. 점 하나가 글 하나예요"), *rows,
            label(90, 515, 31, "accent", "블로그 가기", 600),
            label(1110, 515, 26, "soft", POSTS_AS_OF, anchor="end")], 0)


if __name__ == "__main__":
    here = Path(__file__).parent
    for name, height, seconds, dots, labels, still_at in scenes():
        for theme, colors in THEMES.items():
            args = (name, height, seconds, dots, labels, colors)
            (here / f"{name}-{theme}.svg").write_text(svg(*args), encoding="utf-8")
            (here / f"{name}-{theme}-still.svg").write_text(svg(*args, still_at), encoding="utf-8")
