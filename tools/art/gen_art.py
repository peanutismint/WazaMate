"""Turn the detailed gear artwork into app-ready templates and one scoped stylesheet.

Writes src/art.css (every rule scoped under .art) and src/art.json (one device
template per amp/effect type, keyed "slot:type"). The app binds the real
parameters to these templates at runtime, by the label printed under each control.
"""
import html, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.chdir(HERE)
import art_source as A
import fonts as F          # lighting pass: transform(), the v2 css, base css
from labels import devices, SLOT  # noqa

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..', 'src')

RENAME = {'dev': 'adev', 'k-ring': 'k-halo', 'sm': 'ksm', 'tx': 'atx', 'off': 'dark'}


def rename_classes(markup):
    def fix(m):
        toks = [RENAME.get(t, t) for t in m.group(1).split()]
        return 'class="%s"' % ' '.join(toks)
    return re.sub(r'class="([^"]*)"', fix, markup)


def rename_css(css):
    for a, b in RENAME.items():
        css = re.sub(r'\.%s(?![\w-])' % re.escape(a), '.' + b, css)
    return css


PAGE_ONLY = re.compile(r'^\s*(body|a|a:hover|\.card|\.card figcaption|\.ct|\.cs|\.cp2|\.eyebrow|\.h1|\.sub)\s*$')


def scope(css):
    out = []
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    for m in re.finditer(r'([^{}]+)\{([^{}]*)\}', css):
        sels, body = m.group(1).strip(), m.group(2).strip()
        parts = [s.strip() for s in re.split(r',(?![^()]*\))', sels)]
        keep = []
        for s in parts:
            if PAGE_ONLY.match(s):
                continue
            if s == ':root':
                keep.append('.art')
            else:
                keep.append('.art ' + s)
        if keep:
            out.append('%s{%s}' % (','.join(keep), body))
    return '\n'.join(out)


# runtime hooks for the few printed readouts that show a live value
def hooks(name, dev):
    if name == 'PEDAL WAH':
        dev = dev.replace('">PEDAL POS 100<', '" data-bind="PEDAL POS" data-pre="PEDAL POS ">PEDAL POS 100<', 1)
    if name == 'SDE-3000':
        dev = re.sub(r'(<div style="font:400 40px \'Share Tech Mono\'[^"]*")>400<', r'\1 data-bind="DELAY TIME" data-raw="1">400<', dev, count=1)
    if name == 'TREMOLO':  # the big lamp is this pedal's engage light: it goes dark when off and pulses at RATE when on
        dev = dev.replace('<div style="width:92px;height:92px;border-radius:50%', '<div class="tlamp" style="width:92px;height:92px;border-radius:50%', 1)
    if name == 'SLOW GEAR':  # the source drawing has no engage LED: add one beside the footswitch like the other pedals
        a = '<div class="row" style="gap:0px;margin-top:0px;align-items:flex-start"><div class="fsw ">'
        assert a in dev
        dev = dev.replace(a, '<div class="row" style="gap:20px;margin-top:0px;align-items:center"><div class="led" style="--lc:#ff2b2b"></div><div class="fsw ">', 1)
        dev = dev.replace('<div class="cp"></div></div></div></div></div>', '<div class="cp"></div></div><div style="width:10px"></div></div></div></div>', 1)
    if 'BUCKET BRIGADE' in dev:  # the water in the seven buckets: animated at runtime, a charge passed along at DELAY TIME, levels decaying by FEEDBACK
        dev, n = re.subn(r'<div style="(position:absolute;left:3px;right:3px;bottom:3px;height:\d+px;background:#5fd0ff;opacity:[\d.]+)">', r'<div class="bbw" style="\1">', dev)
        assert n == 7, n
    if name == 'HUMANIZER':
        n = [0]

        def v(m):
            i = n[0]; n[0] += 1
            return m.group(1) + ' data-vowel="%d">' % i + m.group(2) + '<'
        dev = re.sub(r'(<div style="width:30px;height:30px;border-radius:7px;[^"]*")>([aeiou])<', v, dev)
    return dev


def main():
    tpl = {}
    v2 = {n: A.transform(A.boards[n]['body'], n, True) for n in A.ORDER}
    boards = {n: {'body': v2[n]} for n in A.ORDER}
    for bd, slot, t, name, dev in devices(boards):
        dev = dev.strip()
        dev = hooks(name, dev)
        dev = rename_classes(dev)
        tpl['%s:%d' % (slot, t)] = F.rename(dev)
    css = scope(rename_css(A.base_css + '\n' + A.css))
    css += '\n' + open(os.path.join(HERE, 'art_app.css')).read()
    css = F.rename(css)
    fcss, fbytes = F.build()
    css = fcss + '\n' + css
    open(os.path.join(OUT, 'art.css'), 'w').write(css)
    json.dump(tpl, open(os.path.join(OUT, 'art.json'), 'w'), separators=(',', ':'))
    print(len(tpl), 'templates,', len(css), 'bytes css')


if __name__ == '__main__':
    main()
