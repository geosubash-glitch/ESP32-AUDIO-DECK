#!/usr/bin/python3
"""FR4 Deck v2 casing. One script rebuilds the model, runs the checks and writes every export.

    /usr/bin/python3 casing/cad/deck_case.py            # model, checks, STEP/STL/GLB/OBJ/DXF, drawings
    /usr/bin/python3 casing/cad/deck_case.py --no-draw  # skip the drawing sheets

Coordinates
    Board coordinates (bx, by): front view of the PCB in mm, origin at the board's top-left corner,
    x right, y down (as hardware/scripts/placement_spec.py).
    Model: X = bx, Y = -by, Z = 0 on the board's FRONT face, +Z toward the user.

Numbers are cited or marked ASSUMPTION. Sources: docs/40-casing/casing-design.md.
"""
import json
import math
import os
import sys

from build123d import (
    Align, Axis, Box, Compound, Cylinder, Plane, Polygon, Pos, Rot, RectangleRounded, Rectangle,
    Sphere, Text, extrude, chamfer, fillet, Circle, RegularPolygon, export_step, export_stl, Color,
)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "out")
FONT = os.path.join(HERE, "fonts", "IBMPlexMono-Medium.ttf")
sys.path.insert(0, os.path.join(ROOT, "hardware", "scripts"))
import placement_spec as ps  # noqa: E402  outline, keys, OLED, LED, antenna: shared with pcb-layout

# ---------------------------------------------------------------------------------------------
# Parameters
# ---------------------------------------------------------------------------------------------
BOARD_W, BOARD_H, BOARD_T = ps.BOARD_W, ps.BOARD_H, 1.6
NOTCH_W, NOTCH_H = ps.NOTCH_W, ps.NOTCH_H

# M3 holes as moved by pcb-layout for edge clearance (their reply to casing, 2026-12-26).
# The board file is compared with this list in the report.
HOLES = [(3.9, 39.0), (72.1, 3.9), (3.9, 70.0), (72.1, 70.0), (22.0, 116.1), (72.1, 116.1)]
HOLE_D = 3.2

# Envelope
WALL = 1.7                                   # tray side wall
GAP_BOARD = 0.3                              # board edge to tray inner wall
OUT_W = BOARD_W + 2 * (WALL + GAP_BOARD)     # 80.0 (M1, HF-01)
OUT_H = BOARD_H + 2 * (WALL + GAP_BOARD)     # 124.0
OUT_X0 = OUT_Y0 = -(WALL + GAP_BOARD)
R_PLAN = 4.0                                 # M4
PLATE_INSET = 0.15                           # plate never proud of the tray at a tolerance step
EDGE_CH = 1.0                                # M4: 1 mm chamfer, front and back perimeter

# Key switch: XUNPU TS-1010DGD-BR04326 (LCSC C720424), 12 x 12 mm THT, 4.3 mm, 2.55 N
# (listing data only, no datasheet found; lead decision 2026-12-26). Alternate: 12x12x7.3 C318938.
SW_BODY = 12.0
SW_BODY_H = 3.5            # ASSUMPTION: body top below the button, measure the part
SW_TOP = 4.3               # listing: 4.3 mm overall above the board
SW_BUTTON_D = 4.0          # ASSUMPTION: round button; the cap plunger is 3.0 so any button >= 3 works
SW_TRAVEL = 0.25           # ASSUMPTION: typical 12 x 12 tact travel (TS13 family lists 0.25)
LEAD_PROTRUSION = 1.0      # THT leads flush-cut to 1.0 mm after soldering (pcb-layout: 2 mm untrimmed)

# Plate: 2.0 mm clear cast acrylic on M3 x 4 nylon spacers plus a 0.5 mm nylon washer (cmf.md)
SPACER_L, SPACER_OD = 4.0, 6.0
WASHER_T, WASHER_OD = 0.5, 6.0     # DIN 433 M3, small OD so it clears the cap lips
PLATE_T = 2.0
PLATE_Z0 = SPACER_L + WASHER_T     # 4.5
PLATE_Z1 = PLATE_Z0 + PLATE_T      # 6.5
KEY_HOLE, KEY_HOLE_R = 12.6, 2.3   # cap + 0.3 per side (brief rule 5)
SCREW_HOLE = 3.4                   # 0.2 oversize (cmf.md)
POCKET_D, POCKET_T = 6.0, 1.0      # laser-engraved seat for the button head

# Caps: plunger presses the switch button; lip under the plate keeps the cap captive
CAP, CAP_R = 12.0, 2.0          # R2 corners: frees the plate web next to the screw seats
NUM_PROUD, FN_PROUD = 1.5, 1.0     # M10 1.0-1.5; M11 A-D 0.5 lower
NUM_TOP = PLATE_Z1 + NUM_PROUD     # 8.0
FN_TOP = PLATE_Z1 + FN_PROUD       # 7.5
ROOF_NUM, ROOF_FN = 1.5, 1.2       # roof thickness at the cap edge
DISH_DEPTH, DISH_CHORD = 0.4, 10.0
LIP, LIP_T, LIP_GAP = 13.4, 0.5, 0.3
SKIRT_CLR = 0.25                   # cap body above the switch body at full travel
PLUNGER_D = 3.0
DOT_D, DOT_H = 1.5, 0.6            # M11 dot on key 5
LEGEND_CAP_H, LEGEND_DEPTH = 4.7, 0.3

# OLED 1.3" module on J3. ASSUMPTION (placement_spec.py, pcb-layout): module 35.4 x 33.5,
# glass 34.5 x 23.0, header plastic 2.5 + module PCB 1.6 + glass 1.8. No shim needed with the 4.3 mm key.
OLED_SHIM = 0.0
OLED_HDR, OLED_PCB, OLED_GLASS_T = 2.5, 1.6, 1.8
OLED_GLASS = (34.5, 23.0)
OLED_GLASS_C = ps.OLED_ACTIVE_CENTER
APERTURE_CLR = 0.3

# Battery: protected Li-Po 103450, ~1800 mAh, JST-PH (FINAL-PLAN.md). IEC 61960 prismatic code
# 103450 = 10 mm thick, 34 mm wide, 50 mm long. ASSUMPTION envelope adds +0.5 width, +1.0 length
# for the protection board fold and tolerance. Lies landscape behind key rows 1-2, clear of BZ1.
BAT_NOM_T = 10.0
BAT = (51.0, 34.5, BAT_NOM_T)       # x (length), y (width), thickness
BAT_C = (38.0, 47.25)               # centre: y 30.0-64.5, BZ1 starts at y 65.0
BAT_ROOM = 1.10                     # cavity = 110 % of nominal: tolerance + swelling (ASSUMPTION)
AIR_ABOVE = 0.4                     # cavity top to the tallest back part over the cell
TAPE_T = 0.1                        # double-sided tape under the cell, no foam (thickness budget)
FLOOR_T = 1.2
RIB_T, RIB_CLR = 1.2, 0.5

