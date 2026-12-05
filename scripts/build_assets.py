"""Generates every SVG in assets/ for the profile README.

All text is converted to outlines, so the images look identical on any machine.
Fonts are read from C:/Windows/Fonts (Bahnschrift, Cascadia Mono, Yu Gothic).

    py -3.13 -m pip install fonttools
    py -3.13 scripts/build_assets.py
    py -3.13 scripts/build_assets.py --lang ru
"""
from __future__ import annotations

import argparse
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTCollection, TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
FONTS = Path("C:/Windows/Fonts")

BG = "#0a0a0c"
INK = "#ededed"
MUTED = "#7c7c86"
LINE = "#232329"
ACCENT = "#8800ff"

# section headers and footer sit on GitHub's own background, so they need both themes
THEMES = {
    "dark": {"ink": INK, "muted": MUTED, "line": LINE},
    "light": {"ink": "#1f2328", "muted": "#6e7781", "line": "#d0d7de"},
}


def _ntos(v: float) -> str:
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


class Font:
    def __init__(self, font: TTFont) -> None:
        self.f = font
        self.upm = font["head"].unitsPerEm
        self.cmap = font.getBestCmap()
        self.gs = font.getGlyphSet()
        self.vert: dict[str, str] = {}
        if "GSUB" in font:
            table = font["GSUB"].table
            for rec in table.FeatureList.FeatureRecord:
                if rec.FeatureTag != "vert":
                    continue
                for idx in rec.Feature.LookupListIndex:
                    for sub in table.LookupList.Lookup[idx].SubTable:
                        mapping = getattr(sub, "mapping", None)
                        if mapping:
                            self.vert.update(mapping)

    def glyph(self, ch: str) -> str:
        return self.cmap.get(ord(ch), ".notdef")

    def width(self, text: str, size: float, tracking: float = 0) -> float:
        s = size / self.upm
        return sum(self.gs[self.glyph(c)].width * s + tracking for c in text) - (tracking if text else 0)

    def path(self, text: str, size: float, x: float, y: float, tracking: float = 0) -> str:
        s = size / self.upm
        cx, out = x, []
        for c in text:
            name = self.glyph(c)
            pen = SVGPathPen(self.gs, ntos=_ntos)
            self.gs[name].draw(TransformPen(pen, (s, 0, 0, -s, cx, y)))
            out.append(pen.getCommands())
            cx += self.gs[name].width * s + tracking
        return "".join(out)

    def vertical(self, text: str, size: float, x: float, y_top: float) -> str:
        """Top-to-bottom CJK text; x is the left edge of the em-box column."""
        s = size / self.upm
        ascent = self.f["OS/2"].sTypoAscender
        out = []
        for i, c in enumerate(text):
            name = self.vert.get(self.glyph(c), self.glyph(c))
            pen = SVGPathPen(self.gs, ntos=_ntos)
            baseline = y_top + i * size + ascent * s * 0.88
            self.gs[name].draw(TransformPen(pen, (s, 0, 0, -s, x, baseline)))
            out.append(pen.getCommands())
        return "".join(out)


def _variable(path: Path, **axes: float) -> Font:
    return Font(instantiateVariableFont(TTFont(path), axes))


DISPLAY = _variable(FONTS / "bahnschrift.ttf", wght=700, wdth=75)
SANS = _variable(FONTS / "bahnschrift.ttf", wght=350, wdth=100)
SANS_BOLD = _variable(FONTS / "bahnschrift.ttf", wght=600, wdth=100)
MONO = _variable(FONTS / "CascadiaMono.ttf", wght=400)
JP = Font(TTCollection(str(FONTS / "YuGothB.ttc")).fonts[0])

REDUCED = "@media (prefers-reduced-motion: reduce){*{animation:none!important}}"


def svg(w: int, h: int, body: str, style: str = "", label: str = "") -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{label}"><style>{style}</style>{body}</svg>\n'
    )


def write(name: str, content: str) -> None:
    OUT.mkdir(exist_ok=True)
    (OUT / name).write_text(content, encoding="utf-8")


def arrow(x: float, y: float, size: float, color: str, width: float = 2.2) -> str:
    """North-east arrow, (x, y) = bottom-left corner."""
    return (
        f'<path d="M{x} {y}L{x + size} {y - size}M{x + size * 0.3} {y - size}H{x + size}V{y - size * 0.7}" '
        f'fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="square"/>'
    )


# ---------------------------------------------------------------- banner

