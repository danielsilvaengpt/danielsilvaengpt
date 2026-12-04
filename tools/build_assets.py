"""Builds the profile SVGs in assets/profile/ with the portfolio's visual system.

Text is converted to outlines (IBM Plex Sans), so it renders the same on every
device. Needs `pip install fonttools` and the portfolio's node_modules:

    python tools/build_assets.py [path/to/node_modules/@fontsource]
"""

import math
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "profile"
FONTS_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / "Portfolio/node_modules/@fontsource"

# Portfolio tokens (src/styles/globals.css): graphite, aluminium, signal yellow
BASE, SURFACE = "#1b1e21", "#23272b"
INK, INK_2, INK_3 = "#e8e6e1", "#b4b8bb", "#90969a"
YELLOW, LINE, LINE_2 = "#f2b705", "#34373a", "#4c4f51"

LIGHT, REGULAR, SEMI = 300, 400, 600
FONTS = {w: TTFont(FONTS_DIR / f"ibm-plex-sans/files/ibm-plex-sans-latin-{w}-normal.woff") for w in (300, 400, 600)}


class Svg:
    def __init__(self, width, height, label):
        self.width, self.height, self.label = width, height, label
        self.body, self.glyphs, self.style = [], {}, ""

    def add(self, markup):
        self.body.append(markup)

    def measure(self, text, size, weight=REGULAR, tracking=0.0):
        font = FONTS[weight]
        cmap, metrics = font.getBestCmap(), font["hmtx"]
        units = sum(metrics[cmap[ord(c)]][0] for c in text)
        return units * size / font["head"].unitsPerEm + tracking * size * len(text)

    def text(self, x, y, text, size, fill=INK, weight=REGULAR, tracking=0.0, anchor="start", limit=None):
        width = self.measure(text, size, weight, tracking)
        if limit and width > limit:
            raise ValueError(f"'{text}' is {width:.0f}px wide, limit {limit:.0f}px")
        x -= {"start": 0, "middle": width / 2, "end": width}[anchor]
        font = FONTS[weight]
        cmap, glyph_set, metrics = font.getBestCmap(), font.getGlyphSet(), font["hmtx"]
        upm = font["head"].unitsPerEm
        uses, pen_x = [], 0.0
        for char in text:
            name = cmap[ord(char)]
            if char != " ":
                key = f"g{weight}-{ord(char)}"
                if key not in self.glyphs:
                    pen = SVGPathPen(glyph_set)
                    glyph_set[name].draw(pen)
                    self.glyphs[key] = pen.getCommands()
                uses.append(f'<use href="#{key}" x="{pen_x:.0f}"/>')
            pen_x += metrics[name][0] + tracking * upm
        s = size / upm
        self.add(f'<g fill="{fill}" transform="translate({x:.1f} {y:.1f}) scale({s:.5f} {-s:.5f})">{"".join(uses)}</g>')
        return width

    def save(self, name):
        defs = "".join(f'<path id="{k}" d="{d}"/>' for k, d in self.glyphs.items())
        style = f"<style>{self.style}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>"
        (OUT / name).write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" height="{self.height}" '
            f'viewBox="0 0 {self.width} {self.height}" role="img" aria-label="{escape(self.label)}">'
            f"<title>{escape(self.label)}</title>{style}<defs>{defs}</defs>{''.join(self.body)}</svg>\n",
            encoding="utf-8",
        )


def panel(svg, radius=14):
    svg.add(f'<rect x=".5" y=".5" width="{svg.width - 1}" height="{svg.height - 1}" rx="{radius}" fill="{BASE}" stroke="{LINE}"/>')


def pin_bed(svg, cx, cy, scale, columns=26, rows=18):
    """The portfolio's opening pin array: same isometric projection and surface."""
    svg.style += (
        ".h{animation:rise 1s cubic-bezier(.16,1,.3,1) backwards}"
        ".s{animation:grow 1s cubic-bezier(.16,1,.3,1) backwards;transform-box:fill-box;transform-origin:bottom}"
        "@keyframes rise{from{transform:translateY(var(--d))}}@keyframes grow{from{transform:scaleY(0)}}"
    )
    # Back to front, so nearer pins overlap farther ones
    order = sorted(((i, j) for j in range(rows) for i in range(columns)), key=lambda p: p[0] / (columns - 1) + p[1] / (rows - 1))
    for i, j in order:
        gx, gz = i / (columns - 1), j / (rows - 1)
        u, v = gx - 0.5, gz - 0.5
        lift = 0.5 + 0.28 * math.sin(u * 7 + 1.1) * math.cos(v * 6 - 0.8) + 0.5 * math.exp(-((u - 0.12) ** 2 + (v + 0.05) ** 2) * 22)
        x = cx + (u - v) * 0.71 * scale
        base = cy + (u + v) * 0.4 * scale
        top = base - lift * scale * 0.24
        colour = YELLOW if lift > 1 else "#c9ceee"
        opacity = 1 if lift > 1 else 0.35 + max(0, min(1, lift - 0.35)) * 0.6
        delay = f"animation-delay:{(gx + gz) * 0.45:.2f}s"
        svg.add(f'<path class="s" style="{delay}" d="M{x:.1f} {base:.1f}V{top:.1f}" stroke="{INK_3}" stroke-opacity=".3"/>')
        svg.add(f'<rect class="h" style="{delay};--d:{base - top:.1f}px" x="{x - 1.7:.1f}" y="{top - 1.7:.1f}" width="3.4" height="3.4" fill="{colour}" fill-opacity="{opacity:.2f}"/>')


