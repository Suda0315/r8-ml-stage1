#!/usr/bin/env python3
"""Generate 1-byte CJK glyph table + Chinese display strings for R8 Magic Lantern.

Usage: python tools/gen_i18n.py
Inputs: tools/zh_map.json
Outputs: src/ml_cjk_glyphs.h, src/ml_i18n_str.h, src/ml_i18n_lookup.h
"""
import ctypes
import json
import os
import re
from ctypes import wintypes

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(REPO, 'magic-lantern-r8_build150', 'src')
W = H = 28
STRIDE = 4          # 32 bits per row, matches argnor23/argnor32 RBF stride
BYTES_PER_GLYPH = STRIDE * H
SLOT_FIRST = 0x80
SLOT_COUNT = 128    # 0x80 = blank/undefined, 0x81..0xFF = 127 CJK chars

# ---- Windows GDI: render glyph into 32bpp top-down DIB ----
class LOGFONTW(ctypes.Structure):
    _fields_ = [('lfHeight', wintypes.LONG), ('lfWidth', wintypes.LONG),
                ('lfEscapement', wintypes.LONG), ('lfOrientation', wintypes.LONG),
                ('lfWeight', wintypes.LONG), ('lfItalic', wintypes.BYTE),
                ('lfUnderline', wintypes.BYTE), ('lfStrikeOut', wintypes.BYTE),
                ('lfCharSet', wintypes.BYTE), ('lfOutPrecision', wintypes.BYTE),
                ('lfClipPrecision', wintypes.BYTE), ('lfQuality', wintypes.BYTE),
                ('lfPitchAndFamily', wintypes.BYTE), ('lfFaceName', wintypes.WCHAR * 32)]

class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [('biSize', wintypes.DWORD), ('biWidth', wintypes.LONG),
                ('biHeight', wintypes.LONG), ('biPlanes', wintypes.WORD),
                ('biBitCount', wintypes.WORD), ('biCompression', wintypes.DWORD),
                ('biSizeImage', wintypes.DWORD), ('biXPelsPerMeter', wintypes.LONG),
                ('biYPelsPerMeter', wintypes.LONG), ('biClrUsed', wintypes.DWORD),
                ('biClrImportant', wintypes.DWORD)]

class BITMAPINFO(ctypes.Structure):
    _fields_ = [('bmiHeader', BITMAPINFOHEADER), ('bmiColors', wintypes.DWORD * 3)]

gdi = ctypes.windll.gdi32
gdi.CreateCompatibleDC.argtypes = [wintypes.HDC]
gdi.CreateCompatibleDC.restype = wintypes.HDC
gdi.CreateFontIndirectW.argtypes = [ctypes.POINTER(LOGFONTW)]
gdi.CreateFontIndirectW.restype = wintypes.HFONT
gdi.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
gdi.SelectObject.restype = wintypes.HGDIOBJ
gdi.CreateDIBSection.argtypes = [wintypes.HDC, ctypes.POINTER(BITMAPINFO),
                                 wintypes.UINT, ctypes.POINTER(ctypes.c_void_p),
                                 wintypes.HANDLE, wintypes.DWORD]
gdi.CreateDIBSection.restype = wintypes.HBITMAP
gdi.SetBkColor.argtypes = [wintypes.HDC, wintypes.COLORREF]
gdi.SetTextColor.argtypes = [wintypes.HDC, wintypes.COLORREF]
gdi.TextOutW.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int,
                         wintypes.LPCWSTR, ctypes.c_int]
gdi.DeleteObject.argtypes = [wintypes.HGDIOBJ]
gdi.DeleteDC.argtypes = [wintypes.HDC]