BANNER_TEXT = {
    "en": {
        "title": "KELLY",
        "vertical_name": "ケリー",
        "phrases": ["developer · C# · JavaScript", "web apps, games & tools", "where code meets design"],
        "left": "// VLADISLAV · DEVELOPER",
    },
    "ru": {
        "title": "КЕЛЛИ",
        "vertical_name": "КЕЛЛИ",
        "phrases": ["Разработчик · C# · JavaScript", "Веб-сервисы, игры и инструменты", "Код встречает дизайн"],
        "left": "// ВЛАДИСЛАВ · РАЗРАБОТЧИК",
    },
}


def banner(lang: str) -> str:
    w, h = 1200, 440
    t = BANNER_TEXT[lang]
    style = [
        "@keyframes rise{from{transform:translateY(250px)}to{transform:none}}",
        ".l{animation:rise 1s cubic-bezier(.2,.75,.1,1) backwards}",
        "@keyframes bar{from{transform:scaleX(0)}to{transform:scaleX(1)}}",
        ".bar{transform-origin:70px 0;animation:bar 1.1s .7s cubic-bezier(.6,0,.1,1) backwards}",
        "@keyframes fade{from{opacity:0}}",
        ".jp{animation:fade 1.4s .9s backwards}",
        "@keyframes glitch{0%,91%,100%{opacity:0;transform:none}92%{opacity:.9;transform:translateX(-9px)}"
        "93%{opacity:.9;transform:translateX(7px)}94%{opacity:0}96%{opacity:.7;transform:translateX(-4px)}97%{opacity:0}}",
        ".g{opacity:0;animation:glitch 7s 2.4s infinite}",
        "@keyframes scan{from{transform:translateY(-40px)}to{transform:translateY(480px)}}",
        ".scan{animation:scan 6s linear infinite}",
        "@keyframes blink{50%{opacity:0}}",
        ".cur{animation:blink 1s steps(1) infinite}",
        "@keyframes pulse{50%{opacity:.25}}",
        ".dot{animation:pulse 2s ease-in-out infinite}",
    ]

    title_size = 250
    title_x, title_y = 64, 318
    letters, cx = [], title_x
    title = t["title"]
    for i, ch in enumerate(title):
        d = DISPLAY.path(ch, title_size, cx, title_y)
        letters.append(f'<path class="l" style="animation-delay:{0.15 + i * 0.07:.2f}s" d="{d}"/>')
        cx += DISPLAY.width(ch, title_size) + 6
    title_w = cx - 6 - title_x
    whole = "".join(
        DISPLAY.path(ch, title_size, title_x + sum(DISPLAY.width(c, title_size) + 6 for c in title[:i]), title_y)
        for i, ch in enumerate(title)
    )

    # typing line: one group per phrase, each owns a third of a 12 s cycle
    period, n = 12, len(t["phrases"])
    type_size, type_x, type_y = 26, 104, 392
    char_w = MONO.width("M", type_size)
    phrases = []
    for i, p in enumerate(t["phrases"]):
        pw = char_w * len(p)
        a, b = i * 100 / n, (i + 1) * 100 / n
        span = b - a
        style.append(
            f"@keyframes v{i}{{0%{{opacity:0}}{a:.2f}%{{opacity:1}}{b - 0.01:.2f}%{{opacity:1}}{b:.2f}%,100%{{opacity:0}}}}"
            f".v{i}{{opacity:{1 if i == 0 else 0};animation:v{i} {period}s steps(1) infinite}}"
            f"@keyframes c{i}{{0%,{a:.2f}%{{transform:none;animation-timing-function:steps({len(p)})}}"
            f"{a + span * 0.38:.2f}%{{transform:translateX({pw:.1f}px)}}"
            f"{a + span * 0.8:.2f}%{{transform:translateX({pw:.1f}px);animation-timing-function:steps({len(p)})}}"
            f"{b - 0.5:.2f}%,100%{{transform:none}}}}"
            f".c{i}{{animation:c{i} {period}s infinite}}"
        )
        if i == 0:
            style.append(f"@media (prefers-reduced-motion: reduce){{.c0{{transform:translateX({pw:.1f}px)}}}}")
        phrases.append(
            f'<g class="v{i}"><path fill="{INK}" d="{MONO.path(p, type_size, type_x, type_y)}"/>'
            f'<g class="c{i}"><rect x="{type_x}" y="{type_y - 26}" width="{pw + 40:.0f}" height="36" fill="{BG}"/>'
            f'<rect class="cur" x="{type_x + 2}" y="{type_y - 22}" width="13" height="27" fill="{ACCENT}"/></g></g>'
        )

    # Vertical brand name + seal on the right.
    vertical_name = t["vertical_name"]
    name_size = 74 if lang == "en" else 48
    name_font = JP if lang == "en" else DISPLAY
    jp_x = w - 64 - name_size
    jp = name_font.vertical(vertical_name, name_size, jp_x, 60)
    seal_x, seal_y, seal = jp_x + 7, 60 + name_size * len(vertical_name) + 18, 60
    monogram = DISPLAY.path("KH", 40, 0, 0)
    mono_w = DISPLAY.width("KH", 40)

    dots = "".join(
        f'<circle cx="{x}" cy="{y}" r="1.2"/>' for x in range(40, w - 180, 40) for y in range(40, 360, 40)
    )
    meta_left = MONO.path(t["left"], 16, 70, 66, 1.5)
    meta_right = MONO.path("@KELLYHARVESTOS", 16, jp_x - 40 - MONO.width("@KELLYHARVESTOS", 16, 1.5), 66, 1.5)
    prompt = MONO.path(">", type_size, 70, type_y)

    body = f"""
<defs>
  <clipPath id="clip"><rect x="0" y="70" width="{title_x + title_w + 20:.0f}" height="{title_y - 66 + 4}"/></clipPath>
  <linearGradient id="sg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{ACCENT}" stop-opacity="0"/><stop offset="1" stop-color="{ACCENT}" stop-opacity=".09"/></linearGradient>
  <filter id="grain"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" stitchTiles="stitch"/><feColorMatrix values="0 0 0 0 1 0 0 0 0 1 0 0 0 0 1 0 0 0 .07 0"/></filter>
</defs>
<rect width="{w}" height="{h}" fill="{BG}"/>
<g fill="#2a2a31">{dots}</g>
<rect class="scan" x="0" y="0" width="{w}" height="40" fill="url(#sg)"/>
<path fill="{MUTED}" d="{meta_left}"/>
<circle class="dot" cx="{jp_x - 26}" cy="60" r="5" fill="{ACCENT}"/>
<path fill="{MUTED}" d="{meta_right}"/>
<g clip-path="url(#clip)" fill="{INK}">{''.join(letters)}</g>
<g clip-path="url(#clip)"><path class="g" fill="{ACCENT}" d="{whole}"/></g>
<rect class="bar" x="70" y="{title_y + 14}" width="{title_w - 6:.0f}" height="6" fill="{ACCENT}"/>
<g class="jp">
  <path fill="{ACCENT}" d="{jp}"/>
  <rect x="{seal_x}" y="{seal_y}" width="{seal}" height="{seal}" fill="{ACCENT}"/>
  <path fill="{BG}" transform="translate({seal_x + (seal - mono_w) / 2:.1f} {seal_y + 44})" d="{monogram}"/>
</g>
<path fill="{ACCENT}" d="{prompt}"/>
{''.join(phrases)}
<rect width="{w}" height="{h}" filter="url(#grain)"/>
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" fill="none" stroke="{LINE}"/>
"""
    label = f"Kelly — {t['phrases'][0]}" if lang == "en" else f"Профиль Келли — {t['phrases'][0]}"
    return svg(w, h, body, "".join(style) + REDUCED, label)


