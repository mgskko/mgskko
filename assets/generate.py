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


def graph(cx, cy, frames=60):
    """A graph whose weak links dissolve until only the clusters remain."""
    random.seed(4)
    centers = [(-95, -50, 30), (95, -62, -30), (-50, 75, -50), (100, 62, 45)]
    nodes, edges = [], []
    for k, c in enumerate(centers):
        first = len(nodes)
        nodes.append((c, k, True))
        for p in fibonacci_sphere(11, 58):
            nodes.append((tuple(u + v * random.uniform(.75, 1.1) for u, v in zip(c, p)), k, False))
            edges.append((first, len(nodes) - 1))
        edges += [(first + i, first + i + 1) for i in range(1, 11, 2)]
    while len(edges) < 100:
        i, j = random.sample(range(len(nodes)), 2)
        if nodes[i][1] != nodes[j][1] and math.dist(nodes[i][0], nodes[j][0]) < 150:
            edges.append((i, j))

    def split(t):
        return smooth((t - .2) / .22) - smooth((t - .8) / .18)

    def place(i, t):
        (x, y, z), k, _ = nodes[i]
        push = .42 * split(t)
        x, y, z = (v * .92 + c * push for v, c in zip((x, y, z), centers[k]))
        return spin(x, y * .92, z, 2 * math.pi * t, .25)

    times = [f / frames for f in range(frames + 1)]
    dots = []
    for i, j in edges:
        weak = nodes[i][1] != nodes[j][1]
        for step in (.2, .4, .6, .8):
            pts = []
            for t in times:
                p = [u + (v - u) * step for u, v in zip(place(i, t), place(j, t))]
                x, y, s = project(*p, cx, cy)
                pts.append((x, y, 2.1 * s * (1 - split(t) if weak else 1)))
            dots.append(("ink", .45, pts))
    for i, (_, _, center) in enumerate(nodes):
        pts = [project(*place(i, t), cx, cy) for t in times]
        dots.append(("accent" if center else "ink", 1,
                     [(x, y, (12 if center else 5.5) * s ** 2) for x, y, s in pts]))
    return dots


def meteorites(cx, cy, radius=150, frames=48):
    """Real landing sites on a faint globe; Antarctica is the accent."""
    path = Path(__file__).parent / "meteorites.csv"
    places = [(p, 1.7, "ink", .3) for p in fibonacci_sphere(420, radius)]
    for row in path.read_text().split()[1:]:
        lat, lon, count = map(int, row.split(","))
        a, b = math.radians(lat), math.radians(lon)
        p = (radius * math.cos(a) * math.sin(b), -radius * math.sin(a), -radius * math.cos(a) * math.cos(b))
        places.append((p, 2.3 + 1.1 * math.log10(count), "accent" if lat < -60 else "ink", 1))
    dots = []
    for p, size, color, opacity in places:
        pts = []
        for f in range(frames + 1):
            x, y, z = spin(*p, -2 * math.pi * f / frames, -.62)
            sx, sy, _ = project(x, y, z, cx, cy)
            if z > 25 and pts:  # hidden behind the globe: no need to move
                sx, sy = pts[-1][:2]
            pts.append((sx, sy, size * min(1, max(0, -z / radius) * 2.2)))
        pts[-1] = pts[0]
        dots.append((color, opacity, pts))
    return dots


def phone(cx, cy, frames=60):
    """A phone collecting notifications, one line of dots at a time."""
    w, h, cards = 82, 150, 5

    def view(x, y, z, t):
        x, y, z = spin(x, y, z, -.3 + .32 * math.sin(2 * math.pi * t), -.12)
        return project(x, y, z, cx, cy)

    outline = [(x, side * h) for x in range(-w + 14, w - 13, 12) for side in (-1, 1)]
    outline += [(side * w, y) for y in range(-h + 14, h - 13, 12) for side in (-1, 1)]
    outline += [(sx * (w - 4), sy * (h - 4)) for sx in (-1, 1) for sy in (-1, 1)]
    dots = []
    for z, opacity, size in ((16, .4, 2.4), (0, 1, 3.4)):
        for x, y in outline:
            pts = [view(x, y, z, f / frames) for f in range(frames + 1)]
            dots.append(("ink", opacity, [(px, py, size * s) for px, py, s in pts]))
    for card in range(cards):
        for line, length in enumerate((5, 10)):
            for i in range(length):
                pts = []
                for f in range(frames + 1):
                    t = f / frames
                    m = smooth((t - .06 - card * .13) / .12) - smooth((t - .88) / .1)
                    x, y, s = view(-56 + i * 12.4, -112 + card * 50 + line * 15, -8 - 150 * (1 - m), t)
                    pts.append((x, y, 4.4 * s * m))
                dots.append(("accent" if line == 0 else "ink", 1, pts))
    return dots