def banner():
    svg = Svg(1200, 440, "Daniel Silva. From programming to agents. Junior computer engineer focused on AI, RAG and agents, based in Aveiro and available for work.")
    panel(svg)
    pin_bed(svg, 925, 262, 365)
    svg.text(64, 112, "Based in Aveiro and available for work", 19, YELLOW)
    svg.text(61, 196, "Daniel Silva", 72, INK, SEMI, -0.04)
    svg.text(62, 258, "From programming to agents.", 47, INK, LIGHT, -0.03, limit=640)
    svg.text(64, 322, "Junior computer engineer, focused on AI, RAG and agents", 22, INK, limit=640)
    svg.text(64, 356, "With foundations in ERP, process modeling and data.", 19, INK_2)
    svg.save("banner.svg")


def button(name, label, primary=False):
    probe = Svg(1, 1, "")
    width = round(probe.measure(label, 15, SEMI) + 48)
    svg = Svg(width, 44, label)
    if primary:
        svg.add(f'<rect width="{width}" height="44" rx="8" fill="{YELLOW}"/>')
    else:
        svg.add(f'<rect x=".5" y=".5" width="{width - 1}" height="43" rx="8" fill="{BASE}" stroke="{LINE_2}"/>')
    svg.text(width / 2, 27.5, label, 15, BASE if primary else INK, SEMI, anchor="middle")
    svg.save(name)


def flow(svg, stages, x, y, width):
    """The portfolio's project schematic: stages joined by links that carry a signal."""
    gap, pad = 24, 11
    size = 17.0
    while sum(svg.measure(s, size) + pad * 2 for s in stages) + gap * (len(stages) - 1) > width:
        size -= 0.5
    cursor = x
    for i, stage in enumerate(stages):
        if i:
            svg.add(f'<path d="M{cursor} {y + 21}h{gap}" stroke="{LINE_2}"/>')
            svg.add(f'<circle class="sig" style="animation-delay:{i * 0.4:.1f}s" cx="{cursor}" cy="{y + 21}" r="2.5" fill="{YELLOW}"/>')
            cursor += gap
        box = svg.measure(stage, size) + pad * 2
        svg.add(f'<rect x="{cursor:.1f}" y="{y}" width="{box:.1f}" height="42" rx="6" fill="{SURFACE}" stroke="{YELLOW}" stroke-opacity=".45"/>')
        svg.text(cursor + box / 2, y + 21 + size * 0.35, stage, size, INK, anchor="middle")
        cursor = round(cursor + box, 1)


def card(name, title, lines, stages, tech):
    svg = Svg(600, 300, f"{title}. {' '.join(lines)} Built with {tech}.")
    svg.style += ".sig{opacity:0;animation:signal 2.4s linear infinite}@keyframes signal{0%{opacity:1;transform:none}45%{opacity:1;transform:translateX(24px)}46%,100%{opacity:0}}"
    panel(svg, 12)
    svg.text(30, 58, title, 31, INK, SEMI, -0.025, limit=540)
    for i, line in enumerate(lines):
        svg.text(30, 100 + i * 30, line, 20, INK_2, limit=545)
    flow(svg, stages, 30, 168, 540)
    svg.add(f'<path d="M30 238H570" stroke="{LINE}"/>')
    svg.text(30, 272, tech, 18, INK_3, limit=540)
    svg.save(name)