# ---------------------------------------------------------------- section headers

SECTIONS = {
    "about": ("自己紹介", {"en": "ABOUT", "ru": "ОБО МНЕ"}, "ПРОФИЛЬ"),
    "stack": ("技術", {"en": "STACK", "ru": "НАВЫКИ"}, "ТЕХНОЛОГИИ"),
    "projects": ("作品", {"en": "SELECTED WORK", "ru": "ПРОЕКТЫ"}, "ВЫБРАННОЕ"),
    "activity": ("活動", {"en": "ACTIVITY", "ru": "АКТИВНОСТЬ"}, "ВКЛАДЫ"),
    "contact": ("連絡", {"en": "CONTACT", "ru": "КОНТАКТЫ"}, "НАПИСАТЬ"),
}


def section(idx: int, jp: str, title: str, theme: str, lang: str, ru_micro: str) -> str:
    c = THEMES[theme]
    w, h = 1200, 96
    num = MONO.path(f"{idx:02d}", 22, 0, 62)
    tx = MONO.width("00", 22) + 22
    tsize = 56
    tpath = DISPLAY.path(title, tsize, tx, 68, 2)
    line_x = tx + DISPLAY.width(title, tsize, 2) + 28
    if lang == "en":
        micro_font, micro_text, micro_size, micro_tracking = JP, jp, 30, 0
    else:
        micro_font, micro_text, micro_size, micro_tracking = MONO, ru_micro, 16, 1
    micro_w = micro_font.width(micro_text, micro_size, micro_tracking)
    micro_path = micro_font.path(micro_text, micro_size, w - micro_w, 62, micro_tracking)
    line_end = w - micro_w - 24
    style = (
        "@keyframes draw{from{transform:scaleX(0)}}"
        f".ln{{transform-origin:{line_x:.0f}px 0;animation:draw 1.2s .2s cubic-bezier(.6,0,.1,1) backwards}}"
        + REDUCED
    )
    body = (
        f'<path fill="{ACCENT}" d="{num}"/><path fill="{c['ink']}" d="{tpath}"/>'
        f'<rect class="ln" x="{line_x:.0f}" y="51" width="{line_end - line_x:.0f}" height="2" fill="{c['line']}"/>'
        f'<path fill="{c['muted']}" d="{micro_path}"/>'
    )
    return svg(w, h, body, style, title)


