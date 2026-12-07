"""Lighting, surface and hardware pass over the source drawings (boards.json).

Used by gen_art.py. The build() helper (standalone preview page) needs a shell.html
that is not kept here.

Markup is the classic markup with only class names added (material tags) and
inline cast-shadow offsets turned to match one top-left key light. No element is
added, removed or reordered.
"""
import colorsys, math, json, re, sys, urllib.parse

boards = json.load(open('boards.json'))
ORDER = ["Main", "Amps", "Drives", "Distortion", "Modulation", "Pitch", "ClassicMod", "Time", "Reverb"]
base_css = boards['Main']['style']
font = boards['Main']['font']


def svg(body, size):
    s = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d">%s</svg>' % (size, size, body))
    return 'data:image/svg+xml,' + urllib.parse.quote(s, safe=' =:/,;()')


def lit_noise(freq, octaves, scale, size, az=225, el=50, seed=3, extra=''):
    # fractal noise -> diffuse lighting from the key light (azimuth 225 = top-left)
    return svg(
        '<filter id="f" x="0" y="0" width="100%%" height="100%%" color-interpolation-filters="sRGB">'
        '<feTurbulence type="fractalNoise" baseFrequency="%s" numOctaves="%d" seed="%d" stitchTiles="stitch"/>'
        '<feDiffuseLighting surfaceScale="%s" lighting-color="#fff" diffuseConstant="%.3f">'
        '<feDistantLight azimuth="%d" elevation="%d"/></feDiffuseLighting>%s</filter>'
        '<rect width="100%%" height="100%%" filter="url(#f)"/>' % (freq, octaves, seed, scale, 0.5 / math.sin(math.radians(el)), az, el, extra), size)


TEX = {
    # powder coat: fine orange-peel specular grain
    'PEEL': lit_noise('0.55', 3, 1.6, 180, el=58),
    # metal flake: sparse bright specks over the peel
    'FLAKE': svg('<filter id="f" x="0" y="0" width="100%" height="100%">'
                 '<feTurbulence type="fractalNoise" baseFrequency="1.6" numOctaves="1" seed="9" stitchTiles="stitch"/>'
                 '<feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  9 0 0 0 -5.6"/></filter>'
                 '<rect width="100%" height="100%" fill="#808080"/><rect width="100%" height="100%" filter="url(#f)"/>', 140),
    # brushed aluminium: anisotropic hairlines (vertical, matching the classic grain)
    'HAIR': svg('<filter id="f" x="0" y="0" width="100%" height="100%">'
                '<feTurbulence type="fractalNoise" baseFrequency="0.9 0.004" numOctaves="2" seed="4" stitchTiles="stitch"/>'
                '<feColorMatrix type="saturate" values="0"/>'
                '<feComponentTransfer><feFuncR type="linear" slope="1.8" intercept="-.4"/><feFuncG type="linear" slope="1.8" intercept="-.4"/><feFuncB type="linear" slope="1.8" intercept="-.4"/></feComponentTransfer>'
                '</filter><rect width="100%" height="100%" filter="url(#f)"/>', 240),
    # tolex / vinyl: deep pebble grain
    'PEBBLE': lit_noise('0.32', 3, 4.5, 120, el=40, seed=7),
    # molded rubber
    'RUBBER': lit_noise('0.9', 2, 1.2, 80, el=55, seed=11),
    # lacquered wood: soft long pores
    'GRAIN': svg('<filter id="f" x="0" y="0" width="100%" height="100%">'
                 '<feTurbulence type="fractalNoise" baseFrequency="0.35 0.012" numOctaves="3" seed="5" stitchTiles="stitch"/>'
                 '<feColorMatrix type="saturate" values="0"/></filter><rect width="100%" height="100%" filter="url(#f)"/>', 220),
}

css = open('upgrade.css').read()
for k, v in TEX.items():
    css = css.replace('__%s__' % k, v)


# ---- per-device material, chosen by name where the look is known ----
MATERIAL = {
    'FLAT': 'm-brushed', 'CLEAN': 'm-tolex', 'CRUNCH': 'm-tolex', 'LEAD': 'm-tolex', 'BROWN': 'm-wood',
    'NATURAL OD': 'm-wood', 'AC.GUITAR SIM': 'm-wood', 'BLUES DRIVE': 'm-tolex',
    'AC.PROCESSOR': 'm-crinkle', 'TURBO OD': 'm-gloss', 'DIGITAL': 'm-gloss', 'REVERSE': 'm-gloss',
    'T.WAH': 'm-gloss', 'SPRING': 'm-tolex', 'GUV DS': 'm-tolex', 'RAT': 'm-crinkle', 'ROOM': 'm-wood', 'MODULATE': 'm-gloss', 'PEDAL WAH': 'm-gloss', 'GUITAR SIM': 'm-gloss',
}


def nudge(hexs):
    """Move an enclosure colour a hair: +4deg hue, +3% saturation. Green stays green."""
    h = hexs[1:]
    if len(h) == 3:
        h = ''.join(c * 2 for c in h)
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hh, ll, ss = colorsys.rgb_to_hls(r, g, b)
    if ss > .08:
        hh = (hh + 4 / 360) % 1
        ss = min(1, ss * 1.03)
    r, g, b = colorsys.hls_to_rgb(hh, ll, ss)
    return '#%02x%02x%02x' % tuple(round(x * 255) for x in (r, g, b))


