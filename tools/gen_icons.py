#!/usr/bin/env python3
"""Generate src/ml_icons.h: monochrome 24x24 1bpp icons for the ML menu.

Rasterises simple geometric shapes (same shapes as the design mock) into a
24x24 bitmap, 3 bytes per row, MSB first.  Run from anywhere:

    python tools/gen_icons.py

Writes ../magic-lantern-r8_build150/src/ml_icons.h and prints an ASCII preview.
"""
import math
import os

W = H = 24


def dist_seg(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0:
        return ((px - x1) ** 2 + (py - y1) ** 2) ** 0.5
    t = ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)
    t = max(0.0, min(1.0, t))
    qx, qy = x1 + t * dx, y1 + t * dy
    return ((px - qx) ** 2 + (py - qy) ** 2) ** 0.5


def seg(pixels, x1, y1, x2, y2, w=1.0):
    for y in range(H):
        for x in range(W):
            if dist_seg(x + 0.5, y + 0.5, x1, y1, x2, y2) <= w:
                pixels.add((x, y))


def circle(pixels, cx, cy, r, w=1.0, fill=False):
    for y in range(H):
        for x in range(W):
            d = ((x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2) ** 0.5
            if (d <= r + w * 0.5) if fill else (abs(d - r) <= w * 0.5):
                pixels.add((x, y))


def rect_fill(pixels, x0, y0, x1, y1):
    for y in range(H):
        for x in range(W):
            if x0 <= x + 0.5 <= x1 and y0 <= y + 0.5 <= y1:
                pixels.add((x, y))


def icon_film():
    p = set()
    circle(p, 12, 12, 8.0, 1.8)
    circle(p, 12, 12, 2.4, 1.6)
    seg(p, 12, 4.0, 12, 9.6, 1.0)
    seg(p, 12, 14.4, 12, 20.0, 1.0)
    seg(p, 4.0, 12, 9.6, 12, 1.0)
    seg(p, 14.4, 12, 20.0, 12, 1.0)
    return p


def icon_filter():
    p = set()
    circle(p, 8.0, 8.5, 5.0, 1.8)
    circle(p, 16.0, 8.5, 5.0, 1.8)
    circle(p, 12.0, 15.0, 5.0, 1.8)
    return p


def icon_lut():
    p = set()
    top, ul, ur, ll, lr, bot = (12, 3), (4, 7.5), (20, 7.5), (4, 16.5), (20, 16.5), (12, 21)
    for a, b in ((top, ur), (ur, lr), (lr, bot), (bot, ll), (ll, ul), (ul, top)):
        seg(p, a[0], a[1], b[0], b[1], 1.0)
    seg(p, ul[0], ul[1], 12, 12, 1.0)
    seg(p, ur[0], ur[1], 12, 12, 1.0)
    seg(p, 12, 12, 12, 21, 1.0)
    return p


def icon_batt():
    p = set()
    for a, b in (((3, 7), (18, 7)), ((18, 7), (18, 17)), ((18, 17), (3, 17)), ((3, 17), (3, 7))):
        seg(p, a[0], a[1], b[0], b[1], 1.0)
    seg(p, 20.8, 10.5, 20.8, 13.5, 1.0)
    rect_fill(p, 6.0, 10.5, 11.0, 13.5)
    return p


def icon_wb():
    p = set()
    circle(p, 12, 12, 4.0, 1.8)
    for x1, y1, x2, y2 in ((12, 2.5, 12, 5.2), (12, 18.8, 12, 21.5),
                           (2.5, 12, 5.2, 12), (18.8, 12, 21.5, 12),
                           (5.0, 5.0, 6.9, 6.9), (17.1, 17.1, 19.0, 19.0),
                           (19.0, 5.0, 17.1, 6.9), (6.9, 17.1, 5.0, 19.0)):
        seg(p, x1, y1, x2, y2, 1.0)
    return p


def icon_ok():
    p = set()
    seg(p, 4.5, 12.5, 9.5, 17.5, 1.2)
    seg(p, 9.5, 17.5, 19.5, 6.5, 1.2)
    return p


def icon_wait():
    p = set()
    seg(p, 6.5, 3.0, 17.5, 3.0, 1.0)
    seg(p, 6.5, 21.0, 17.5, 21.0, 1.0)
    for y in range(H):
        yy = y + 0.5
        if yy < 3 or yy > 21:
            continue
        t = abs(yy - 12.0) / 9.0
        half = 4.6 * t * t + 0.6
        for x in range(W):
            xx = x + 0.5
            if abs(abs(xx - 12.0) - half) <= 1.0:
                p.add((x, y))
    return p


def icon_fail():
    p = set()
    seg(p, 6.5, 6.5, 17.5, 17.5, 1.2)
    seg(p, 17.5, 6.5, 6.5, 17.5, 1.2)
    return p


def icon_curve():
    p = set()
    seg(p, 4.0, 3.5, 4.0, 20.0, 1.0)
    seg(p, 4.0, 20.0, 20.5, 20.0, 1.0)
    seg(p, 5.5, 16.8, 8.5, 14.2, 1.1)
    seg(p, 8.5, 14.2, 11.5, 10.6, 1.1)
    seg(p, 11.5, 10.6, 15.0, 8.4, 1.1)
    seg(p, 15.0, 8.4, 19.0, 7.4, 1.1)
    return p


def icon_file():
    p = set()
    seg(p, 6.0, 3.0, 13.0, 3.0, 1.0)
    seg(p, 13.0, 3.0, 18.0, 8.0, 1.0)
    seg(p, 18.0, 8.0, 18.0, 21.0, 1.0)
    seg(p, 18.0, 21.0, 6.0, 21.0, 1.0)
    seg(p, 6.0, 21.0, 6.0, 3.0, 1.0)
    seg(p, 13.0, 3.0, 13.0, 8.0, 0.9)
    seg(p, 13.0, 8.0, 18.0, 8.0, 0.9)
    seg(p, 9.0, 12.0, 15.0, 12.0, 0.9)
    seg(p, 9.0, 15.5, 15.0, 15.5, 0.9)
    seg(p, 9.0, 18.5, 13.0, 18.5, 0.9)
    return p


def _arc(p, cx, cy, r, a0, a1, w=1.0):
    for y in range(H):
        for x in range(W):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            d = (dx * dx + dy * dy) ** 0.5
            if abs(d - r) > w:
                continue
            a = math.degrees(math.atan2(dy, dx)) % 360.0
            if a0 <= a1:
                ok = a0 <= a <= a1
            else:
                ok = a >= a0 or a <= a1
            if ok:
                p.add((x, y))


def icon_refresh():
    p = set()
    _arc(p, 12.0, 12.0, 6.6, 300.0, 200.0, 1.0)
    # arrow head at the 200-degree end (pointing clockwise)
    tip = (12.0 + 6.6 * math.cos(math.radians(200)), 12.0 + 6.6 * math.sin(math.radians(200)))
    seg(p, tip[0], tip[1], tip[0] + 1.2, tip[1] - 4.4, 1.1)
    seg(p, tip[0], tip[1], tip[0] + 4.4, tip[1] - 1.2, 1.1)
    return p


def icon_grain():
    p = set()
    dots = [(7.0, 6.5, 1.3), (12.5, 4.5, 1.1), (17.5, 8.0, 1.4),
            (5.5, 12.5, 1.1), (11.0, 11.5, 1.5), (17.0, 13.5, 1.1),
            (8.0, 17.5, 1.4), (13.5, 18.0, 1.1), (18.5, 18.5, 1.3)]
    for cx, cy, r in dots:
        circle(p, cx, cy, r, 0.5, fill=True)
    return p


def icon_button():
    p = set()
    seg(p, 7.0, 7.0, 17.0, 7.0, 1.0)
    seg(p, 7.0, 17.0, 17.0, 17.0, 1.0)
    seg(p, 5.0, 9.0, 5.0, 15.0, 1.0)
    seg(p, 19.0, 9.0, 19.0, 15.0, 1.0)
    seg(p, 5.0, 9.0, 7.0, 7.0, 1.0)
    seg(p, 17.0, 7.0, 19.0, 9.0, 1.0)
    seg(p, 19.0, 15.0, 17.0, 17.0, 1.0)
    seg(p, 7.0, 17.0, 5.0, 15.0, 1.0)
    circle(p, 12.0, 12.0, 1.9, 0.5, fill=True)
    return p


def icon_gear():
    p = set()
    circle(p, 12.0, 12.0, 5.6, 1.2)
    circle(p, 12.0, 12.0, 2.2, 0.8)
    for i in range(8):
        a = math.radians(i * 45.0)
        seg(p, 12 + 6.6 * math.cos(a), 12 + 6.6 * math.sin(a),
            12 + 8.8 * math.cos(a), 12 + 8.8 * math.sin(a), 0.9)
    return p


def icon_info():
    p = set()
    circle(p, 12.0, 12.0, 8.2, 1.3)
    circle(p, 12.0, 7.6, 1.2, 0.5, fill=True)
    seg(p, 12.0, 10.8, 12.0, 17.2, 1.1)
    return p


def icon_eye():
    p = set()
    for y in range(H):
        for x in range(W):
            u = (x + 0.5 - 12.0) / 10.0
            v = (y + 0.5 - 12.0) / 5.8
            d = (u * u + v * v) ** 0.5
            if abs(d - 1.0) < 0.085:
                p.add((x, y))
    circle(p, 12.0, 12.0, 2.4, 0.5, fill=True)
    return p


def icon_chart():
    p = set()
    seg(p, 3.0, 20.5, 21.0, 20.5, 1.0)
    seg(p, 4.0, 3.5, 4.0, 20.5, 1.0)
    rect_fill(p, 6.0, 13.5, 8.5, 20.0)
    rect_fill(p, 10.5, 9.0, 13.0, 20.0)
    rect_fill(p, 15.0, 5.5, 17.5, 20.0)
    return p


def icon_frame():
    p = set()
    seg(p, 5.0, 5.0, 19.0, 5.0, 1.0)
    seg(p, 5.0, 19.0, 19.0, 19.0, 1.0)
    seg(p, 5.0, 5.0, 5.0, 19.0, 1.0)
    seg(p, 19.0, 5.0, 19.0, 19.0, 1.0)
    rect_fill(p, 5.0, 5.0, 19.0, 7.0)
    rect_fill(p, 5.0, 17.0, 19.0, 19.0)
    return p


def icon_dot():
    p = set()
    circle(p, 12.0, 12.0, 2.6, 0.5, fill=True)
    return p


ICONS = [
    ("ML_ICON_FILM", "film", icon_film),
    ("ML_ICON_FILTER", "filter", icon_filter),
    ("ML_ICON_LUT", "lut", icon_lut),
    ("ML_ICON_BATT", "battery", icon_batt),
    ("ML_ICON_WB", "wb", icon_wb),
    ("ML_ICON_OK", "ok", icon_ok),
    ("ML_ICON_WAIT", "wait", icon_wait),
    ("ML_ICON_FAIL", "fail", icon_fail),
    ("ML_ICON_CURVE", "curve", icon_curve),
    ("ML_ICON_FILE", "file", icon_file),
    ("ML_ICON_REFRESH", "refresh", icon_refresh),
    ("ML_ICON_GRAIN", "grain", icon_grain),
    ("ML_ICON_BUTTON", "button", icon_button),
    ("ML_ICON_GEAR", "gear", icon_gear),
    ("ML_ICON_INFO", "info", icon_info),
    ("ML_ICON_EYE", "eye", icon_eye),
    ("ML_ICON_CHART", "chart", icon_chart),
    ("ML_ICON_FRAME", "frame", icon_frame),
    ("ML_ICON_DOT", "dot", icon_dot),
]


def to_rows(pixels):
    rows = []
    for y in range(H):
        v = 0
        for x in range(W):
            if (x, y) in pixels:
                v |= 1 << (W - 1 - x)
        rows.append((v >> 16) & 0xFF)
        rows.append((v >> 8) & 0xFF)
        rows.append(v & 0xFF)
    return rows


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(here)
    out = os.path.join(root, "magic-lantern-r8_build150", "src", "ml_icons.h")

    lines = []
    lines.append("/* Auto-generated by tools/gen_icons.py - do not edit by hand. */")
    lines.append("#ifndef ML_ICONS_H")
    lines.append("#define ML_ICONS_H")
    lines.append("")
    lines.append("#include <stdint.h>")
    lines.append("")
    lines.append("#define ML_ICON_W 24")
    lines.append("#define ML_ICON_H 24")
    lines.append("#define ML_ICON_ADV 30   /* icon 24 + 6 gap */")
    lines.append("")
    lines.append("enum ml_icon_id {")
    lines.append("    ML_ICON_NONE = 0,")
    for enum, _name, _fn in ICONS:
        lines.append("    %s," % enum)
    lines.append("    ML_ICON_COUNT")
    lines.append("};")
    lines.append("")
    lines.append("/* %d bitmaps, %dx%d, 1bpp, 3 bytes per row, MSB first */" % (len(ICONS), W, H))
    lines.append("static const unsigned char ml_icon_bits[ML_ICON_COUNT - 1][72] = {")
    previews = {}
    for enum, name, fn in ICONS:
        px = fn()
        previews[name] = px
        rows = to_rows(px)
        lines.append("    { /* %s */" % name)
        for i in range(0, len(rows), 12):
            chunk = ", ".join("0x%02X" % b for b in rows[i:i + 12])
            lines.append("        " + chunk + ("," if i + 12 < len(rows) else ""))
        lines.append("    },")
    lines.append("};")
    lines.append("")
    lines.append("static inline void ml_icon_draw(int x, int y, int id, uint8_t color)")
    lines.append("{")
    lines.append("    if (id < 1 || id >= ML_ICON_COUNT) return;")
    lines.append("    const unsigned char *bits = ml_icon_bits[id - 1];")
    lines.append("    for (int row = 0; row < ML_ICON_H; row++)")
    lines.append("    {")
    lines.append("        const unsigned char *line = bits + row * 3;")
    lines.append("        for (int col = 0; col < ML_ICON_W; col++)")
    lines.append("            if (line[col >> 3] & (0x80 >> (col & 7)))")
    lines.append("                bmp_putpixel(x + col, y + row, color);")
    lines.append("    }")
    lines.append("}")
    lines.append("")
    lines.append("#endif")
    lines.append("")

    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))
    print("wrote", out)

    for enum, name, fn in ICONS:
        px = previews[name]
        print("\n%s (%s)" % (enum, name))
        for y in range(H):
            print("".join("#" if (x, y) in px else "." for x in range(W)))


if __name__ == "__main__":
    main()