# ---------------------------------------------------------------- project cards

PROJECTS = [
    {
        "slug": "minepose",
        "title": "MINEPOSE",
        "live": False,
        "tags": {
            "en": ["TypeScript", "3D editor", "PNG export"],
            "ru": ["TypeScript", "3D-РЕДАКТОР", "ЭКСПОРТ PNG"],
        },
        "en": "A workshop for Minecraft ideas right in the browser: pose editor, animation studio with keyframes, avatar maker, banners and pixel circles.",
        "ru": "Мастерская идей для Minecraft в браузере: редактор поз, студия анимации с ключевыми кадрами, аватары, баннеры и пиксельные круги.",
    },
    {
        "slug": "nefish",
        "title": "NEFISH",
        "live": False,
        "tags": {
            "en": ["React", "Canvas", "Framer Motion"],
            "ru": ["React", "ХОЛСТ", "Framer Motion"],
        },
        "en": "Browser ocean fishing sim: a living sea with dozens of fish, physics-based arc cast, line tension fights and a glassy UI.",
        "ru": "Симулятор морской рыбалки в браузере: живое море с десятками рыб, физический заброс, борьба с натяжением лески и стеклянный интерфейс.",
    },
    {
        "slug": "tcg-coach",
        "title": "TCG COACH",
        "live": False,
        "tags": {
            "en": ["Python", "screen recognition", "voice"],
            "ru": ["Python", "РАСПОЗНАВАНИЕ", "ГОЛОС"],
        },
        "en": "AI coach for Genius Invokation TCG: reads the match from the screen, plans moves and gives voice hints. Never touches the game itself.",
        "ru": "ИИ-тренер для «Священного призыва семерых»: анализирует матч по экрану, планирует ходы и подсказывает голосом. Сам в игру не играет.",
    },
    {
        "slug": "kinotower",
        "title": "KINOTOWER-GO",
        "live": False,
        "tags": {
            "en": ["Go", "PostgreSQL", "JWT", "Vue"],
            "ru": ["Go", "PostgreSQL", "JWT", "Vue"],
        },
        "en": "Cinema platform REST API on net/http: movies, showtimes, users, JWT auth, rate limiting, migrations and graceful shutdown.",
        "ru": "REST API кинотеатра: фильмы и сеансы, пользователи, JWT-авторизация, лимит запросов, миграции, корректное завершение.",
    },
]


def wrap(text: str, font: Font, size: float, max_w: float) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if font.width(trial, size) <= max_w:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    return lines + [cur]