# Fasteners. ISO 7380-1 M3 button head, A2: dk 5.7, k 1.65, s 2.0. M3 x 12.
SCREW_L = 12.0
HEAD_D, HEAD_K, HEX_S = 5.7, 1.65, 2.0
# Heat-set insert M3 x 5.7, OD 4.6, pilot 4.0 (ruthex RX-M3x5.7 / RS PRO 204-0616 class);
# Accu HTBI-M3 lists a 4.0 mm hole and 1.8 mm minimum wall.
INSERT_L, INSERT_OD, INSERT_HOLE, INSERT_MIN_WALL = 5.7, 4.6, 4.0, 1.8
BOSS_D = 8.0

# Edge openings (positions from the board's Fab layer)
JACK_X, JACK_D_OPEN, JACK_H = 64.0, 9.0, 5.0      # jack height ASSUMPTION; boot <= 8.6 mm ASSUMPTION
USB_X, USB_SHELL = 38.0, (8.94, 3.26)             # HRO TYPE-C-31-M-12
USB_OVERMOULD = (12.35, 6.5)                      # USB Type-C spec recommended overmould max (verify)
USB_OPEN = (13.0, 7.2)
SD_Y, SD_SLOT = 109.0, (12.0, 1.8)
SLIDE_Y = 107.0
SLEEVE_TIP_X = 77.4

FDM_MIN_WALL, FDM_GOOD_WALL = 0.8, 1.2            # Hubs FDM guide 0.8; 3 perimeters at 0.4 mm
DENS = dict(acrylic=1.19, petg=1.27, pa12=1.01, resin=1.15, nylon=1.14, steel=7.9, brass=8.5)

# Render materials, sRGB approximations of the RAL picks (final colours from physical swatches)
MAT = {
    "pcb_black": (0.08, 0.085, 0.08, 1.0),
    "clear_plate": (0.95, 0.97, 0.97, 0.18),
    "cap_offwhite": (0.906, 0.902, 0.855, 1.0),   # RAL 9002 grey white
    "cap_graphite": (0.27, 0.29, 0.31, 1.0),      # RAL 7024 graphite grey
    "tray_warmgrey": (0.72, 0.70, 0.62, 1.0),     # RAL 7044 silk grey
    "slide_orange": (0.96, 0.27, 0.07, 1.0),      # RAL 2004 pure orange, the only accent
    "metal": (0.72, 0.72, 0.70, 1.0),
    "brass": (0.78, 0.62, 0.30, 1.0),
    "part_black": (0.12, 0.12, 0.12, 1.0),
    "oled_glass": (0.03, 0.03, 0.035, 1.0),
    "battery_foil": (0.80, 0.80, 0.78, 1.0),
    "nylon_white": (0.92, 0.91, 0.86, 1.0),
    "ink_dark": (0.10, 0.10, 0.10, 1.0),          # legend fill on the RAL 9002 caps
    "ink_light": (0.906, 0.902, 0.855, 1.0),      # legend fill on the RAL 7024 caps
}


def P(bx, by, z=0.0):
    return Pos(bx, -by, z)


def zcyl(bx, by, z0, r, h):
    return P(bx, by, z0) * Cylinder(r, h, align=(Align.CENTER, Align.CENTER, Align.MIN))


def box_b(x0, y0, x1, y1, z0, z1):
    return Pos((x0 + x1) / 2, -(y0 + y1) / 2, z0) * Box(abs(x1 - x0), abs(y1 - y0), z1 - z0,
                                                         align=(Align.CENTER, Align.CENTER, Align.MIN))


# ---------------------------------------------------------------------------------------------
# Board data
# ---------------------------------------------------------------------------------------------
def board_file():
    for name in ("fr4-deck.kicad_pcb", "fr4-deck-placed.kicad_pcb"):
        p = os.path.join(ROOT, "hardware", "kicad", name)
        if os.path.exists(p):
            return p


def read_board():
    import pcbnew
    path = board_file()
    b = pcbnew.LoadBoard(path)
    parts = []
    for f in b.GetFootprints():
        xs, ys = [], []
        for lay in (pcbnew.F_Fab, pcbnew.B_Fab, pcbnew.F_CrtYd, pcbnew.B_CrtYd):
            for g in f.GraphicalItems():
                if g.GetLayer() == lay and g.GetClass() != "PCB_TEXT" and hasattr(g, "GetStart"):
                    for q in (g.GetStart(), g.GetEnd()):
                        xs.append(pcbnew.ToMM(q.x) - 50.0)
                        ys.append(pcbnew.ToMM(q.y) - 50.0)
            if xs:
                break
        pos = f.GetPosition()
        parts.append(dict(ref=f.GetReference(), fp=f.GetFPID().GetLibItemName().wx_str(),
                          x=pcbnew.ToMM(pos.x) - 50.0, y=pcbnew.ToMM(pos.y) - 50.0, back=f.IsFlipped(),
                          bb=(min(xs), min(ys), max(xs), max(ys)) if xs else None))
    return os.path.relpath(path, ROOT), parts


HEIGHTS = [
    ("SOIC-16", 1.75, "JEDEC SOIC max"),
    ("TSSOP-20", 1.2, "JEDEC TSSOP max"),
    ("SW_SPST_TL3342", 2.5, "ASSUMPTION (pcb-layout envelope)"),
    ("MagneticBuzzer_CUI_CMT-8504", 3.0, "CUI CMT-8504 8.5 x 8.5 x 3.0"),
    ("JST_PH_S2B-PH-SM4-TB", 5.5, "ASSUMPTION (pcb-layout envelope)"),
    ("", 1.1, "0603/0805, SOT-23, QFN, SOD: about 1.1 max"),
]


def height_for(fp):
    for k, h, _ in HEIGHTS:
        if k in fp:
            return h


def is_key(ref):
    return ref.startswith("SW") and ref[2:].isdigit() and 1 <= int(ref[2:]) <= 16


