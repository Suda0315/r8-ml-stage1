#!/usr/bin/env python3
"""Verify Chinese strings in built binaries and render a BMP preview from real glyph data."""
import json
import os
import re
import struct

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(REPO, 'magic-lantern-r8_build150', 'src')
CARD = os.path.join(REPO, 'stage1-verified', 'R8_150_SD_CARD_zh')
W = H = 28


def parse_literals():
    text = open(os.path.join(SRC, 'ml_i18n_str.h'), encoding='utf-8').read()
    out = {}
    for name, lit, zh in re.findall(r'#define (CN_\w+) (.*?)\s+/\* (.*?) \*/', text):
        b = bytearray()
        for part in re.findall(r'"((?:[^"\\]|\\.)*)"', lit):
            i = 0
            while i < len(part):
                if part[i] == '\\' and i + 3 < len(part) and part[i + 1] == 'x':
                    b.append(int(part[i + 2:i + 4], 16))
                    i += 4
                elif part[i] == '\\' and i + 1 < len(part):
                    b.append(ord(part[i + 1]))
                    i += 2
                else:
                    b.append(ord(part[i]))
                    i += 1
        out[name] = (bytes(b), zh)
    return out


def parse_glyphs():
    text = open(os.path.join(SRC, 'ml_cjk_glyphs.h'), encoding='utf-8').read()
    glyphs = {}
    for slot, ch, body in re.findall(r'/\* 0x([0-9a-f]{2}) ([^ ]*) \*/ \{(.*?)\n    \}', text, re.S):
        b = bytes(int(x, 16) for x in re.findall(r'0x([0-9a-f]{2})', body))
        glyphs[int(slot, 16)] = (ch, b)
    return glyphs


def verify(literals):
    bins = {
        'autoexec.bin': open(os.path.join(CARD, 'autoexec.bin'), 'rb').read(),
        'fsgui.mo': open(os.path.join(CARD, 'ML', 'MODULES', 'fsgui.mo'), 'rb').read(),
    }
    hit = 0
    miss = []
    for name, (b, zh) in literals.items():
        found = any(b in d for d in bins.values())
        if found:
            hit += 1
        else:
            miss.append(name)
    print('literals in binaries: %d/%d' % (hit, len(literals)))
    if miss:
        print('not found:', ', '.join(miss))


def render_preview(literals, glyphs):
    """Render a 720x480 camera-menu mock using the exact compiled glyph bitmaps."""
    CW, CH = 720, 480
    # BGR bottom-up BMP
    img = bytearray(CW * CH * 3)
    def px(x, y, color):
        if 0 <= x < CW and 0 <= y < CH:
            o = ((CH - 1 - y) * CW + x) * 3
            img[o:o + 3] = bytes(color)

    def rect(x0, y0, w, h, color):
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                px(x, y, color)

    def slot_of(c):
        if c >= 0x81:
            return c - 0x80
        if c == 0x7F:
            return 128
        if 0x01 <= c <= 0x08:
            return 128 + c
        if c in (0x0B, 0x0C):
            return 126 + c
        if 0x0E <= c <= 0x1F:
            return 125 + c
        return 0

    def draw_glyph(idx, x, y, color):
        if idx not in glyphs:
            return W
        _, b = glyphs[idx]
        for yy in range(H):
            for xx in range(W):
                if b[yy * 4 + xx // 8] & (1 << (xx % 8)):
                    px(x + xx, y + yy, color)
        return W

    def draw_ascii(ch, x, y, color):
        # simple 5x7 font for the few ASCII chars in the preview
        FONT5 = {
            'A': ["01110","10001","10001","11111","10001","10001","10001"],
            'C': ["01110","10001","10000","10000","10000","10001","01110"],
            'D': ["11110","10001","10001","10001","10001","10001","11110"],
            'E': ["11111","10000","10000","11110","10000","10000","11111"],
            'F': ["11111","10000","10000","11110","10000","10000","10000"],
            'I': ["11111","00100","00100","00100","00100","00100","11111"],
            'L': ["10000","10000","10000","10000","10000","10000","11111"],
            'M': ["10001","11011","10101","10101","10001","10001","10001"],
            'N': ["10001","11001","10101","10011","10001","10001","10001"],
            'O': ["01110","10001","10001","10001","10001","10001","01110"],
            'P': ["11110","10001","10001","11110","10000","10000","10000"],
            'Q': ["01110","10001","10001","10001","10101","10010","01101"],
            'S': ["01111","10000","10000","01110","00001","00001","11110"],
            'T': ["11111","00100","00100","00100","00100","00100","00100"],
            'U': ["10001","10001","10001","10001","10001","10001","01110"],
            'V': ["10001","10001","10001","10001","10001","01010","00100"],
            'W': ["10001","10001","10001","10101","10101","11011","10001"],
            'X': ["10001","10001","01010","00100","01010","10001","10001"],
            '.': ["00000","00000","00000","00000","00000","01100","01100"],
            ' ': ["00000"]*7,
        }
        rows = FONT5.get(ch.upper(), ["00000"]*7)
        for yy, row in enumerate(rows):
            for xx, bit in enumerate(row):
                if bit == '1':
                    px(x + xx*2, y + yy*3, color)
                    px(x + xx*2 + 1, y + yy*3, color)
        return 14

    WHITE = (255, 255, 255)
    AMBER = (60, 170, 240)     # BGR amber-orange
    GREY = (120, 120, 120)
    rect(0, 0, CW, CH, (10, 10, 10))
    rect(0, 0, CW, 44, AMBER)
    rect(0, 436, CW, 44, AMBER)

    def draw_str(raw, x, y, color):
        for b in raw:
            sl = slot_of(b)
            if sl:
                x += draw_glyph(sl, x, y, color)
            else:
                x += draw_ascii(chr(b), x, y + 7, color)
        return x

    # header: 拍摄设置
    draw_str(literals['CN_SHOOT_PREFERENCES'][0], 28, 6, (10, 10, 10))
    # menu rows with Chinese names + values
    rows = [
        ('CN_FILM_SIM', 'CN_ON'),
        ('CN_REALTIME_3D_LUT', 'CN_ON'),
        ('CN_PRESET_LOOKS', 'CN_OFF'),
        ('CN_POSITION', 'CN_TOP_RIGHT'),
        ('CN_FOLDER', 'CN_FAILED'),
        ('CN_NOT_WHILE_RECORDING', 'CN_WAIT'),
    ]
    for i, (k, v) in enumerate(rows):
        y = 64 + i * 58
        if k not in literals or v not in literals:
            continue
        sel = (i == 1)
        rect(18, y, CW - 36, 50, (48, 48, 48) if sel else (22, 22, 22))
        if sel:
            rect(18, y, 6, 50, AMBER)
        draw_str(literals[k][0], 36, y + 10, AMBER if sel else WHITE)
        draw_str(literals[v][0], 590, y + 10, GREY)

    draw_str(literals['CN_FSGUI_HINT'][0], 24, 442, (10, 10, 10))

    path = os.path.join(REPO, 'docs', 'i18n_preview.bmp')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    hdr = struct.pack('<2sIHHI', b'BM', 54 + len(img), 0, 0, 54)
    dib = struct.pack('<IiiHHIIiiII', 40, CW, CH, 1, 24, 0, len(img), 2835, 2835, 0, 0)
    with open(path, 'wb') as f:
        f.write(hdr + dib + img)
    print('preview:', path)


if __name__ == '__main__':
    literals = parse_literals()
    glyphs = parse_glyphs()
    verify(literals)
    render_preview(literals, glyphs)
