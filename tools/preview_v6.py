#!/usr/bin/env python3
"""Approximate render of the v6 Sidebar menu layout (for visual check only).

Mirrors the coordinates used in src/menu_sidebar_r.c when menu_style == 1:
top tab bar, breadcrumb + back hint, rounded card, 6 rows, amber selected row.
Usage: python tools/preview_v6.py  ->  docs/ui_v6_preview.png
"""
import os, re
from PIL import Image, ImageDraw, ImageFont

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HDR = os.path.join(REPO, 'magic-lantern-r8_build150', 'src', 'ml_icons.h')

# Light (white) scheme (index 5) of mui_schemes
C = dict(bg=0xfaf9f7, side=0xf2f0ec, sel=0xf1f0ed, text=0x1c1b19, muted=0x9a958c,
         accent=0xc4882b, sel_text=0x141312, sel_val=0xc4882b, panel=0xffffff,
         line=0xe4e1da)

def rgb(v):
    return ((v >> 16) & 255, (v >> 8) & 255, v & 255)

def load_icons():
    s = open(HDR, encoding='utf-8').read()
    body = re.search(r'ml_icon_bits\[[^\]]*\]\[72\] = \{(.*?)\n\};', s, re.S).group(1)
    blocks = re.findall(r'\{(.*?)\}', body, re.S)
    out = []
    for b in blocks:
        vals = [int(x, 16) for x in re.findall(r'0x[0-9A-Fa-f]{2}', b)]
        out.append(vals)
    return out

ICONS = {1: 'film', 2: 'filter', 3: 'lut', 4: 'batt', 5: 'wb', 6: 'ok', 7: 'wait', 8: 'fail'}
BITS = load_icons()

def draw_icon(img, x, y, icon_id, color):
    px = img.load()
    bits = BITS[icon_id - 1]
    col = rgb(color)
    for row in range(24):
        for cx in range(24):
            byte = bits[row * 3 + cx // 8]
            if byte & (0x80 >> (cx % 8)):
                if 0 <= x + cx < img.width and 0 <= y + row < img.height:
                    px[x + cx, y + row] = col

def font(sz):
    return ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', sz)

F23 = font(23)
F28 = font(28)

def main():
    W, H = 720, 480
    img = Image.new('RGB', (W, H), rgb(C['bg']))
    d = ImageDraw.Draw(img)

    # --- tab bar (y 0..49) ---
    tabs = [('叠加', 4), ('视频', 3), ('胶片', 1)]
    slotw = 176
    x0 = (W - len(tabs) * slotw) // 2
    d.line([(0, 49), (719, 49)], fill=rgb(C['line']))
    for i, (name, icon) in enumerate(tabs):
        sel = i == 2
        fg = C['accent'] if sel else C['muted']
        tw = d.textlength(name, font=F23)
        cw = 24 + 8 + int(tw)
        cx = x0 + i * slotw + (slotw - cw) // 2
        ux = cx
        draw_icon(img, cx, 11, icon, fg)
        cx += 24 + 8
        d.text((cx, 11), name, font=F23, fill=rgb(fg))
        if sel:
            d.rectangle([ux, 46, ux + cw - 1, 49], fill=rgb(C['accent']))

    # --- breadcrumb (y 54) ---
    d.text((38, 54), '胶片', font=F23, fill=rgb(C['muted']))
    hint = 'MENU 返回'
    hw = d.textlength(hint, font=F23)
    d.text((694 - hw, 54), hint, font=F23, fill=rgb(C['muted']))

    # --- card ---
    cx0, cy0, cw_, ch = 18, 80, 684, 332
    cut = [5, 3, 2, 1, 1, 0, 0, 0]
    d.rectangle([cx0, cy0 + 8, cx0 + cw_ - 1, cy0 + ch - 9], fill=rgb(C['panel']))
    for i, c in enumerate(cut):
        d.rectangle([cx0 + c, cy0 + i, cx0 + cw_ - 1 - c, cy0 + i], fill=rgb(C['panel']))
        d.rectangle([cx0 + c, cy0 + ch - 1 - i, cx0 + cw_ - 1 - c, cy0 + ch - 1 - i], fill=rgb(C['panel']))
    lc = rgb(C['line'])
    d.line([(cx0, cy0 + 8), (cx0, cy0 + ch - 9)], fill=lc)
    d.line([(cx0 + cw_ - 1, cy0 + 8), (cx0 + cw_ - 1, cy0 + ch - 9)], fill=lc)
    d.line([(cx0 + 5, cy0), (cx0 + cw_ - 6, cy0)], fill=lc)
    d.line([(cx0 + 5, cy0 + ch - 1), (cx0 + cw_ - 6, cy0 + ch - 1)], fill=lc)
    for i, c in enumerate(cut):
        for px_, py_ in ((cx0 + c, cy0 + i), (cx0 + cw_ - 1 - c, cy0 + i),
                         (cx0 + c, cy0 + ch - 1 - i), (cx0 + cw_ - 1 - c, cy0 + ch - 1 - i)):
            d.point((px_, py_), fill=lc)

    # --- rows (y 84 + i*54) ---
    rows = [('胶片架', 'LUNA_IN1', 1),
            ('预设滤镜', '7 个', 2),
            ('白平衡', '自动', 5),
            ('强度', '100%', 0)]
    for i, (name, val, icon) in enumerate(rows):
        y = 84 + i * 54
        sel = i == 0
        if sel:
            d.rounded_rectangle([26, y + 1, 26 + 668 - 1, y + 1 + 52 - 1], radius=3, fill=rgb(C['sel']))
            d.rectangle([33, y + 9, 35, y + 9 + 36 - 1], fill=rgb(C['accent']))
        if icon:
            draw_icon(img, 40, y + 15, icon, C['accent'] if sel else C['muted'])
        nf = C['sel_text'] if sel else C['text']
        vf = C['sel_val'] if sel else C['accent']
        d.text((68, y + 2), name, font=F28, fill=rgb(nf))
        d.text((68, y + 2 + 28), val, font=F23, fill=rgb(vf))

    # --- footer ---
    d.line([(0, 422), (719, 422)], fill=rgb(C['line']))
    d.text((10, 427), 'Select a film look from the rack', font=F23, fill=rgb(C['text']))
    d.text((10, 452), 'SET opens the rack, MENU goes back', font=F23, fill=rgb(C['muted']))

    out = os.path.join(REPO, 'docs', 'ui_v6_preview.png')
    img.save(out)
    print('wrote', out)

if __name__ == '__main__':
    main()
