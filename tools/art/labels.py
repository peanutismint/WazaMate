import json, re, html, os
HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(HERE, '..', '..', 'src', 'schema.json')))
PARAMS = S['params']; P = {p['id']: p for p in PARAMS}; L = S['labels']
FXG = {0: 'TWAH', 1: 'AWAH', 2: 'SUBWAH', 3: 'ADCOMP', 4: 'LIMITER', 6: 'GEQ', 7: 'PEQ', 9: 'GTRSIM', 10: 'SLOWGEAR', 12: 'WAVESYN', 14: 'OCTAVE', 15: 'PITCHSHIFT', 16: 'HARMONIST', 18: 'ACPROCESS', 19: 'PHASER', 20: 'FLANGER', 21: 'TREMOLO', 22: 'ROTARY', 23: 'UNI', 25: 'SLICER', 26: 'VIBRATO', 27: 'RINGMOD', 28: 'HUMANIZER', 29: 'CHORUS', 31: 'ACSIM', 35: 'EVH_PHASER', 36: 'EVH_FLANGER'}


def idsIn(groups, drop=()):
    return [p['id'] for p in PARAMS if p.get('group') in groups and p.get('bytes') != 16 and p['id'] not in drop]


def nice(i):
    return re.sub(r'^(FX_WAH_|SYS_)', '', P[i]['label']).replace('_', ' ')


def opts(t):
    return P[t].get('options') or L.get(t)


def params(slot, t):
    if slot == 'amp':
        return ['SYS_KNOB_POS_GAIN', 'SYS_KNOB_POS_BASS', 'SYS_KNOB_POS_MIDDLE', 'SYS_KNOB_POS_TREBLE', 'SYS_KNOB_POS_PRESENCE', 'SYS_KNOB_POS_VOLUME']
    if slot == 'mod':
        return idsIn(['MOD:' + FXG[t]]) if t in FXG else []
    if slot == 'delay':
        g = ['DELAY:COMMON']
        if t in (9, 10): g.append('DELAY:MOD')
        if t == 10: g.append('DELAY:VINTAGE')
        return idsIn(g, ['DLY_COMMON_HICUT'] if t == 10 else [])
    if slot == 'reverb':
        return idsIn(['REVERB'], ['REVERB_SW', 'REVERB_TYPE'] + ([] if t == 5 else ['REVERB_SPRING_SENS']))
    if slot == 'booster':
        return idsIn(['BOOSTER'], ['ODDS_SW', 'ODDS_TYPE'])


B = json.load(open(os.path.join(HERE, 'boards.json')))
SLOT = {'Amps': ('amp', 'SYS_KNOB_POS_TYPE'), 'Drives': ('booster', 'ODDS_TYPE'), 'Distortion': ('booster', 'ODDS_TYPE'),
        'Modulation': ('mod', 'FX1_FXTYPE'), 'Pitch': ('mod', 'FX1_FXTYPE'), 'ClassicMod': ('mod', 'FX1_FXTYPE'),
        'Time': ('delay', 'DLY_TYPE'), 'Reverb': ('reverb', 'REVERB_TYPE')}


def devices(boards=None):
    boards = boards or B
    for bd, (slot, tp) in SLOT.items():
        body = boards[bd]['body']
        for m in re.finditer(r'<figure class="card">(.*?)<figcaption><div class="ct">([^<]*)</div>', body, re.S):
            name = html.unescape(m.group(2)); t = opts(tp).index(name)
            yield bd, slot, t, name, m.group(1)


if __name__ == '__main__':
    for bd, slot, t, name, dev in devices():
        kl = [html.unescape(x).strip() for x in re.findall(r'<div class="kl"[^>]*>(.*?)</div>', dev)]
        ml = [html.unescape(x).strip() for x in re.findall(r'<div class="ml"[^>]*>(.*?)</div>', dev)]
        ps = params(slot, t); pl = {nice(i): i for i in ps}
        miss = [x for x in kl + ml if x not in pl]
        unused = [n for n in pl if n not in kl + ml]
        print(f'{name:14} k={len(kl)} s={len(ml)} p={len(ps)} | NOMATCH {miss} | UNUSED {unused}')