def journey():
    entries = [
        ("Feb to Jun 2026", "AI engineering intern", "Meight, Aveiro", "Hybrid search and embeddings, plus an internal client onboarding tool."),
        ("Apr to Jun 2023", "Software developer intern", "OPTIMA CNC Equipment", "Python software written from scratch to control a 3D pin-array machine."),
        ("Apr to May 2023", "Full-stack web intern, Erasmus+", "Internet Web Solutions, Málaga", "Built the WaterWise water footprint app in PHP and MySQL."),
        ("Jun to Jul 2022", "Industrial IT and hardware intern", "OPTIMA CNC Equipment", "3D scanning and printing, laser calibration and first Python automations."),
    ]
    row, top = 132, 40
    height = top + row * len(entries) + 4
    svg = Svg(1040, height, "Four internships: " + "; ".join(f"{e[1]} at {e[2]}, {e[0]}" for e in entries) + ".")
    panel(svg)
    svg.add(f'<path d="M45 {top + 4}V{top + row * (len(entries) - 1) + 4}" stroke="{LINE_2}"/>')
    for i, (period, role, company, detail) in enumerate(entries):
        y = top + i * row
        fill = YELLOW if i == 0 else BASE
        svg.add(f'<circle cx="45" cy="{y + 4}" r="6" fill="{fill}" stroke="{YELLOW}" stroke-width="1.5"/>')
        svg.text(82, y + 10, period, 18, YELLOW)
        svg.text(82, y + 45, role, 26, INK, SEMI, -0.02)
        svg.text(1000, y + 45, company, 18, INK_3, anchor="end")
        svg.text(82, y + 78, detail, 20, INK_2, limit=918)
        if i < len(entries) - 1:
            svg.add(f'<path d="M82 {y + 104}H1000" stroke="{LINE}"/>')
    svg.save("journey.svg")


def footer():
    """The closing pin wave. No background, so it sits on light and dark themes."""
    svg = Svg(1200, 80, "Row of pins moving in a wave")
    svg.style += (
        ".p{transform-box:fill-box;transform-origin:bottom;animation:pin 2.8s ease-in-out infinite}"
        "@keyframes pin{0%,100%{transform:scaleY(.17)}50%{transform:scaleY(1)}}"
    )
    svg.add(f'<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{YELLOW}"/><stop offset="1" stop-color="{YELLOW}" stop-opacity="0"/></linearGradient>')
    for i in range(48):
        x = 2 + i * (1193 / 47)
        # Static fallback keeps the wave shape when motion is off
        h = 12 + 30 * (1 + math.sin(i * 0.4))
        svg.add(f'<rect class="p" style="animation-delay:{-i * 0.09:.2f}s" x="{x:.1f}" y="{78 - h:.1f}" width="3" height="{h:.1f}" rx="1.5" fill="url(#fade)"/>')
    svg.save("footer.svg")


CARDS = [
    ("card-mise.svg", "Mise: AI recipe agents",
     ["Recipes from what is really in your pantry,", "with an honest list of what is missing."],
     ["Pantry", "CrewAI agents", "Recipe + missing"], "CrewAI, React 19, TypeScript, Python"),
    ("card-bpm.svg", "Process modeling at Optima",
     ["AS-IS and TO-BE analysis of industrial processes,", "laying the ground for ERP integration."],
     ["AS-IS", "BPMN + OML", "TO-BE", "ERP"], "BPMN, OML, systems analysis, ERP"),
    ("card-bi.svg", "Port data mart and BI",
     ["Snowflake-schema data mart for the port of", "Figueira da Foz, with 5 Power BI dashboards."],
     ["MySQL + files", "Python ETL", "SQL Server", "5 dashboards"], "Python, SQL Server, Power BI, ETL"),
    ("card-skin.svg", "DermoScan AI",
     ["Skin lesion classifier using transfer learning,", "reaching 72% accuracy."],
     ["Image", "MobileNetV2", "Class"], "Python, MobileNetV2, Streamlit"),
    ("card-cnc.svg", "CNC machine control",
     ["Written from scratch to drive a 3D forming", "machine built on a matrix of pins."],
     ["CAD/NCP surface", "Trigonometry", "Pin array"], "Python, Euclidean geometry, CNC"),
    ("card-water.svg", "WaterWise Calculator",
     ["Water footprint web app, built solo during", "an Erasmus+ internship in Málaga."],
     ["Daily habits", "AJAX", "PHP + MySQL", "Footprint"], "PHP, MySQL, AJAX, jQuery, CSS3"),
]

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    banner()
    button("btn-portfolio.svg", "Explore the portfolio", primary=True)
    button("btn-linkedin.svg", "LinkedIn")
    button("btn-email.svg", "Email me")
    for spec in CARDS:
        card(*spec)
    journey()
    footer()
    print(f"{len(list(OUT.glob('*.svg')))} SVG files in {OUT}")
