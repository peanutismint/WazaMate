"""Embed the artwork's lettering: download each family from Google Fonts once, keep
only the glyphs the drawings use, and write @font-face rules with the fonts inline
(base64 woff2), so the app still makes no font requests at run time.

Embedded families are renamed "WzA <name>" so they can never replace a font the
rest of the page uses.
"""
import base64, io, json, os, re, string, urllib.request
from fontTools import subset
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'
CACHE = os.path.join(HERE, 'fontcache'); os.makedirs(CACHE, exist_ok=True)

ASCII = string.printable.strip() + ' '
EXTRA = {'Inter': ASCII + '→°·–♩', 'Share Tech Mono': string.digits + ' .-msHzk'}


def faces():
    used = json.load(open(os.path.join(HERE, 'fontchars.json')))
    want = {}
    for k, chars in used.items():
        fam, wt, st = k.split('|')
        chars += string.digits + ' '
        chars += EXTRA.get(fam, '')
        if fam == 'Inter':
            for w in ('400', '600', '700', '800', '900'):
                want[(fam, w, 'normal')] = ''.join(sorted(set(want.get((fam, w, 'normal'), '') + chars)))
            continue
        want[(fam, wt, st)] = ''.join(sorted(set(want.get((fam, wt, st), '') + chars)))
    return want


def fetch(url, binary=False):
    name = os.path.join(CACHE, re.sub(r'[^\w.]+', '_', url)[-150:])
    if os.path.exists(name):
        return open(name, 'rb').read() if binary else open(name).read()
    data = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=60).read()
    open(name, 'wb').write(data)
    return data if binary else data.decode()


def latin_woff2(fam, wt, st):
    ital = 1 if st == 'italic' else 0
    q = fam.replace(' ', '+') + (':ital,wght@%d,%s' % (ital, wt) if (wt != '400' or ital) else '')
    css = fetch('https://fonts.googleapis.com/css2?family=%s&display=swap' % q)
    blocks = re.findall(r'/\* ([\w-]+) \*/\s*@font-face\s*{([^}]*)}', css)
    pick = dict(blocks).get('latin') or (blocks[-1][1] if blocks else re.search(r'@font-face\s*{([^}]*)}', css).group(1))
    url = re.search(r'url\((https://[^)]+)\)', pick).group(1)
    return fetch(url, binary=True)


def subset_woff2(raw, chars):
    f = TTFont(io.BytesIO(raw))
    opt = subset.Options(); opt.flavor = 'woff2'; opt.layout_features = ['kern', 'liga', 'calt']; opt.name_IDs = []; opt.notdef_outline = True
    s = subset.Subsetter(opt); s.populate(text=chars); s.subset(f)
    out = io.BytesIO(); f.flavor = 'woff2'; f.save(out)
    return out.getvalue()


def build():
    rules, total = [], 0
    for (fam, wt, st), chars in sorted(faces().items()):
        data = subset_woff2(latin_woff2(fam, wt, st), chars)
        total += len(data)
        rules.append("@font-face{font-family:'WzA %s';font-style:%s;font-weight:%s;font-display:block;src:url(data:font/woff2;base64,%s) format('woff2')}"
                     % (fam, st, wt, base64.b64encode(data).decode()))
    return '\n'.join(rules), total


FAMILIES = None


def families():
    used = json.load(open(os.path.join(HERE, 'fontchars.json')))
    return sorted({k.split('|')[0] for k in used}, key=len, reverse=True)


def rename(text):
    """Point every use of an embedded family at its 'WzA' copy."""
    for fam in families():
        q = re.escape(fam)
        text = re.sub(r"(?:'%s'|\"%s\"|\\u0027%s\\u0027|(?<![\w'-])%s(?![\w'-]))" % (q, q, q, q), "'WzA %s'" % fam, text)
    return text


if __name__ == '__main__':
    css, total = build()
    print(len(css), 'bytes css,', total, 'bytes of font')
