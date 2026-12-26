"""Draws docs/10-pcb/placement.svg (+ .png via Chromium) from placement_spec.py."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from placement_spec import *

S = 6.0; M = 110
W = int(BOARD_W * S + 2 * M + 360); H = int(BOARD_H * S + 2 * M + 30)
o = []
def X(x): return M + x * S
def Y(y): return M + y * S
def rect(x0, y0, x1, y1, **kw):
    a = " ".join(f'{k.replace("_","-")}="{v}"' for k, v in kw.items())
    o.append(f'<rect x="{X(x0):.1f}" y="{Y(y0):.1f}" width="{(x1-x0)*S:.1f}" height="{(y1-y0)*S:.1f}" {a}/>')
def text(x, y, s, size=11, anchor="middle", fill="#222", px=False):
    xx, yy = (x, y) if px else (X(x), Y(y))
    o.append(f'<text x="{xx:.1f}" y="{yy:.1f}" font-family="Helvetica,Arial" font-size="{size}" text-anchor="{anchor}" fill="{fill}">{s}</text>')

o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')
o.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
pts = [(NOTCH_W, 0), (BOARD_W, 0), (BOARD_W, BOARD_H), (0, BOARD_H), (0, NOTCH_H), (NOTCH_W, NOTCH_H)]
o.append('<polygon points="' + " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in pts) + '" fill="none" stroke="#000" stroke-width="1.2"/>')
for name, (x0, y0, x1, y1) in ZONES.items():
    rect(x0, y0, x1, y1, fill="none", stroke="#777", stroke_dasharray="2,3", stroke_width=0.6)
    text(x0 + 1, y1 - 1.2, "back: " + name, 7, "start", "#555")
ax0, ay0, ax1, ay1 = ANTENNA; k = ANTENNA_KEEPOUT_MM
rect(*ESP32_BODY, fill="none", stroke="#555", stroke_width=0.6, stroke_dasharray="4,2")
rect(ax0, ay0, ax1, ay1, fill="none", stroke="#b00", stroke_width=0.8)
text((ESP32_BODY[0] + ESP32_BODY[2]) / 2 + 3, (ay0 + ay1) / 2 + 1, "U1 ESP32 (back)", 8, fill="#333")
o.append(f'<text transform="translate({X(3.6):.1f},{Y((ay0 + ay1) / 2):.1f}) rotate(-90)" font-family="Helvetica" font-size="8" text-anchor="middle" fill="#b00">antenna</text>')
rect(max(ax0 - k, -k), ay0 - k, ax1 + k, ay1 + k, fill="none", stroke="#b00", stroke_dasharray="5,3", stroke_width=0.6)
text(ax1 + k - 0.5, ay1 + k - 1.2, "15 mm RF clearance", 7, "end", "#b00")
cx, cy = OLED_CENTER; mw, mh = OLED_MODULE
rect(cx - mw/2, cy - mh/2, cx + mw/2, cy + mh/2, fill="none", stroke="#000", stroke_width=0.8)
acx, acy = OLED_ACTIVE_CENTER; aw, ah = OLED_ACTIVE
rect(acx - aw/2, acy - ah/2, acx + aw/2, acy + ah/2, fill="#ddd", stroke="#000", stroke_width=0.4)
text(cx, cy - mh/2 + 3.5, 'OLED module 35.4 x 33.5 (front)', 8, fill="#000")
for r, y in enumerate(KEY_ROW_Y):
    for c, x in enumerate(KEY_COL_X):
        h = KEY_CAP / 2
        rect(x - h, y - h, x + h, y + h, fill="none", stroke="#000", stroke_width=0.8)
        text(x, y + 1.2, KEY_LABELS[r][c], 11)
for x, y in MOUNT_HOLES:
    o.append(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="{MOUNT_PAD/2*S:.1f}" fill="none" stroke="#000" stroke-width="0.5"/>')
    o.append(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="{MOUNT_DRILL/2*S:.1f}" fill="none" stroke="#000" stroke-width="0.8"/>')
    o.append(f'<line x1="{X(x)-12}" y1="{Y(y)}" x2="{X(x)+12}" y2="{Y(y)}" stroke="#000" stroke-width="0.3"/><line x1="{X(x)}" y1="{Y(y)-12}" x2="{X(x)}" y2="{Y(y)+12}" stroke="#000" stroke-width="0.3"/>')
for name, p in EDGE_PARTS.items():
    e = p["edge"]
    if e == "top": rect(p["x"] - 3, -1.5, p["x"] + 3, 12, fill="#eee", stroke="#000", stroke_width=0.6); text(p["x"], -3, "3.5 mm jack", 10)
    if e == "bottom": rect(p["x"] - 4.5, BOARD_H - 7.5, p["x"] + 4.5, BOARD_H + 0.6, fill="#eee", stroke="#000", stroke_width=0.6); text(p["x"], BOARD_H + 4.5, "USB-C", 10)
    if e == "right": rect(BOARD_W - 5, p["y"] - 4.5, BOARD_W + 1.5, p["y"] + 4.5, fill="#eee", stroke="#000", stroke_width=0.6); text(BOARD_W + 3, p["y"] + 1, "power slide", 10, "start")
    if e == "left": rect(-1, p["y"] - 7, 15, p["y"] + 7, fill="#eee", stroke="#000", stroke_width=0.6); text(-1.5, p["y"] + 1, "microSD", 10, "end")
lx, ly = LED_CHARGE
o.append(f'<circle cx="{X(lx):.1f}" cy="{Y(ly):.1f}" r="{0.8*S:.1f}" fill="none" stroke="#000" stroke-width="0.6"/>'); text(lx + 2.0, ly + 0.8, "D18 charge LED (front)", 7, "start", "#000")
def dim_h(x0, x1, y, label):
    o.append(f'<line x1="{X(x0)}" y1="{Y(y)}" x2="{X(x1)}" y2="{Y(y)}" stroke="#000" stroke-width="0.5" marker-start="url(#a)" marker-end="url(#a)"/>')
    text((x0 + x1) / 2, y - 0.8, label, 9)
def dim_v(y0, y1, x, label):
    o.append(f'<line x1="{X(x)}" y1="{Y(y0)}" x2="{X(x)}" y2="{Y(y1)}" stroke="#000" stroke-width="0.5" marker-start="url(#a)" marker-end="url(#a)"/>')
    o.append(f'<text transform="translate({X(x) - 4:.1f},{Y((y0 + y1) / 2):.1f}) rotate(-90)" font-family="Helvetica" font-size="9" text-anchor="middle">{label}</text>')
o.insert(1, '<defs><marker id="a" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0,2 L5,5 L0,8" fill="none" stroke="#000"/></marker></defs>')
dim_h(0, BOARD_W, BOARD_H + 9, "76.0")
dim_v(0, BOARD_H, BOARD_W + 10, "120.0")
dim_h(KEY_COL_X[0], KEY_COL_X[1], KEY_ROW_Y[3] + 7.5, "16.0")
dim_h(KEY_COL_X[2], KEY_COL_X[3], KEY_ROW_Y[3] + 7.5, "18.0")
dim_v(KEY_ROW_Y[2], KEY_ROW_Y[3], KEY_COL_X[3] + 9.5, "16.0")
dim_h(0, NOTCH_W, -4, "6.5")
# title block
tx0 = M + BOARD_W * S + 90; ty0 = M + BOARD_H * S - 150; tw = 250
o.append(f'<rect x="{tx0}" y="{ty0}" width="{tw}" height="150" fill="none" stroke="#000" stroke-width="0.8"/>')
rows = [("TITLE", "FR4 Deck v2 PCB placement"), ("VIEW", "front (key side); back parts dashed"),
        ("UNITS", "mm, origin board top-left"), ("BOARD", "76 x 120 x 1.6, 4 layers"),
        ("KEYS", "12 x 12 tact, 16.0 / 18.0 pitch"), ("HOLES", "6 x M3, 3.2 drill, 6.4 pad"),
        ("SOURCE", "hardware/scripts/placement_spec.py"), ("DATE", "2026-12-26")]
for i, (k, v) in enumerate(rows):
    yy = ty0 + 18 * (i + 1) - 4
    o.append(f'<line x1="{tx0}" y1="{ty0 + 18 * (i + 1)}" x2="{tx0 + tw}" y2="{ty0 + 18 * (i + 1)}" stroke="#000" stroke-width="0.3"/>')
    text(tx0 + 5, yy, k, 8, "start", "#555", px=True); text(tx0 + 60, yy, v, 9, "start", "#000", px=True)
o.append(f'<line x1="{tx0 + 55}" y1="{ty0}" x2="{tx0 + 55}" y2="{ty0 + 150}" stroke="#000" stroke-width="0.3"/>')
o.append("</svg>")
here = os.path.dirname(os.path.abspath(__file__))
out = os.path.abspath(os.path.join(here, "..", "..", "docs", "10-pcb", "placement.svg"))
open(out, "w").write("\n".join(o))
try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": W, "height": H})
        pg.goto("file://" + out); pg.screenshot(path=out[:-4] + ".png"); b.close()
except Exception as e:
    print("png skipped:", e)
print(out)