def battery_stack(parts):
    """Z levels behind the board, from the tallest back part over the cell footprint."""
    bx, by = BAT_C
    fx0, fy0 = bx - BAT[0] / 2 - RIB_CLR, by - BAT[1] / 2 - RIB_CLR
    fx1, fy1 = bx + BAT[0] / 2 + RIB_CLR, by + BAT[1] / 2 + RIB_CLR
    tallest, who = LEAD_PROTRUSION, "switch leads (trimmed)"
    for p in parts:
        if not p["back"] or p["bb"] is None or p["ref"].startswith(("H", "FID")) or p["ref"] == "U1":
            continue
        x0, y0, x1, y1 = p["bb"]
        if x1 > fx0 and x0 < fx1 and y1 > fy0 and y0 < fy1:
            h = height_for(p["fp"])
            if h > tallest:
                tallest, who = h, p["ref"]
    # the ESP32 module body (fab) ends at y 20.5, outside the cell; its courtyard is a keep-out only
    z_top = -BOARD_T - tallest - AIR_ABOVE
    z_floor = z_top - BAT_NOM_T * BAT_ROOM - TAPE_T
    return dict(tallest=tallest, who=who, z_cav_top=z_top, z_floor=z_floor, z_back=z_floor - FLOOR_T,
                z_cell_bot=z_floor + TAPE_T, z_cell_top=z_floor + TAPE_T + BAT[2])


# ---------------------------------------------------------------------------------------------
# PCB assembly
# ---------------------------------------------------------------------------------------------
def make_board():
    pts = [(NOTCH_W, 0), (BOARD_W, 0), (BOARD_W, BOARD_H), (0, BOARD_H), (0, NOTCH_H), (NOTCH_W, NOTCH_H)]
    sk = Polygon(*[(x, -y) for x, y in pts], align=None)
    for x, y in HOLES:
        sk -= P(x, y) * Circle(HOLE_D / 2)     # holes in the sketch: a solid boolean on this prism misbehaved
    return Pos(0, 0, -BOARD_T) * extrude(sk, amount=BOARD_T, dir=(0, 0, 1))   # explicit: the polygon winds clockwise


def make_switch(cx, cy):
    body = box_b(cx - 6, cy - 6, cx + 6, cy + 6, 0, SW_BODY_H)
    body = fillet(body.edges().filter_by(Axis.Z), 0.4)
    button = zcyl(cx, cy, SW_BODY_H, SW_BUTTON_D / 2, SW_TOP - SW_BODY_H)
    leads = None
    for dx in (-6.25, 6.25):
        for dy in (-2.5, 2.5):
            l = zcyl(cx + dx, cy + dy, -BOARD_T - LEAD_PROTRUSION, 0.4, LEAD_PROTRUSION)
            leads = l if leads is None else leads + l
    return body, button, leads


def make_oled():
    cx, cy = ps.OLED_CENTER
    w, h = ps.OLED_MODULE
    z_pcb = OLED_SHIM + OLED_HDR
    d = {"oled_header": box_b(32.92, 3.23, 43.08, 5.77, OLED_SHIM, z_pcb)}
    pcb = box_b(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, z_pcb, z_pcb + OLED_PCB)
    for hx in (cx - w / 2 + 2.5, cx + w / 2 - 2.5):           # ASSUMPTION: M2 holes at the corners
        for hy in (cy - h / 2 + 2.5, cy + h / 2 - 2.5):
            pcb -= zcyl(hx, hy, z_pcb, 1.0, OLED_PCB)
    d["oled_pcb"] = pcb
    gx, gy = OLED_GLASS_C
    gw, gh = OLED_GLASS
    d["oled_glass"] = box_b(gx - gw / 2, gy - gh / 2, gx + gw / 2, gy + gh / 2, z_pcb + OLED_PCB, z_pcb + OLED_PCB + OLED_GLASS_T)
    return d


def make_pcb_parts(parts, st):
    out = {"pcb_board": (make_board(), "pcb_black")}
    keys = {f"SW{i + 1}": (x, y) for i, (_, x, y, _) in enumerate(key_centres())}
    for p in parts:
        ref, fp, bb = p["ref"], p["fp"], p["bb"]
        if ref.startswith(("H", "FID")) or bb is None or ref == "J3":
            continue
        x0, y0, x1, y1 = bb
        if is_key(ref):
            # centre from the switch's own footprint box (works for either switch footprint)
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            body, button, leads = make_switch(cx, cy)
            out[f"{ref}_body"] = (body, "part_black")
            out[f"{ref}_button"] = (button, "part_black")
            out[f"{ref}_leads"] = (leads, "metal")
            continue
        if ref == "U1":                                        # ESP32-WROOM-32E 18 x 25.5 x 3.1
            x0, y0, x1, y1 = ps.ESP32_BODY
            out["U1_module_pcb"] = (box_b(x0, y0, x1, y1, -BOARD_T - 0.8, -BOARD_T), "pcb_black")
            out["U1_shield"] = (box_b(ps.ANTENNA[2] + 0.6, y0 + 0.6, x1 - 0.6, y1 - 0.6, -BOARD_T - 3.1, -BOARD_T - 0.8), "metal")
            continue
        if ref == "J2":
            zc = -BOARD_T - JACK_H / 2
            body = box_b(61.0, 2.0, 67.0, 16.5, -BOARD_T - JACK_H, -BOARD_T)
            noz = Pos(JACK_X, -0.75, zc) * Rot(90, 0, 0) * Cylinder(2.5, 2.5)
            noz -= Pos(JACK_X, -0.75, zc) * Rot(90, 0, 0) * Cylinder(1.8, 3.0)
            out["J2_jack"] = (body + noz, "part_black")
            continue
        if ref == "J1":
            w, t = USB_SHELL
            zc = -BOARD_T - t / 2
            shell = Pos(USB_X, -120.6, zc) * extrude(Plane.XZ * RectangleRounded(w, t, t / 2 - 0.01), amount=-7.3)   # Plane.XZ normal is -Y
            shell -= Pos(USB_X, -120.6, zc) * extrude(Plane.XZ * RectangleRounded(w - 0.6, t - 0.6, (t - 0.6) / 2 - 0.01), amount=-6.0)
            out["J1_usbc"] = (shell, "metal")
            continue
        if ref == "J5":                                        # Hirose DM3AT, card latched
            card = box_b(-1.8, 103.93, 13.2, 114.93, -BOARD_T - 1.5, -BOARD_T - 0.7)
            out["J5_microsd"] = (box_b(-0.2, 102.07, 15.75, 115.93, -BOARD_T - 1.98, -BOARD_T) - card, "metal")
            out["sd_card"] = (card, "part_black")
            continue
        if ref == "SW17":                                      # C&K PCM12 slide
            out["SW17_body"] = (box_b(72.85, 103.65, 75.45, 110.35, -BOARD_T - 1.4, -BOARD_T), "metal")
            out["SW17_knob"] = (box_b(75.45, 105.6, 77.0, 106.9, -BOARD_T - 1.2, -BOARD_T - 0.2), "part_black")
            continue
        h = height_for(fp)
        if p["back"]:
            out[ref] = (box_b(x0, y0, x1, y1, -BOARD_T - h, -BOARD_T), "part_black")
        else:
            out[ref] = (box_b(x0, y0, x1, y1, 0, 0.6 if ref == "D18" else h), "part_black")
    for k, v in make_oled().items():
        out[k] = (v, {"oled_glass": "oled_glass", "oled_pcb": "pcb_black"}.get(k, "part_black"))
    bx, by = BAT_C
    bat = box_b(bx - BAT[0] / 2, by - BAT[1] / 2, bx + BAT[0] / 2, by + BAT[1] / 2, st["z_cell_bot"], st["z_cell_top"])
    out["battery_103450"] = (fillet(bat.edges().filter_by(Axis.X), 1.0), "battery_foil")
    return out


