#!/usr/bin/python3
"""Envelope model of the assembled PCB for the casing work -> hardware/fab/fr4-deck-envelope.step
and hardware/fab/component-envelopes.csv.

Each footprint becomes a box (courtyard x height) on its side of the board. Heights are nominal
datasheet values where known, otherwise marked ASSUMPTION in HEIGHTS.
Board top (front, key side) face at Z = 0, back face at Z = -1.6. X right, Y up, origin at the
board's top-left corner in front view, so Y = -y of the front-view drawings.
"""
import os, sys, csv
import pcbnew
import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from placement_spec import *

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PCB = os.path.join(ROOT, "hardware", "kicad", "fr4-deck.kicad_pcb")
OUT = os.path.join(ROOT, "hardware", "fab")
OX, OY = 50.0, 50.0
T = 1.6

HEIGHTS = [  # footprint name contains, height above board surface (mm), source
    ("SW_PUSH-12mm", 4.3, "XUNPU TS-1010DGD-BR04326 12 x 12 x 4.3 mm (LCSC listing); alternate C318938 is 7.3 mm"),
    ("ESP32-WROOM", 3.2, "ESP32-WROOM-32E datasheet 18 x 25.5 x 3.1 mm"),
    ("Jack_3.5mm_CUI_SJ-3524", 5.0, "ASSUMPTION: CUI SJ-3524-SMT about 5 mm, check datasheet"),
    ("USB_C_Receptacle_HRO_TYPE-C-31-M-12", 3.3, "HRO TYPE-C-31-M-12 3.26 mm"),
    ("microSD_HC_Hirose_DM3AT", 2.0, "Hirose DM3AT about 1.98 mm"),
    ("JST_PH_S2B-PH-SM4-TB", 5.5, "ASSUMPTION: JST S2B-PH-SM4-TB about 5.5 mm"),
    ("SW_SPDT_PCM12", 1.5, "C&K PCM12 body 1.4 mm; knob sticks out past the right edge"),
    ("SW_SPST_TL3342", 2.5, "E-Switch TL3342 2.5 mm"),
    ("MagneticBuzzer_CUI_CMT-8504", 3.0, "CUI CMT-8504 8.5 x 8.5 x 3 mm"),
    ("PinHeader_1x04", 2.5, "header plastic; the OLED module sits on it (row OLED)"),
    ("SOIC-16", 1.75, "JEDEC SOIC max"),
    ("TSSOP-20", 1.2, "JEDEC TSSOP max"),
    ("Fuse_1206", 1.1, "1206 PTC"),
    ("", 1.1, "0603/0805 passives, SOT-23, QFN, SOD-323: max about 1.1 mm"),
]
OLED_STACK = (2.5, 1.6, 1.8)  # header plastic, module PCB, glass + frame (ASSUMPTION: typical 1.3 in module)


def height(fpname):
    for k, h, src in HEIGHTS:
        if k in fpname:
            return h, src


def main():
    b = pcbnew.LoadBoard(PCB)
    pts = [(NOTCH_W, 0), (BOARD_W, 0), (BOARD_W, BOARD_H), (0, BOARD_H), (0, NOTCH_H), (NOTCH_W, NOTCH_H)]
    board = cq.Workplane("XY").polyline([(x, -y) for x, y in pts]).close().extrude(-T)
    for x, y in MOUNT_HOLES:
        board = board.cut(cq.Workplane("XY").center(x, -y).circle(MOUNT_DRILL / 2).extrude(-T))
    asm = cq.Assembly(name="fr4-deck")
    asm.add(board, name="pcb", color=cq.Color(0.1, 0.1, 0.1))
    rows = []
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        if ref.startswith(("H", "FID")):
            continue
        name = fp.GetFPID().GetLibItemName().wx_str()
        if ref == "U1":
            x0, y0, x1, y1 = ESP32_BODY
        else:
            bb = None
            for g in fp.GraphicalItems():
                if g.GetLayer() in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
                    r = g.GetBoundingBox()
                    if bb is None:
                        bb = r
                    else:
                        bb.Merge(r)
            if bb is None:
                bb = fp.GetBoundingBox(False, False)
            x0 = pcbnew.ToMM(bb.GetLeft()) - OX; x1 = pcbnew.ToMM(bb.GetRight()) - OX
            y0 = pcbnew.ToMM(bb.GetTop()) - OY; y1 = pcbnew.ToMM(bb.GetBottom()) - OY
        h, src = height(name)
        back = fp.IsFlipped()
        z = -T - h if back else 0.0
        box = cq.Workplane("XY").box(x1 - x0, y1 - y0, h, centered=False).translate((x0, -y1, z))
        asm.add(box, name=ref, color=cq.Color(0.6, 0.6, 0.6) if back else cq.Color(0.9, 0.88, 0.82))
        rows.append([ref, name, "back" if back else "front", round(x0, 2), round(y0, 2), round(x1, 2), round(y1, 2), h, src])
    cx, cy = OLED_CENTER; w, hh = OLED_MODULE
    asm.add(cq.Workplane("XY").box(w, hh, OLED_STACK[1] + OLED_STACK[2], centered=(True, True, False))
            .translate((cx, -cy, OLED_STACK[0])), name="OLED_module", color=cq.Color(0.05, 0.05, 0.05))
    rows.append(["OLED", "1.3 in module on J3", "front", round(cx - w / 2, 2), round(cy - hh / 2, 2),
                 round(cx + w / 2, 2), round(cy + hh / 2, 2), sum(OLED_STACK),
                 "ASSUMPTION: 2.5 header + 1.6 PCB + 1.8 glass"])
    asm.save(os.path.join(OUT, "fr4-deck-envelope.step"))
    with open(os.path.join(OUT, "component-envelopes.csv"), "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["ref", "footprint", "side", "x0_mm", "y0_mm", "x1_mm", "y1_mm", "height_mm", "height_source"])
        wr.writerows(sorted(rows))
    print("envelope STEP + CSV:", len(rows), "parts")


if __name__ == "__main__":
    main()
