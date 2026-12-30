#!/usr/bin/env python3
"""lrtemplate2xmp.py - convert an old Lightroom .lrtemplate develop preset to .xmp
for the Magic Lantern R8 `looks` module (ML/LOOKS/*.XMP).

Only scalar settings + the ToneCurve lists are copied. Local corrections
(masks/gradients) cannot go into a colour table; their presence is kept as an
empty crs:GradientBasedCorrections element so the module reports them as left out.
"""
import re, sys, uuid

# ---- tiny parser for the Lua-like table in .lrtemplate ----
TOK = re.compile(r'\s*(?:(?P<str>"(?:[^"\\]|\\.)*")|(?P<num>-?\d+(?:\.\d+)?)|'
                 r'(?P<ident>[A-Za-z_]\w*)|(?P<p>[{}=,]))')

def tokenize(s):
    pos = 0
    out = []
    while pos < len(s):
        m = TOK.match(s, pos)
        if not m:
            if s[pos:].strip() == '': break
            raise ValueError('bad char at %d: %r' % (pos, s[pos:pos+20]))
        pos = m.end()
        out.append((m.lastgroup, m.group(m.lastgroup)))
    return out

class P:
    def __init__(self, toks): self.t = toks; self.i = 0
    def peek(self): return self.t[self.i] if self.i < len(self.t) else (None, None)
    def next(self): v = self.t[self.i]; self.i += 1; return v
    def eat(self, s):
        k, v = self.next()
        if v != s: raise ValueError('expected %r got %r' % (s, v))
    def table(self):
        self.eat('{')
        lst, d = [], False   # if d: dict mode
        while True:
            k, v = self.peek()
            if v == '}': self.next(); break
            if k == 'ident' and self.i + 1 < len(self.t) and self.t[self.i+1][1] == '=':
                self.next(); self.eat('='); d = True
                val = self.value()
                lst.append((v, val))
            else:
                lst.append(self.value())
            if self.peek()[1] == ',': self.next()
        return dict(lst) if d else lst
    def value(self):
        k, v = self.next()
        if k == 'str': return v[1:-1].replace('\\"', '"').replace('\\\\', '\\')
        if k == 'num': return float(v) if '.' in v else int(v)
        if k == 'ident':
            if v == 'true': return True
            if v == 'false': return False
            return v
        if v == '{': self.i -= 1; return self.table()
        raise ValueError('value? %r' % v)

def parse(path):
    s = open(path, encoding='utf-8-sig').read()
    s = re.sub(r'^\s*s\s*=\s*', '', s, count=1)
    return P(tokenize(s)).table()

# ---- what look_xmp.c understands ----
FIELDS = """Exposure2012 Contrast2012 Highlights2012 Shadows2012 Whites2012 Blacks2012
Vibrance Saturation ParametricShadows ParametricDarks ParametricLights ParametricHighlights
ParametricShadowSplit ParametricMidtoneSplit ParametricHighlightSplit
SplitToningShadowHue ColorGradeMidtoneHue SplitToningHighlightHue ColorGradeGlobalHue
SplitToningShadowSaturation ColorGradeMidtoneSat SplitToningHighlightSaturation ColorGradeGlobalSat
ColorGradeShadowLum ColorGradeMidtoneLum ColorGradeHighlightLum ColorGradeGlobalLum
ColorGradeBlending SplitToningBalance RedHue RedSaturation GreenHue GreenSaturation BlueHue BlueSaturation
ShadowTint WhiteBalance Temperature Tint ConvertToGrayscale CameraProfile ProcessVersion
Clarity2012 Texture Dehaze GrainAmount PostCropVignetteAmount
IncrementalTemperature IncrementalTint Profile Name""".split()
BANDS = ['HueAdjustment', 'SaturationAdjustment', 'LuminanceAdjustment', 'GrayMixer']
COLORS = ['Red', 'Orange', 'Yellow', 'Green', 'Aqua', 'Blue', 'Purple', 'Magenta']
und = set(FIELDS) | {b + c for b in BANDS for c in COLORS}

CURVES = ['ToneCurvePV2012', 'ToneCurvePV2012Red', 'ToneCurvePV2012Green', 'ToneCurvePV2012Blue']
MASKS = ['GradientBasedCorrections', 'CircularGradientBasedCorrections', 'PaintBasedCorrections',
         'RetouchAreas', 'RetouchInfo']

def esc(v):
    return str(v).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')

def convert(src, dst, xmp_uid):
    root = parse(src)
    st = root['value']['settings']
    title = root.get('title') or root.get('internalName') or ''
    attrs, curves, masks = [], [], []
    for k, v in st.items():
        if k in CURVES and isinstance(v, list):
            pts = [f'{int(v[i])}, {int(v[i+1])}' for i in range(0, len(v) - 1, 2)]
            if pts: curves.append((k, pts))
        elif k in MASKS and isinstance(v, list):
            masks.append(k)
        elif k in und and not isinstance(v, (dict, list)):
            if isinstance(v, bool): v = 'True' if v else 'False'
            attrs.append((k, v))
    lines = ['<x:xmpmeta xmlns:x="adobe:ns:meta/">',
             ' <rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">',
             '  <rdf:Description rdf:about=""',
             '    xmlns:crs="http://ns.adobe.com/camera-raw-settings/1.0/"',
             '   crs:PresetType="Normal"',
             f'   crs:UUID="{xmp_uid}"',
             '   crs:SupportsAmount="True" crs:SupportsColor="True" crs:SupportsMonochrome="True"',
             '   crs:HasSettings="True"']
    for k, v in attrs:
        lines.append(f'   crs:{k}="{esc(v)}"')
    lines.append('  >')
    if title:
        lines += ['   <dc:title xmlns:dc="http://purl.org/dc/elements/1.1/">',
                  '    <rdf:Alt><rdf:li xml:lang="x-default">' + esc(title) + '</rdf:li></rdf:Alt>',
                  '   </dc:title>']
    for k, pts in curves:
        lines.append(f'   <crs:{k}><rdf:Seq>' + ''.join(f'<rdf:li>{p}</rdf:li>' for p in pts) + f'</rdf:Seq></crs:{k}>')
    for k in masks:
        lines.append(f'   <crs:{k}><rdf:Seq/></crs:{k}>')
    lines += ['  </rdf:Description>', ' </rdf:RDF>', '</x:xmpmeta>', '']
    open(dst, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines))
    return title, len(attrs), sum(len(p) for _, p in curves), len(masks)

if __name__ == '__main__':
    for i, (src, dst) in enumerate(zip(sys.argv[1::2], sys.argv[2::2])):
        t, n, nc, nm = convert(src, dst, uuid.uuid5(uuid.NAMESPACE_URL, 'ml-look:' + src).hex.upper())
        print(f'{dst}: {t!r} attrs={n} curvepts={nc} masks={nm}')