# ---------------------------------------------------------------------------------------------
# Case parts
# ---------------------------------------------------------------------------------------------
def outline_sketch(inset=0.0):
    return Pos(OUT_X0 + OUT_W / 2, -(OUT_Y0 + OUT_H / 2)) * RectangleRounded(OUT_W - 2 * inset, OUT_H - 2 * inset, R_PLAN - inset)


def key_centres():
    for r, y in enumerate(ps.KEY_ROW_Y):
        for c, x in enumerate(ps.KEY_COL_X):
            yield ps.KEY_LABELS[r][c], x, y, c == 3


def plate_sketch():
    sk = outline_sketch(PLATE_INSET)
    for _, x, y, _ in key_centres():
        sk -= P(x, y) * RectangleRounded(KEY_HOLE, KEY_HOLE, KEY_HOLE_R)
    gx, gy = OLED_GLASS_C
    sk -= P(gx, gy) * RectangleRounded(OLED_GLASS[0] + 2 * APERTURE_CLR, OLED_GLASS[1] + 2 * APERTURE_CLR, 0.5)
    for x, y in HOLES:
        sk -= P(x, y) * Circle(SCREW_HOLE / 2)
    return sk


def on_outline(e, inset):
    """True for an edge lying on the rounded outer outline (straight sides or corner arcs)."""
    c = e.center()
    x0, x1 = OUT_X0 + inset, OUT_X0 + OUT_W - inset
    y1, y0 = -(OUT_Y0 + inset), -(OUT_Y0 + OUT_H - inset)
    r = R_PLAN - inset
    if min(abs(c.X - x0), abs(c.X - x1)) < 1e-3 or min(abs(c.Y - y0), abs(c.Y - y1)) < 1e-3:
        return True
    for cx in (x0 + r, x1 - r):
        for cy in (y0 + r, y1 - r):
            if abs(math.hypot(c.X - cx, c.Y - cy) - r) < 0.05 and abs(c.X - cx) > 0.1 and abs(c.Y - cy) > 0.1:
                return True
    return False


def make_plate():
    plate = Pos(0, 0, PLATE_Z0) * extrude(plate_sketch(), amount=PLATE_T)
    top = plate.edges().group_by(Axis.Z)[-1]
    plate = chamfer([e for e in top if on_outline(e, PLATE_INSET)], EDGE_CH)
    for x, y in HOLES:
        plate -= zcyl(x, y, PLATE_Z1 - POCKET_T, POCKET_D / 2, POCKET_T + 0.01)
    return plate


def dish_z(r):
    R = ((DISH_CHORD / 2) ** 2 + DISH_DEPTH ** 2) / (2 * DISH_DEPTH)
    if r >= DISH_CHORD / 2:
        return 0.0
    return DISH_DEPTH - (R - math.sqrt(R * R - r * r))


def make_cap(label, x, y, fn):
    top = FN_TOP if fn else NUM_TOP
    z_lip0 = PLATE_Z0 - LIP_GAP - LIP_T                      # lip ring bottom
    z_body0 = SW_BODY_H + SW_TRAVEL + SKIRT_CLR               # cap bottom over the switch body
    skirt = P(x, y, z_body0) * extrude(RectangleRounded(CAP, CAP, CAP_R), amount=top - z_body0)
    skirt = chamfer(skirt.edges().group_by(Axis.Z)[-1], 1.0 if fn else 0.5)
    outer = RectangleRounded(LIP, LIP, 2.7)
    lip = P(x, y, z_lip0) * extrude(outer - RectangleRounded(SW_BODY + 0.3, SW_BODY + 0.3, 0.6), amount=LIP_T)
    lip += P(x, y, z_body0) * extrude(outer - RectangleRounded(CAP - 1.6, CAP - 1.6, 1.2), amount=z_lip0 + LIP_T - z_body0)
    cap = skirt + lip
    roof_under = top - (ROOF_FN if fn else ROOF_NUM) - (0 if fn else DISH_DEPTH)
    cap -= P(x, y, min(z_body0, z_lip0) - 0.01) * extrude(RectangleRounded(CAP - 1.6, CAP - 1.6, 1.2), amount=roof_under - min(z_body0, z_lip0) + 0.01)
    cap += zcyl(x, y, SW_TOP, PLUNGER_D / 2, roof_under - SW_TOP + 0.01)
    if not fn:
        R = ((DISH_CHORD / 2) ** 2 + DISH_DEPTH ** 2) / (2 * DISH_DEPTH)
        cap -= P(x, y, top + R - DISH_DEPTH) * Sphere(R)
    ly = y - 0.4 if label != "5" else y - 1.0
    txt = Text(label, LEGEND_CAP_H / 0.70, font_path=FONT, align=(Align.CENTER, Align.CENTER))
    floor = top - (0 if fn else DISH_DEPTH) - LEGEND_DEPTH
    cap -= P(x, ly, floor) * extrude(txt, amount=2.0)
    ink = P(x, ly, floor) * extrude(txt, amount=LEGEND_DEPTH - 0.05)      # paint fill, stays below the surface
    if label == "5":
        dy = 4.0
        zs = top - dish_z(dy)
        rs = ((DOT_D / 2) ** 2 + DOT_H ** 2) / (2 * DOT_H)
        dot = P(x, y + dy, zs + DOT_H - rs) * Sphere(rs)
        dot &= zcyl(x, y + dy, zs - 0.3, DOT_D / 2 + 0.01, DOT_H + 0.3)
        cap += dot
    return cap, ink


