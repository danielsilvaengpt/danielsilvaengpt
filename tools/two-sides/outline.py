"""Turns the text of the SVGs into outlines, so that it looks the same everywhere and never waits for a font.
Called by build.mjs: outline.py <font.woff2> <files...>. Needs fonttools, brotli and uharfbuzz."""
import io, re, sys
import xml.etree.ElementTree as ET
import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

NS = 'http://www.w3.org/2000/svg'
ET.register_namespace('', NS)
cache = {}
def face(weight):
    if weight not in cache:
        font = instantiateVariableFont(TTFont(sys.argv[1]), {'wght': weight})
        font.flavor = None
        data = io.BytesIO(); font.save(data)
        cache[weight] = font, font.getGlyphSet(), hb.Font(hb.Face(data.getvalue())), font.getBestCmap()
    return cache[weight]

def run(text, size, weight, tracking):
    """Outline of a piece of text at 0,0 and its width. The font has no subscript m nor root sign."""
    font, glyphs, shaper, cmap = face(weight)
    k, x, d = size / font['head'].unitsPerEm, 0, ''
    for part in re.split('([ₘ√])', text):
        if part == '√':
            d += f'M{x+size*.04:.1f} {-size*.3:.1f}l{size*.1:.1f} {-size*.06:.1f}l{size*.13:.1f} {size*.26:.1f}l{size*.2:.1f} {-size*.7:.1f}h{size*.12:.1f}v{size*.07:.1f}h{-size*.07:.1f}l{-size*.21:.1f} {size*.76:.1f}h{-size*.07:.1f}l{-size*.14:.1f} {-size*.29:.1f}z'
            x += size * .6; continue
        small, drop = (.58, size * .13) if part == 'ₘ' else (1, 0)
        buffer = hb.Buffer(); buffer.add_str('m' if part == 'ₘ' else part); buffer.guess_segment_properties(); hb.shape(shaper, buffer)
        for info, pos in zip(buffer.glyph_infos, buffer.glyph_positions):
            pen = SVGPathPen(glyphs, ntos=lambda v: f'{v:.1f}'.removesuffix('.0'))
            glyphs[font.getGlyphName(info.codepoint)].draw(TransformPen(pen, (k * small, 0, 0, -k * small, x + pos.x_offset * k, drop)))
            d += pen.getCommands()
            x += pos.x_advance * k * small + tracking
    return d, x - tracking

LOOK = {'h': (27, 640, -.54, '#fff'), 'h2': (19, 640, 0, '#fff'), 'dark': (19, 600, 0, '#0b1f5e'), '': (19, 400, 0, '#d3dcfb')}
for file in sys.argv[2:]:
    tree = ET.parse(file)
    def walk(node, inherited):
        style = {**inherited, **{a: node.get(a) for a in ('fill', 'font-size', 'font-weight', 'letter-spacing') if node.get(a)}}
        for i, child in enumerate(list(node)):
            if child.tag != f'{{{NS}}}text': walk(child, style); continue
            classes = (child.get('class') or '').split()
            size, weight, tracking, fill = LOOK[classes[0] if classes else '']
            if 'dark' in classes: fill, weight = '#0b1f5e', 600
            own = {**style, **child.attrib}
            if 'font-size' in own: size, weight, tracking, fill = float(own['font-size']), int(own['font-weight']), float(own.get('letter-spacing', 0)), own['fill']
            y, d = float(child.get('y')), []
            pieces = [(t.text or '', float(t.get('x')), float(t.get('dy') or 0)) for t in child] or [(child.text or '', float(child.get('x')), 0)]
            if len(child) and (child.text or '').strip(): raise SystemExit('text beside a tspan: ' + file)
            for text, x, dy in pieces:
                y += dy
                path, width = run(text, size, weight, tracking)
                x -= width / 2 if (child.get('text-anchor') == 'middle') else 0
                d.append((path, x, y))
            group = ET.Element(f'{{{NS}}}g', {'fill': fill})
            for path, x, y in d: ET.SubElement(group, f'{{{NS}}}path', {'transform': f'translate({x:g} {y:g})', 'd': path})
            node.remove(child); node.insert(i, group)
    walk(tree.getroot(), {})
    tree.write(file, encoding='unicode')