def sorting(cx, cy):
    """Selection sort, swap by swap, then a shuffle back to the start."""
    start = [6, 3, 9, 1, 7, 10, 4, 8, 2, 5]
    states, now = [start[:]], start[:]
    for i in range(len(now)):
        j = now.index(min(now[i:]))
        if i != j:
            now[i], now[j] = now[j], now[i]
            states.append(now[:])
    states += [now[:], now[:], start[:]]
    per = 6
    frames = per * (len(states) - 1)
    dots = []
    for value in sorted(start):
        for level in range(value):
            for z in (9, -9):
                pts = []
                for f in range(frames + 1):
                    k = min(f // per, len(states) - 2)
                    part = f / per - k
                    a, b = states[k].index(value), states[k + 1].index(value)
                    m = smooth(part)
                    lane = (-1 if b > a else 1) * 55 * math.sin(math.pi * m) if a != b else 0
                    x, y, d = spin((a + (b - a) * m - 4.5) * 40, 130 - level * 26, z + lane,
                                   .3 * math.sin(2 * math.pi * f / frames), -.22)
                    x, y, s = project(x, y, d, cx, cy)
                    pts.append((x, y, (8.5 if z < 0 else 6) * s))
                dots.append(("accent" if value == 10 else "ink", 1 if z < 0 else .4, pts))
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
            values = [num(p[k]) if k == 2 or name != "hero" else str(round(p[k])) for p in pts]
            if len(set(values)) > 1:
                out.append(f'<animate attributeName="{attr}" dur="{seconds}s" '
                           f'repeatCount="indefinite" values="{";".join(values)}"/>')
        out.append("</circle>")
    for x, y, size, color, text, weight, anchor in labels:
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
                   f'text-anchor="{anchor}" fill="{colors[color]}">{text}</text>')
    return "".join(out) + "</svg>\n"


def scenes():
    left, right = 90, 560
    yield ("hero", 490, 12, hero(),
           [label(W / 2, 455, 36, "soft", "배우고, 기록하고, 데이터로 돌아봐요", anchor="middle")], .585)
    yield ("graph", 400, 14, graph(290, 200),
           caption(right, "FBC 클러스터링",
                   ["이웃이 많은 점을 중심으로 그래프를", "묶는 알고리즘을 팀으로 만들었어요"], "저장소 보기"), .6)
    yield ("meteorites", 400, 16, meteorites(890, 200),
           caption(left, "운석 데이터 분석",
                   ["SQL, 파이썬, 태블로로 들여다보니", "운석은 남극에서 가장 많이 나왔어요"], "저장소 보기"), 0)
    yield ("notifications", 400, 12, phone(290, 200),
           caption(right, "알림 기록함",
                   ["아이폰 알림을 모아 검색하는 웹앱,", "기록은 서버로 보내지 않아요"], "저장소 보기"), .8)
    yield ("sorting", 400, 16, sorting(890, 210),
           caption(left, "백준 문제 풀이",
                   ["정렬, 그리디, DP까지", "파이썬으로 94문제를 풀었어요"], "저장소 보기"), 0)


if __name__ == "__main__":
    here = Path(__file__).parent
    for name, height, seconds, dots, labels, still_at in scenes():
        for theme, colors in THEMES.items():
            args = (name, height, seconds, dots, labels, colors)
            (here / f"{name}-{theme}.svg").write_text(svg(*args), encoding="utf-8")
            (here / f"{name}-{theme}-still.svg").write_text(svg(*args, still_at), encoding="utf-8")