def card(idx: int, p: dict, lang: str) -> str:
    w, h, pad = 600, 320, 36
    live_label = {"en": "LIVE", "ru": "ДЕМО"}[lang]
    parts = [
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" fill="{BG}" stroke="{LINE}" stroke-width="2"/>',
        f'<rect x="1" y="1" width="6" height="{h - 2}" fill="{ACCENT}"/>',
        f'<path fill="{ACCENT}" d="{MONO.path(f"{idx:02d}", 18, pad, 52)}"/>',
        arrow(w - pad - 22, 54, 20, MUTED),
    ]
    if p["live"]:
        lx = w - pad - 60 - MONO.width(live_label, 15, 1.5)
        parts.append(f'<circle class="dot" cx="{lx - 14:.0f}" cy="47" r="5" fill="{ACCENT}"/>')
        parts.append(f'<path fill="{MUTED}" d="{MONO.path(live_label, 15, lx, 52, 1.5)}"/>')
    parts.append(f'<path fill="{INK}" d="{DISPLAY.path(p["title"], 54, pad, 124, 1)}"/>')
    for i, line in enumerate(wrap(p[lang], SANS, 21, w - pad * 2)):
        parts.append(f'<path fill="#b4b4bd" d="{SANS.path(line, 21, pad, 168 + i * 29)}"/>')
    tx = pad
    for tag in p["tags"][lang]:
        tw = MONO.width(tag, 15)
        parts.append(f'<rect x="{tx}" y="{h - 66}" width="{tw + 22:.0f}" height="32" fill="none" stroke="{LINE}" stroke-width="2"/>')
        parts.append(f'<path fill="{MUTED}" d="{MONO.path(tag, 15, tx + 11, h - 45)}"/>')
        tx += tw + 32
    style = "@keyframes pulse{50%{opacity:.25}}.dot{animation:pulse 2s ease-in-out infinite}" + REDUCED
    return svg(w, h, "".join(parts), style, p["title"])


# ---------------------------------------------------------------- buttons

def pill(label: str, active: bool, w: int | None = None, with_arrow: bool = False) -> str:
    size = 15
    lw = MONO.width(label, size, 2)
    w = w or int(lw + 40 + (26 if with_arrow else 0))
    h = 40
    fg = BG if active else INK
    parts = [
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" fill="{ACCENT if active else BG}" '
        f'stroke="{ACCENT if active else "#3a3a42"}" stroke-width="2"/>',
        f'<path fill="{fg}" d="{MONO.path(label, size, 20, 26, 2)}"/>',
    ]
    if with_arrow:
        parts.append(arrow(w - 32, 27, 12, ACCENT if not active else BG, 2))
    return svg(w, h, "".join(parts), "", label)


# ---------------------------------------------------------------- footer

def footer(lang: str, theme: str) -> str:
    c = THEMES[theme]
    w, h = 1200, 120
    text = {"en": "CODE · DESIGN · GAMES", "ru": "КОД · ДИЗАЙН · ИГРЫ"}[lang]
    tw = MONO.width(text, 16, 2)
    brand = "ケリー" if lang == "en" else "КЕЛЛИ"
    brand_font = JP if lang == "en" else DISPLAY
    brand_w = brand_font.width(brand, 22)
    style = (
        "@keyframes run{from{transform:translateX(-160px)}to{transform:translateX(1200px)}}"
        ".run{animation:run 4s cubic-bezier(.6,0,.4,1) infinite}" + REDUCED
    )
    body = (
        f'<rect y="20" width="{w}" height="2" fill="{c['line']}"/>'
        f'<rect class="run" y="20" width="160" height="2" fill="{ACCENT}"/>'
        f'<path fill="{ACCENT}" d="{brand_font.path(brand, 22, (w - brand_w) / 2, 70)}"/>'
        f'<path fill="{c['muted']}" d="{MONO.path(text, 16, (w - tw) / 2, 104, 2)}"/>'
    )
    return svg(w, h, body, style, text)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate SVG assets for the profile READMEs.")
    parser.add_argument("--lang", choices=("en", "ru"), help="Generate one language only.")
    args = parser.parse_args()
    languages = (args.lang,) if args.lang else ("en", "ru")
    for lang in languages:
        write(f"banner-{lang}.svg", banner(lang))
        for theme in THEMES:
            write(f"footer-{lang}-{theme}.svg", footer(lang, theme))
            for i, (key, (jp, titles, ru_micro)) in enumerate(SECTIONS.items(), 1):
                write(
                    f"section-{key}-{lang}-{theme}.svg",
                    section(i, jp, titles[lang], theme, lang, ru_micro),
                )
        for i, p in enumerate(PROJECTS, 1):
            write(f"card-{p['slug']}-{lang}.svg", card(i, p, lang))
        label = "EMAIL" if lang == "en" else "ПОЧТА"
        button_name = "btn-email.svg" if lang == "en" else "btn-email-ru.svg"
        write(button_name, pill(label, False, with_arrow=True))
    print("assets:", len(list(OUT.glob("*.svg"))))


if __name__ == "__main__":
    main()