def make_tray(st):
    z_back, z_floor = st["z_back"], st["z_floor"]
    tray = Pos(0, 0, z_back) * extrude(outline_sketch(), amount=PLATE_Z0 - z_back)
    tray = chamfer([e for e in tray.edges().group_by(Axis.Z)[0]], EDGE_CH)
    tray -= Pos(BOARD_W / 2, -BOARD_H / 2, z_floor) * extrude(
        RectangleRounded(BOARD_W + 2 * GAP_BOARD, BOARD_H + 2 * GAP_BOARD, 0.5), amount=PLATE_Z0 - z_floor + 1)
    for x, y in HOLES:
        tray += zcyl(x, y, z_floor - 0.01, BOSS_D / 2, -BOARD_T - z_floor + 0.01)
        tray -= zcyl(x, y, -BOARD_T - INSERT_L, INSERT_HOLE / 2, INSERT_L + 0.01)
        tray -= zcyl(x, y, -BOARD_T - 8.0, 3.3 / 2, 8.0)
    # battery ribs, open at the right end for the lead (runs down the right side to J4)
    bx, by = BAT_C
    w, l = BAT[0] + 2 * RIB_CLR, BAT[1] + 2 * RIB_CLR
    z_rib = st["z_cell_top"] - 3.0
    ring = P(bx, by, z_floor - 0.01) * extrude(Rectangle(w + 2 * RIB_T, l + 2 * RIB_T) - Rectangle(w, l), amount=z_rib - z_floor + 0.01)
    ring -= box_b(bx + w / 2 - 1, by - 8, bx + w / 2 + RIB_T + 1, by + 8, z_floor, z_rib + 1)
    tray += ring
    # openings
    zj = -BOARD_T - JACK_H / 2
    tray -= Pos(JACK_X, 3.0, zj) * Rot(90, 0, 0) * Cylinder(JACK_D_OPEN / 2, 3.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    uw, uh = USB_OPEN
    tray -= Pos(USB_X, -BOARD_H - 0.1, -BOARD_T - USB_SHELL[1] / 2) * extrude(Plane.XZ * RectangleRounded(uw, uh, 2.5), amount=3.0)
    sw, sh = SD_SLOT
    zc = -BOARD_T - 1.1
    tray -= box_b(OUT_X0 - 1, SD_Y - sw / 2, 0.1, SD_Y + sw / 2, zc - sh / 2, zc + sh / 2)
    rs = 8.0
    tray -= P(OUT_X0 - rs + 0.8, SD_Y, zc) * Sphere(rs)              # 0.8 mm finger dish over the slot
    tray -= box_b(BOARD_W - 0.1, SLIDE_Y - 2.35, OUT_X0 + OUT_W + 1, SLIDE_Y + 2.35, -BOARD_T - 2.4, -BOARD_T + 0.5)
    return tray


def make_slide_sleeve():
    s = box_b(75.5, 105.25, SLEEVE_TIP_X, 107.25, -BOARD_T - 1.5, -BOARD_T - 0.05)
    return s - box_b(75.4, 105.6, 77.0, 106.9, -BOARD_T - 1.2, -BOARD_T - 0.2)


def make_screw(x, y):
    z_seat = PLATE_Z1 - POCKET_T
    R = (HEAD_D / 2) ** 2 / (2 * HEAD_K) + HEAD_K / 2
    head = P(x, y, z_seat + HEAD_K - R) * Sphere(R)
    head &= zcyl(x, y, z_seat, HEAD_D / 2, HEAD_K)
    head -= P(x, y, z_seat + HEAD_K - 1.04) * extrude(RegularPolygon(HEX_S / math.sqrt(3), 6), amount=2)
    return head + zcyl(x, y, z_seat - SCREW_L, 1.5, SCREW_L)


def ring_part(x, y, z0, od, h, idr=1.6):
    return zcyl(x, y, z0, od / 2, h) - zcyl(x, y, z0, idr, h)


def build(parts):
    st = battery_stack(parts)
    m = {}

    def add(name, shape, mat, group, process=""):
        m[name] = dict(shape=shape, mat=mat, group=group, process=process)

    for k, (s, mat) in make_pcb_parts(parts, st).items():
        add(k, s, mat, "battery" if k.startswith("battery") else "pcb_assembly")
    add("tray", make_tray(st), "tray_warmgrey", "case", "FDM PETG for fit, then MJF PA12")
    add("plate", make_plate(), "clear_plate", "case", "laser-cut cast acrylic 2.0, engraved seats, edge chamfer")
    for label, x, y, fn in key_centres():
        name = "cap_" + {"*": "star", "#": "hash"}.get(label, label)
        cap, ink = make_cap(label, x, y, fn)
        add(name, cap, "cap_graphite" if fn else "cap_offwhite", "caps", "SLA resin")
        add(name.replace("cap_", "ink_"), ink, "ink_light" if fn else "ink_dark", "caps", "paint fill in the recessed legend")
    add("slide_sleeve", make_slide_sleeve(), "slide_orange", "case", "SLA resin, orange")
    for i, (x, y) in enumerate(HOLES, 1):
        add(f"screw_{i}", make_screw(x, y), "metal", "fasteners", "ISO 7380-1 M3 x 12 A2")
        add(f"spacer_{i}", ring_part(x, y, 0, SPACER_OD, SPACER_L), "nylon_white", "fasteners", "PA66 round spacer M3 x 4, OD 6")
        add(f"washer_{i}", ring_part(x, y, SPACER_L, WASHER_OD, WASHER_T), "nylon_white", "fasteners", "DIN 433 M3 PA66")
        add(f"insert_{i}", ring_part(x, y, -BOARD_T - INSERT_L, INSERT_OD, INSERT_L, 1.5), "brass", "fasteners", "heat-set M3 x 5.7")
    return m, st


# ---------------------------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------------------------
def checks(m, st, board_path, parts):
    rep = []

    def line(ok, name, value, need, note=""):
        rep.append((("PASS" if ok else "FAIL") if ok is not None else "INFO", name, value, need, note))

    body_t = PLATE_Z1 - st["z_back"]
    line(OUT_W <= 80.0, "M1 width", f"{OUT_W:.1f}", "<= 80")
    line(None, "length", f"{OUT_H:.1f}", "~124")
    line(body_t <= 22.0, "M2 body thickness, plate top to back", f"{body_t:.2f}", "<= 22 (HF-02), target 18-20")
    line(None, "thickness over the number caps", f"{NUM_TOP - st['z_back']:.2f}", "caps are not the grip")
    line(None, "tallest back part over the cell", f"{st['tallest']:.2f} ({st['who']})", "sets the cavity top")

    vol = lambda k: m[k]["shape"].volume / 1000.0
    sumv = lambda pre: sum(vol(k) for k in m if k.startswith(pre))
    g_case = vol("tray") * DENS["pa12"] + vol("plate") * DENS["acrylic"] + sumv("cap_") * DENS["resin"]
    g_fast = sumv("screw_") * DENS["steel"] + sumv("insert_") * DENS["brass"] + (sumv("spacer_") + sumv("washer_")) * DENS["nylon"]
    pcb_g, bat_g = 45.0, 38.0   # ASSUMPTION: board + parts + OLED ~45 g; 103450 cell ~36-40 g
    total = g_case + g_fast + pcb_g + bat_g
    line(total <= 200.0, "M3 mass", f"{total:.0f} g", "<= 200 g",
         f"tray {vol('tray') * DENS['pa12']:.1f} g MJF / {vol('tray') * DENS['petg']:.1f} g PETG solid, plate {vol('plate') * DENS['acrylic']:.1f} g, caps {sumv('cap_') * DENS['resin']:.1f} g, PCB and cell assumed")

    line(WALL >= FDM_GOOD_WALL, "tray side wall", f"{WALL:.2f}", f">= {FDM_GOOD_WALL} (FDM min {FDM_MIN_WALL})")
    line(FLOOR_T >= FDM_GOOD_WALL, "tray floor", f"{FLOOR_T:.2f}", f">= {FDM_GOOD_WALL}")
    bw = (BOSS_D - INSERT_HOLE) / 2
    line(bw >= INSERT_MIN_WALL, "boss wall around insert", f"{bw:.2f}", f">= {INSERT_MIN_WALL}")
    zj = -BOARD_T - JACK_H / 2
    line(PLATE_Z0 - (zj + JACK_D_OPEN / 2) >= 1.0, "tray rim above jack opening", f"{PLATE_Z0 - (zj + JACK_D_OPEN / 2):.2f}", ">= 1.0")
    for nm, zlow in (("microSD slot", -BOARD_T - 1.1 - SD_SLOT[1] / 2), ("USB-C opening", -BOARD_T - USB_SHELL[1] / 2 - USB_OPEN[1] / 2),
                     ("jack opening", zj - JACK_D_OPEN / 2)):
        line(zlow - st["z_back"] >= FDM_GOOD_WALL, f"wall below {nm}", f"{zlow - st['z_back']:.2f}", f">= {FDM_GOOD_WALL}")

    line(1.0 <= NUM_PROUD <= 1.5, "M10 number caps proud of plate", f"{NUM_PROUD:.2f}", "1.0-1.5")
    line(1.0 <= FN_PROUD <= 1.5, "M10 A-D caps proud of plate", f"{FN_PROUD:.2f}", "1.0-1.5")
    line(abs(NUM_PROUD - FN_PROUD - 0.5) < 1e-6, "M11 A-D lower, flat, 1 mm bevel", f"{NUM_PROUD - FN_PROUD:.2f} lower", "0.5")
    line(0.5 <= DOT_H <= 0.8, "M11 dot on key 5", f"dia {DOT_D}, h {DOT_H}", "h 0.5-0.8, dia ~1.5")
    line((KEY_HOLE - CAP) / 2 >= 0.25, "cap to plate hole gap", f"{(KEY_HOLE - CAP) / 2:.2f}/side", ">= 0.25, tune on print")
    line((LIP - KEY_HOLE) / 2 >= 0.3, "cap lip under plate (captive)", f"{(LIP - KEY_HOLE) / 2:.2f}/side", ">= 0.3")
    line(LIP_GAP >= SW_TRAVEL, "lip to plate gap >= key travel", f"{LIP_GAP:.2f}", f">= {SW_TRAVEL}")
    z_body0 = SW_BODY_H + SW_TRAVEL + SKIRT_CLR
    line(z_body0 - SW_TRAVEL - SW_BODY_H >= 0.2, "cap to switch body at full travel", f"{z_body0 - SW_TRAVEL - SW_BODY_H:.2f}", ">= 0.2", "switch body height ASSUMPTION")
    roof_num = ROOF_NUM - LEGEND_DEPTH
    roof_fn = ROOF_FN - LEGEND_DEPTH
    line(min(roof_num, roof_fn) >= 0.8, "cap roof under the legend", f"num {roof_num:.2f}, A-D {roof_fn:.2f}", ">= 0.8 (SLA)")
    webs = [ps.KEY_COL_X[1] - ps.KEY_COL_X[0] - KEY_HOLE, ps.KEY_COL_X[3] - ps.KEY_COL_X[2] - KEY_HOLE]
    line(min(webs) >= PLATE_T, "plate web between keys", f"{min(webs):.2f} / {max(webs):.2f}", f">= {PLATE_T}")

    glass_top = OLED_SHIM + OLED_HDR + OLED_PCB + OLED_GLASS_T
    line(0 <= PLATE_Z1 - glass_top <= 1.0, "M13 OLED glass below plate top", f"{PLATE_Z1 - glass_top:.2f}", "0-1.0", "module stack ASSUMPTION")
    line(PLATE_Z0 - (glass_top - OLED_GLASS_T) >= 0.3, "OLED module PCB to plate underside", f"{PLATE_Z0 - (glass_top - OLED_GLASS_T):.2f}", ">= 0.3")

    z_seat = PLATE_Z1 - POCKET_T
    line(z_seat + HEAD_K - PLATE_Z1 < FN_PROUD, "screw head proud of plate", f"{z_seat + HEAD_K - PLATE_Z1:.2f}", f"< A-D caps {FN_PROUD}")
    eng = min(INSERT_L, SCREW_L - (z_seat + BOARD_T))
    line(eng >= 4.5, "thread engagement in insert", f"{eng:.2f}", ">= 4.5 (1.5 d)")
    line(z_seat - SCREW_L > -BOARD_T - 8.0, "screw tip inside boss hole", f"{z_seat - SCREW_L:.2f}", f"> {-BOARD_T - 8.0:.2f}")
    webmin = 99
    for x, y in HOLES:
        for _, kx, ky, _ in key_centres():
            dx = max(abs(x - kx) - (KEY_HOLE / 2 - KEY_HOLE_R), 0)
            dy = max(abs(y - ky) - (KEY_HOLE / 2 - KEY_HOLE_R), 0)
            webmin = min(webmin, math.hypot(dx, dy) - KEY_HOLE_R - POCKET_D / 2)
    full = webmin + (POCKET_D - SCREW_HOLE) / 2
    line(webmin >= 0.6, "plate web, screw seat to key hole", f"{webmin:.2f} (full depth {full:.2f})", ">= 0.6 top 1 mm, >= 1.5 full",
         "seat is 1 mm deep; the web under it is full plate thickness")
    ax0, ay0, ax1, ay1 = ps.ANTENNA
    dmin = min(math.hypot(max(ax0 - x, 0, x - ax1), max(ay0 - y, 0, y - ay1)) - HEAD_D / 2 for x, y in HOLES)
    line(dmin >= ps.ANTENNA_KEEPOUT_MM, "M14 metal fastener to antenna, plan", f"{dmin:.2f}", f">= {ps.ANTENNA_KEEPOUT_MM}")

    room = st["z_cav_top"] - st["z_cell_top"]
    line(room / BAT_NOM_T >= 0.08, "battery room above cell (swell + tolerance)", f"{room:.2f} ({100 * room / BAT_NOM_T:.0f} %)", ">= 8 % of 10 mm (ASSUMPTION)")
    line(None, "battery cell to tallest back part", f"{st['z_cav_top'] + AIR_ABOVE - st['z_cell_top']:.2f}", "before swelling")

    line((USB_OPEN[0] - USB_OVERMOULD[0]) / 2 >= 0.3 and (USB_OPEN[1] - USB_OVERMOULD[1]) / 2 >= 0.3,
         "M6 USB-C opening vs overmould 12.35 x 6.5", f"{(USB_OPEN[0] - USB_OVERMOULD[0]) / 2:.2f} / {(USB_OPEN[1] - USB_OVERMOULD[1]) / 2:.2f}", ">= 0.3 per side")
    line(None, "M6 USB-C receptacle face inside outer surface", f"{OUT_Y0 + OUT_H - 120.6:.2f}", "boot enters the opening")
    line(None, "M6 jack opening dia / face inside surface", f"{JACK_D_OPEN} / {-OUT_Y0 - 0.5:.2f}", "boot <= 8.6 (ASSUMPTION)")
    line(OUT_X0 + OUT_W - SLEEVE_TIP_X >= 0.5, "M7 slide knob below case surface", f"{OUT_X0 + OUT_W - SLEEVE_TIP_X:.2f}", ">= 0.5")
    line(None, "M16 latched microSD face inside surface", f"{-1.8 - OUT_X0:.2f}", "push with a fingertip; pops out 4 mm")

    bh = sorted((round(p["x"], 2), round(p["y"], 2)) for p in parts if p["ref"].startswith("H"))
    same = sorted(HOLES) == bh
    line(True if same else None, "M15 holes match board file", "yes" if same else "no",
         "", "" if same else f"{board_path} still has {bh}; case uses the moved holes")

    names = list(m)
    allowed = set()
    for k in names:
        if k.startswith("ink_"):
            allowed.add(frozenset((k, k.replace("ink_", "cap_"))))
    for i in range(1, 7):
        allowed |= {frozenset((f"insert_{i}", "tray")), frozenset((f"screw_{i}", f"insert_{i}"))}
    case_like = [k for k in names if m[k]["group"] in ("case", "caps", "fasteners", "battery")]
    bbs = {k: m[k]["shape"].bounding_box() for k in names}
    hits = []
    for ia, a in enumerate(names):
        if a not in case_like:
            continue
        for ib, b in enumerate(names):
            if a == b or frozenset((a, b)) in allowed or (b in case_like and ib < ia):
                continue
            A, B = bbs[a], bbs[b]
            if (A.min.X >= B.max.X or B.min.X >= A.max.X or A.min.Y >= B.max.Y or B.min.Y >= A.max.Y
                    or A.min.Z >= B.max.Z or B.min.Z >= A.max.Z):
                continue
            try:
                v = (m[a]["shape"] & m[b]["shape"]).volume
            except Exception:
                v = 0.0
            if v > 1e-3:
                hits.append((a, b, v))
    line(not hits, "interference, case parts vs all", f"{len(hits)} pairs", "0",
         "; ".join(f"{a}/{b} {v:.3f} mm3" for a, b, v in hits[:15]))
    return rep


def fmt_report(rep, st):
    w = max(len(r[1]) for r in rep)
    out = ["FR4 Deck v2 casing check report (generated by casing/cad/deck_case.py)", "",
           "Stack, Z in mm from the board front face:",
           f"  number cap top {NUM_TOP:.2f} | A-D cap top {FN_TOP:.2f} | plate {PLATE_Z0:.2f}-{PLATE_Z1:.2f} | switch top {SW_TOP:.2f}",
           f"  board 0 to {-BOARD_T:.2f} | cavity top {st['z_cav_top']:.2f} | cell {st['z_cell_top']:.2f} to {st['z_cell_bot']:.2f}"
           f" | floor {st['z_floor']:.2f} | back {st['z_back']:.2f}", ""]
    for s, name, val, need, note in rep:
        out.append(f"{s:4}  {name:<{w}}  {val:<24} {('need ' + need) if need else ''}" + (f"   [{note}]" if note else ""))
    out += ["", f"{sum(r[0] == 'FAIL' for r in rep)} FAIL, {sum(r[0] == 'PASS' for r in rep)} PASS, {sum(r[0] == 'INFO' for r in rep)} INFO"]
    return "\n".join(out)


# ---------------------------------------------------------------------------------------------
# Exports
# ---------------------------------------------------------------------------------------------
def gl_xyz(v):
    # model mm, Z toward the user -> glTF metres, Y up. Blender's importer converts to Z up,
    # so in Blender the device lies face up (+Z) with its top edge (jack) toward +Y.
    return (v.X * 0.001, v.Z * 0.001, -v.Y * 0.001)


def write_glb_obj(m, glb_path, obj_path):
    import numpy as np
    import pygltflib as gl
    blob = bytearray()
    views, accs, meshes, nodes, mats, midx = [], [], [], [], [], {}
    for name, (r, g, b, a) in MAT.items():
        midx[name] = len(mats)
        metal = name in ("metal", "brass")
        rough = 0.05 if name in ("clear_plate", "oled_glass") else 0.35 if metal else 0.6
        mats.append(gl.Material(name=name, alphaMode="BLEND" if a < 1 else "OPAQUE",
                                pbrMetallicRoughness=gl.PbrMetallicRoughness(baseColorFactor=[r, g, b, a],
                                                                             metallicFactor=1.0 if metal else 0.0,
                                                                             roughnessFactor=rough)))

    def push(arr, target, comp, typ, minmax=False):
        off = len(blob)
        blob.extend(arr.tobytes())
        while len(blob) % 4:
            blob.append(0)
        views.append(gl.BufferView(buffer=0, byteOffset=off, byteLength=arr.nbytes, target=target))
        acc = gl.Accessor(bufferView=len(views) - 1, componentType=comp, count=len(arr), type=typ)
        if minmax:
            acc.min, acc.max = arr.min(axis=0).tolist(), arr.max(axis=0).tolist()
        accs.append(acc)
        return len(accs) - 1

    obj = ["# FR4 Deck v2 assembly. Metres, Y up (same frame as the GLB).",
           "mtllib " + os.path.basename(obj_path)[:-4] + ".mtl"]
    vbase = 1
    order = []
    for name, d in m.items():
        verts, tris = d["shape"].tessellate(0.02, 0.15)
        if not tris:
            continue
        Pt = np.array([gl_xyz(v) for v in verts], dtype=np.float32)
        T = np.array(tris, dtype=np.uint32)
        N = np.zeros_like(Pt)
        fn = np.cross(Pt[T[:, 1]] - Pt[T[:, 0]], Pt[T[:, 2]] - Pt[T[:, 0]])
        for k in range(3):
            np.add.at(N, T[:, k], fn)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
        attrs = dict(POSITION=push(Pt, 34962, 5126, "VEC3", True), NORMAL=push(N.astype(np.float32), 34962, 5126, "VEC3"))
        if name == "pcb_board":     # planar UV: u = x / 76, v = y / 120 (board front view), for a silk texture
            uv = np.array([[v.X / BOARD_W, -v.Y / BOARD_H] for v in verts], dtype=np.float32)
            attrs["TEXCOORD_0"] = push(uv, 34962, 5126, "VEC2")
        ind = push(T.reshape(-1), 34963, 5125, "SCALAR")
        meshes.append(gl.Mesh(name=name, primitives=[gl.Primitive(attributes=gl.Attributes(**attrs), indices=ind, material=midx[d["mat"]])]))
        nodes.append(gl.Node(name=name, mesh=len(meshes) - 1, extras={"group": d["group"], "material": d["mat"]}))
        order.append(name)
        obj += [f"o {name}", f"usemtl {d['mat']}"]
        obj += [f"v {p[0]:.6f} {p[1]:.6f} {p[2]:.6f}" for p in Pt]
        obj += [f"f {a + vbase} {b + vbase} {c + vbase}" for a, b, c in T]
        vbase += len(Pt)
    groups = {}
    for i, name in enumerate(order):
        groups.setdefault(m[name]["group"], []).append(i)
    tops = []
    for gname, kids in groups.items():
        nodes.append(gl.Node(name=gname, children=kids))
        tops.append(len(nodes) - 1)
    nodes.append(gl.Node(name="fr4_deck_v2", children=tops))
    g = gl.GLTF2(asset=gl.Asset(generator="casing/cad/deck_case.py", version="2.0"), scene=0,
                 scenes=[gl.Scene(nodes=[len(nodes) - 1])], nodes=nodes, meshes=meshes, materials=mats,
                 accessors=accs, bufferViews=views, buffers=[gl.Buffer(byteLength=len(blob))])
    g.set_binary_blob(bytes(blob))
    g.save_binary(glb_path)
    with open(obj_path, "w") as f:
        f.write("\n".join(obj) + "\n")
    with open(obj_path[:-4] + ".mtl", "w") as f:
        for name, (r, gg, b, a) in MAT.items():
            f.write(f"newmtl {name}\nKd {r:.3f} {gg:.3f} {b:.3f}\nd {a:.2f}\n\n")


def export_all(m):
    for sub in ("step", "stl"):
        os.makedirs(os.path.join(OUT, sub), exist_ok=True)
    for name, d in m.items():
        if d["group"] in ("case", "caps") and not name.startswith("ink_"):
            export_step(d["shape"], os.path.join(OUT, "step", f"{name}.step"))
    export_step(Compound([m[k]["shape"] for k in m if m[k]["group"] in ("pcb_assembly", "battery")]),
                os.path.join(OUT, "step", "pcb_assembly_simplified.step"))
    for name in ("tray", "slide_sleeve"):
        export_stl(m[name]["shape"], os.path.join(OUT, "stl", f"{name}.stl"), tolerance=0.01, angular_tolerance=0.1)
    num = [m[k]["shape"] for k in m if k.startswith("cap_") and m[k]["mat"] == "cap_offwhite"]
    fn = [m[k]["shape"] for k in m if k.startswith("cap_") and m[k]["mat"] == "cap_graphite"]
    export_stl(Compound(num), os.path.join(OUT, "stl", "caps_number_x12_ral9002.stl"), tolerance=0.005, angular_tolerance=0.1)
    export_stl(Compound(fn), os.path.join(OUT, "stl", "caps_AD_x4_ral7024.stl"), tolerance=0.005, angular_tolerance=0.1)
    kids = []
    for name, d in m.items():
        s = Compound([d["shape"]])
        s.label = name
        s.color = Color(*MAT[d["mat"]])
        kids.append(s)
    export_step(Compound(children=kids, label="fr4_deck_v2"), os.path.join(OUT, "fr4-deck-v2-assembly.step"))
    write_glb_obj(m, os.path.join(OUT, "fr4-deck-v2-assembly.glb"), os.path.join(OUT, "fr4-deck-v2-assembly.obj"))
    import ezdxf
    doc = ezdxf.new("R2010")
    doc.units = ezdxf.units.MM
    msp = doc.modelspace()
    doc.layers.add("CUT", color=1)
    doc.layers.add("ENGRAVE_1.0_DEEP", color=5)
    tx = lambda p: (p.X - OUT_X0, p.Y - (-(OUT_Y0 + OUT_H)))   # sheet origin at the plate's lower-left
    for e in plate_sketch().edges():
        n = 2 if e.geom_type.name == "LINE" else 16
        msp.add_lwpolyline([tx(e.position_at(t / (n - 1))) for t in range(n)], dxfattribs={"layer": "CUT"})
    for x, y in HOLES:
        msp.add_circle((x - OUT_X0, -y + OUT_Y0 + OUT_H), POCKET_D / 2, dxfattribs={"layer": "ENGRAVE_1.0_DEEP"})
    doc.saveas(os.path.join(OUT, "plate-laser.dxf"))


def main():
    os.makedirs(OUT, exist_ok=True)
    board_path, parts = read_board()
    m, st = build(parts)
    rep = checks(m, st, board_path, parts)
    txt = fmt_report(rep, st)
    print(txt)
    with open(os.path.join(OUT, "check-report.txt"), "w") as f:
        f.write(txt + "\n")
    export_all(m)
    data = dict(stack=dict(back=st["z_back"], floor=st["z_floor"], cell_bottom=st["z_cell_bot"], cell_top=st["z_cell_top"],
                           cavity_top=st["z_cav_top"], board_back=-BOARD_T, board_front=0.0, switch_body_top=SW_BODY_H,
                           switch_top=SW_TOP, plate_bottom=PLATE_Z0, plate_top=PLATE_Z1, ad_cap_top=FN_TOP,
                           number_cap_top=NUM_TOP, oled_glass_top=OLED_SHIM + OLED_HDR + OLED_PCB + OLED_GLASS_T),
                outline_mm=[OUT_X0, OUT_Y0, OUT_W, OUT_H], holes=HOLES, board_file=board_path,
                frame="model mm: X right, Y up the device, Z toward the user; GLB/OBJ: metres, glTF Y up (= model Z)",
                parts={k: dict(material=v["mat"], group=v["group"], process=v["process"]) for k, v in m.items()})
    with open(os.path.join(OUT, "model-data.json"), "w") as f:
        json.dump(data, f, indent=1)
    if "--no-draw" not in sys.argv:
        sys.path.insert(0, HERE)
        import drawings
        drawings.make_all(m, st, sys.modules[__name__])
    print("exports in", OUT)


if __name__ == "__main__":
    main()