def render_glyph(ch, face='SimHei', size=-25):
    bi = BITMAPINFO()
    bi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bi.bmiHeader.biWidth = W
    bi.bmiHeader.biHeight = -H   # top-down
    bi.bmiHeader.biPlanes = 1
    bi.bmiHeader.biBitCount = 32
    hdc = gdi.CreateCompatibleDC(0)
    lf = LOGFONTW()
    lf.lfHeight = size
    lf.lfWeight = 400
    lf.lfCharSet = 134           # GB2312_CHARSET
    lf.lfFaceName = face
    hf = gdi.CreateFontIndirectW(ctypes.byref(lf))
    oldf = gdi.SelectObject(hdc, hf)
    ptr = ctypes.c_void_p()
    hbmp = gdi.CreateDIBSection(hdc, ctypes.byref(bi), 0, ctypes.byref(ptr), None, 0)
    oldb = gdi.SelectObject(hdc, hbmp)
    gdi.SetBkColor(hdc, 0)
    gdi.SetTextColor(hdc, 0xFFFFFF)
    gdi.TextOutW(hdc, 1, 1, ch, 1)
    data = ctypes.string_at(ptr.value, W * H * 4)
    out = bytearray(BYTES_PER_GLYPH)
    for y in range(H):
        for x in range(W):
            if data[(y * W + x) * 4 + 2] > 127:   # R channel
                out[y * STRIDE + x // 8] |= (1 << (x % 8))
    gdi.SelectObject(hdc, oldb)
    gdi.SelectObject(hdc, oldf)
    gdi.DeleteObject(hbmp)
    gdi.DeleteObject(hf)
    gdi.DeleteDC(hdc)
    return bytes(out)

def c_escape_ascii(s):
    return s.replace('\\', '\\\\').replace('"', '\\"')

def encode(s, slot_of):
    """Encode str to C string literal with 1-byte CJK slots; split around \\xNN."""
    parts = []
    buf = []
    for ch in s:
        if ord(ch) < 128:
            buf.append(c_escape_ascii(ch))
        else:
            if buf:
                parts.append('"' + ''.join(buf) + '"')
                buf = []
            parts.append('"\\x%02x"' % slot_of[ch])
    if buf:
        parts.append('"' + ''.join(buf) + '"')
    return ' '.join(parts)

def macro_name(key):
    name = re.sub(r'[^A-Za-z0-9]+', '_', key).upper().strip('_')
    if name and name[0].isdigit():
        name = 'CN_' + name
    return 'CN_' + name

def main():
    with open(os.path.join(REPO, 'tools', 'zh_map.json'), encoding='utf-8') as f:
        zmap = json.load(f)

    all_zh = []
    seen = set()
    for section in zmap.values():
        for s in section.values():
            for ch in s:
                if ord(ch) >= 128 and ch not in seen:
                    seen.add(ch)
                    all_zh.append(ch)
    if len(all_zh) > SLOT_COUNT - 1:
        raise SystemExit('Too many CJK chars: %d > %d' % (len(all_zh), SLOT_COUNT - 1))
    slot_of = {ch: SLOT_FIRST + 1 + i for i, ch in enumerate(all_zh)}
    print('CJK chars:', len(all_zh), 'slots: 0x81..0x%02x' % (SLOT_FIRST + len(all_zh)))

    # 1) glyph table
    glyph_lines = [
        '/* Auto-generated by tools/gen_i18n.py - do not edit by hand. */',
        '#ifndef ML_CJK_GLYPHS_H',
        '#define ML_CJK_GLYPHS_H',
        '',
        '#define ML_CJK_WIDTH  %d' % W,
        '#define ML_CJK_HEIGHT %d' % H,
        '#define ML_CJK_STRIDE %d' % STRIDE,
        '#define ML_CJK_SLOT_COUNT %d' % SLOT_COUNT,
        '',
        '/* 1-byte pseudo-encoded CJK glyphs, LSB-first bit rows (same as RBF). */',
        'static const unsigned char ml_cjk_glyphs[ML_CJK_SLOT_COUNT][%d] = {' % BYTES_PER_GLYPH,
    ]
    for slot in range(SLOT_COUNT):
        ch = all_zh[slot - 1] if 1 <= slot <= len(all_zh) else ' '
        glyph = render_glyph(ch) if ch != ' ' else bytes(BYTES_PER_GLYPH)
        glyph_lines.append('    /* 0x%02x %s */ {' % (slot, ch))
        for row in range(0, BYTES_PER_GLYPH, STRIDE):
            glyph_lines.append('        ' + ', '.join('0x%02x' % b for b in glyph[row:row + STRIDE]) + ',')
        glyph_lines.append('    },')
    glyph_lines += ['};', '', '#endif', '']
    with open(os.path.join(SRC, 'ml_cjk_glyphs.h'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(glyph_lines))

    # 2) string macros for modules
    str_lines = [
        '/* Auto-generated by tools/gen_i18n.py - do not edit by hand. */',
        '#ifndef ML_I18N_STR_H',
        '#define ML_I18N_STR_H',
        '',
    ]
    seen_macro = set()
    for section in zmap.values():
        for key, zh in section.items():
            macro = macro_name(key)
            if macro in seen_macro:
                continue
            seen_macro.add(macro)
            str_lines.append('#define %s %s  /* %s */' % (macro, encode(zh, slot_of), zh))
    str_lines += ['', '#endif', '']
    with open(os.path.join(SRC, 'ml_i18n_str.h'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(str_lines))

    # 3) display-name lookup for menu.c
    lookup_lines = [
        '/* Auto-generated by tools/gen_i18n.py - do not edit by hand. */',
        '#ifndef ML_I18N_LOOKUP_H',
        '#define ML_I18N_LOOKUP_H',
        '#include "ml_i18n_str.h"',
        '',
        'static const char* ml_i18n_lookup(const char* en)',
        '{',
    ]
    pairs = []
    seen_key = set()
    for section in zmap.values():
        for key, zh in section.items():
            if key in seen_key:
                continue
            seen_key.add(key)
            pairs.append((key, macro_name(key)))
    for key, macro in pairs:
        lookup_lines.append('    if (streq(en, "%s")) return %s;' % (c_escape_ascii(key), macro))
    lookup_lines += ['    return en;', '}', '', '#endif', '']
    with open(os.path.join(SRC, 'ml_i18n_lookup.h'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lookup_lines))
    print('Generated %d string macros, %d lookup entries' % (len(seen_macro), len(pairs)))

if __name__ == '__main__':
    main()