SHADOW = re.compile(r'(?<![\w.-])(?<!inset )0 (\d+(?:\.\d+)?)px (\d+(?:\.\d+)?)px')


def relight(style):
    """Outer cast shadows with blur fall bottom-right, matching a 135deg key light."""
    def fix_decl(m):
        decl = m.group(0)

        def one(mm):
            y, blur = float(mm.group(1)), float(mm.group(2))
            if blur == 0 or y == 0:
                return mm.group(0)
            x = round(y * .42, 1)
            return '%gpx %gpx %gpx' % (x, y, blur)
        parts = re.split(r',(?![^()]*\))', decl[len('box-shadow:'):])
        parts = [p if p.strip().startswith('inset') else SHADOW.sub(one, p, count=1) for p in parts]
        return 'box-shadow:' + ','.join(parts)
    return re.sub(r'box-shadow:[^;"]*', fix_decl, style)


def add_class(tag, cls):
    if 'class="' in tag:
        return tag.replace('class="', 'class="%s ' % cls, 1)
    return tag.replace('<div ', '<div class="%s" ' % cls, 1)


RULES = [
    # (test on style, class to add)
    (lambda s: 'border-radius:8px 2px 2px 2px' in s or 'border-radius:2px 8px 2px 2px' in s
     or 'border-radius:2px 2px 2px 8px' in s or 'border-radius:2px 2px 8px 2px' in s, 'hw-corner'),
    (lambda s: s.startswith('position:absolute;top:-14px;left:50%'), 'hw-handle'),
    (lambda s: 'width:14px;height:14px;border-radius:3px;background:radial-gradient(circle at 40% 35%,#fff' in s, 'hw-cap'),
    (lambda s: 'perspective(500px) rotateX(16deg)' in s, 'treadle'),
    (lambda s: 'repeating-conic-gradient(#' in s and '0 30deg' in s and 'border-radius:50%' in s, 'jewel'),
    (lambda s: 'inset 0 6px 1' in s and ('repeating-linear-gradient' in s or 'radial-gradient' in s), 'tx grille'),
    (lambda s: 'overflow:hidden;background:#0a0a0b' in s, 'tx perf'),
    (lambda s: 'background:repeating-linear-gradient(90deg,rgba(255,255,255,.' in s and 'position:absolute' not in s, 'tx brushed'),
]


def transform(body, board, full=True):
    out = []
    pos = 0
    tag_re = re.compile(r'<div( class="([^"]*)")?( style="([^"]*)")?>')
    cur_dev = None
    devs = list(re.finditer(r'<figure class="card"><div class="dev" style="[^"]*">.*?<div class="ct">([^<]*)</div>', body, re.S))
    dev_name_at = {m.start() + len('<figure class="card">'): m.group(1) for m in devs}
    for m in tag_re.finditer(body):
        out.append(body[pos:m.start()])
        tag = m.group(0)
        cls = m.group(2) or ''
        style = m.group(4) or ''
        if style and full:
            new_style = relight(style)
            tag = tag.replace('style="%s"' % style, 'style="%s"' % new_style)
            style_for_rules = style
        else:
            style_for_rules = style
        if cls.split()[:1] == ['dev']:
            name = dev_name_at.get(m.start(), '')
            mat = MATERIAL.get(name)
            if not mat:
                if 'radial-gradient(rgba(255,255,255' in style and ('/5px 5px' in style or '/7px 7px' in style or '/6px 6px' in style):
                    mat = 'm-flake'
                elif 'repeating-linear-gradient(90deg' in style or 'repeating-linear-gradient(92deg' in style:
                    mat = 'm-brushed'
                else:
                    mat = 'm-powder'
            if board == 'Main' or name == 'BROWN':
                mat = 'm-wood'
            tag = tag.replace('class="dev', 'class="dev %s' % mat, 1)
            # enclosure colours: nudge every hex in the enclosure fill
            if full:
                tag = re.sub(r'#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b', lambda h: nudge(h.group(0)), tag)
        elif style_for_rules and cls not in ('k', 'led') and not cls.startswith(('k ', 'kv', 'kl', 'led', 'jack', 'fsw', 'mt', 'scr', 'slot')):
            for test, c in RULES:
                if test(style_for_rules):
                    tag = add_class(tag, c)
                    break
        out.append(tag)
        pos = m.end()
    out.append(body[pos:])
    res = ''.join(out)
    # relight any remaining non-div inline shadows (spans, svgs) too
    return res




def build(mode):
    sections = []
    for n in ORDER:
        body = boards[n]['body']
        body = transform(body, n, full=(mode == 'v2'))
        sections.append('<section class="board" id="board-%s" data-title="%s">%s</section>' % (n, boards[n]['title'], body))
    page = open('shell.html').read().replace('/*__BASE__*/', base_css).replace('/*__V2__*/', css if mode == 'v2' else '')
    page = page.replace('__FONT__', font).replace('<!--__BOARDS__-->', '\n'.join(sections))
    page = page.replace('__MODE__', mode)
    return page


if __name__ == '__main__':
    open('wazamate-artwork-v2.html', 'w').write(build('v2'))
    open('wazamate-artwork-v1.html', 'w').write(build('v1'))
    print('ok')
