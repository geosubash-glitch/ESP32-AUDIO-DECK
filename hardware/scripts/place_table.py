"""Placement, net classes, zones and pre/post-routing for the FR4 Deck v2 board.

All coordinates: front view, mm, origin = board top-left (see placement_spec.py).
Parts on the back side are mirrored left-right by KiCad; positions are still front-view.
"""
import math, json, os, re
import numpy as np
import pcbnew
from placement_spec import *

mm = pcbnew.FromMM
OX, OY = 50.0, 50.0

NETCLASSES = [  # name, width, clearance, via dia, via drill
    ("Power", 0.5, 0.15, 0.8, 0.4),
    ("Rail", 0.25, 0.2, 0.6, 0.3),
    ("Audio", 0.25, 0.2, 0.6, 0.3),
    ("USB", 0.25, 0.15, 0.7, 0.3),
    ("Plane", 0.3, 0.15, 0.6, 0.3),
]
CLASS_OF = {
    "Power": ["/VBUS", "/VBUS_C", "/VSYS", "/VBAT", "/VBAT_CONN"],
    "Plane": ["/+3V3", "/GND"],
    "Rail": ["/+3V3_DAC", "/+3V3_HP", "/+3V3_DACD", "/TPA_HPVDD", "/TPA_HPVSS", "/DAC_VNEG", "/DAC_LDOO",
             "/DAC_CAPP", "/DAC_CAPM", "/TPA_CPP", "/TPA_CPN", "/BZ_P", "/BZ_N"],
    "Audio": ["/DAC_L", "/DAC_R", "/AMP_INL", "/AMP_INR", "/TPA_INLP", "/TPA_INLN", "/TPA_INRP", "/TPA_INRN",
              "/HP_L", "/HP_R"],
    "USB": ["/USB_DP", "/USB_DM"],
}
# nets connected through planes (not autorouted): each SMD pad gets a fan-out via
PLANE_NETS = ["/GND", "/+3V3"]


def net_class(name):
    for c, lst in CLASS_OF.items():
        if name in lst:
            return c
    return None


def write_project(pcb_path, nets):
    pro = pcb_path[:-10] + ".kicad_pro"
    d = json.load(open(pro)) if os.path.exists(pro) else {}
    d["meta"] = {"filename": os.path.basename(pro), "version": 1}
    base = {"name": "Default", "clearance": 0.2, "track_width": 0.2, "via_diameter": 0.6, "via_drill": 0.3,
            "microvia_diameter": 0.3, "microvia_drill": 0.1, "diff_pair_width": 0.2, "diff_pair_gap": 0.25,
            "diff_pair_via_gap": 0.25, "wire_width": 6, "bus_width": 12, "line_style": 0,
            "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)"}
    classes = [base]
    for n, w, c, vd, vh in NETCLASSES:
        cl = dict(base); cl.update(name=n, clearance=c, track_width=w, via_diameter=vd, via_drill=vh)
        classes.append(cl)
    pats = [{"netclass": c, "pattern": n} for c, lst in CLASS_OF.items() for n in lst]
    d["net_settings"] = {"classes": classes, "meta": {"version": 3}, "net_colors": None,
                         "netclass_assignments": None, "netclass_patterns": pats}
    ds = d.setdefault("board", {}).setdefault("design_settings", {})
    ds.setdefault("rules", {}).update({
        "min_clearance": 0.15, "min_track_width": 0.15, "min_via_diameter": 0.6, "min_through_hole_diameter": 0.2,
        "min_via_annular_width": 0.15, "min_copper_edge_clearance": 0.5, "min_hole_clearance": 0.25,
        "min_hole_to_hole": 0.5, "min_silk_clearance": 0.0, "min_text_height": 0.8, "min_text_thickness": 0.12,
        "min_microvia_diameter": 0.2, "min_microvia_drill": 0.1, "solder_mask_to_copper_clearance": 0.0,
        "max_error": 0.005, "min_resolved_spokes": 1, "use_height_for_length_calcs": True,
        "allow_blind_buried_vias": False, "allow_microvias": False})
    # silk findings are cosmetic: the gerber export subtracts mask openings from silk
    ds.setdefault("rule_severities", {}).update({
        "silk_overlap": "ignore", "silk_over_copper": "ignore", "silk_edge_clearance": "ignore",
        "lib_footprint_issues": "ignore", "lib_footprint_mismatch": "ignore"})
    json.dump(d, open(pro, "w"), indent=2)


# ---------------------------------------------------------------- geometry helpers
def P(x, y): return pcbnew.VECTOR2I(mm(float(OX + x)), mm(float(OY + y)))
def xy(v): return (pcbnew.ToMM(v.x) - OX, pcbnew.ToMM(v.y) - OY)


def pad_xy(fp, num):
    for p in fp.Pads():
        if p.GetNumber() == num:
            return xy(p.GetPosition())
    raise KeyError((fp.GetReference(), num))


BOSS_DIA = 8.0   # case boss keep-clear around each M3 hole on the back (casing)
# battery zone on the back (casing): only parts <= 1.1 mm (passives, SOD, SOT) here
BATTERY_ZONE = (17.5, 29.5, 69.5, 65.0)

# areas on the back that auto-placement must leave free (x0,y0,x1,y1)
KEEP_FREE = [
    (0.0, 20.5, 12.0, 35.5),   # board below the antenna end (RF clearance), see layout-rules.md section 4
]


class Placer:
    def __init__(self, b, fps):
        self.b, self.fps = b, fps
        self.occ = {"F": [], "B": []}
        self.tht = []
        self.placed = set()
        self.local = {ref: self._local_pads(fp) for ref, fp in fps.items()}

    @staticmethod
    def _local_pads(fp):
        pos = fp.GetPosition()
        d = {}
        for p in fp.Pads():
            q = p.GetPosition() - pos
            d.setdefault(p.GetNumber(), []).append((pcbnew.ToMM(q.x), pcbnew.ToMM(q.y)))
        d["__all__"] = [(pcbnew.ToMM((p.GetPosition() - pos).x), pcbnew.ToMM((p.GetPosition() - pos).y)) for p in fp.Pads()]
        return d

    def set(self, ref, x, y, rot=0, side="B"):
        fp = self.fps[ref]
        if fp.IsFlipped():
            fp.Flip(fp.GetPosition(), True)
        fp.SetOrientationDegrees(0)
        fp.SetPosition(P(x, y))
        fp.SetOrientationDegrees(rot)
        if side == "B":
            fp.Flip(fp.GetPosition(), True)

    def affine(self, ref):
        """f(lx, ly) -> board (x, y) for local (rot 0, unflipped) footprint coordinates."""
        fp = self.fps[ref]
        L = self.local[ref]["__all__"]                      # pad order is stable
        B = [xy(p.GetPosition()) for p in fp.Pads()]
        A = np.array([[lx, ly, 1.0] for lx, ly in L]); Bm = np.array(B)
        M, *_ = np.linalg.lstsq(A, Bm, rcond=None)
        return lambda lx, ly: tuple(np.array([lx, ly, 1.0]) @ M)

    def orient(self, ref, side, lvec, want, x=40.0, y=60.0):
        """rotation so the local direction lvec points along want (board, front view)."""
        best = None
        for rot in (0, 90, 180, 270):
            self.set(ref, x, y, rot, side)
            f = self.affine(ref)
            v = np.array(f(*lvec)) - np.array(f(0, 0))
            s = float(v @ np.array(want)) / (np.linalg.norm(v) + 1e-9)
            if best is None or s > best[0]:
                best = (s, rot)
        self.set(ref, x, y, best[1], side)

    def align(self, ref, local_pt, target):
        cur = self.affine(ref)(*local_pt)
        fp = self.fps[ref]
        x, y = xy(fp.GetPosition())
        fp.SetPosition(P(x + target[0] - cur[0], y + target[1] - cur[1]))

    def rect(self, ref):
        fp = self.fps[ref]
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
        x0, y0 = xy(bb.GetOrigin()); x1, y1 = xy(bb.GetEnd())
        return (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))

    def commit(self, ref):
        fp = self.fps[ref]
        side = "B" if fp.IsFlipped() else "F"
        self.occ[side].append(self.rect(ref))
        for p in fp.Pads():
            if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
                x, y = xy(p.GetPosition())
                s = p.GetSize()
                self.tht.append((x, y, max(pcbnew.ToMM(s.x), pcbnew.ToMM(s.y)) / 2 + 0.3))
        self.placed.add(ref)

    def fits(self, r, side, margin=0.15):
        x0, y0, x1, y1 = r
        if x0 < 0.7 or y0 < 0.7 or x1 > BOARD_W - 0.7 or y1 > BOARD_H - 0.7:
            return False
        if x0 < NOTCH_W + 0.7 and y0 < NOTCH_H + 0.7:
            return False
        for kx0, ky0, kx1, ky1 in KEEP_FREE:
            if x0 < kx1 and x1 > kx0 and y0 < ky1 and y1 > ky0:
                return False
        for (a0, b0, a1, b1) in self.occ[side]:
            if x0 < a1 + margin and x1 > a0 - margin and y0 < b1 + margin and y1 > b0 - margin:
                return False
        for (cx, cy, rr) in self.tht:
            nx, ny = min(max(cx, x0), x1), min(max(cy, y0), y1)
            if (nx - cx) ** 2 + (ny - cy) ** 2 < rr ** 2:
                return False
        for (hx, hy) in MOUNT_HOLES:
            nx, ny = min(max(hx, x0), x1), min(max(hy, y0), y1)
            if (nx - hx) ** 2 + (ny - hy) ** 2 < (BOSS_DIA / 2 + 0.1) ** 2:
                return False
        return True

    def near(self, ref, tx, ty, side="B", rots=(0, 90, 180, 270), rmax=16.0):
        step = 0.25
        n = int(rmax / step)
        cands = sorted((math.hypot(i, j) * step, tx + i * step, ty + j * step)
                       for i in range(-n, n + 1) for j in range(-n, n + 1) if math.hypot(i, j) * step <= rmax)
        for d, x, y in cands:
            for rot in rots:
                self.set(ref, x, y, rot, side)
                if self.fits(self.rect(ref), side):
                    self.commit(ref)
                    return True
        print("WARN could not place", ref, "near", tx, ty)
        self.commit(ref)
        return False


def fix_switch_courtyard(fp):
    """KiCad's SW_PUSH-12mm courtyard (16.07 mm wide) is wider than the 16 mm key pitch. Replace it with
    body (12 x 12) + pads + 0.25 mm: x -1.3..13.8, y -3.75..8.75 around pad 1 (15.1 mm wide)."""
    for g in list(fp.GraphicalItems()):
        if g.GetLayer() == pcbnew.F_CrtYd:
            fp.Remove(g)
    pos = fp.GetPosition()
    pts = [(-1.3, -3.75), (13.8, -3.75), (13.8, 8.75), (-1.3, 8.75)]
    for i in range(4):
        s = pcbnew.FP_SHAPE(fp)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.F_CrtYd); s.SetWidth(mm(0.05))
        a, c = pts[i], pts[(i + 1) % 4]
        s.SetStart0(pcbnew.VECTOR2I(mm(a[0]), mm(a[1]))); s.SetEnd0(pcbnew.VECTOR2I(mm(c[0]), mm(c[1])))
        s.SetDrawCoord()
        fp.Add(s)


def set_courtyard(fp, r, layer=pcbnew.F_CrtYd):
    for g in list(fp.GraphicalItems()):
        if g.GetLayer() in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
            fp.Remove(g)
    x0, y0, x1, y1 = r
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        s = pcbnew.FP_SHAPE(fp)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(layer); s.SetWidth(mm(0.05))
        a, c = pts[i], pts[(i + 1) % 4]
        s.SetStart0(pcbnew.VECTOR2I(mm(a[0]), mm(a[1]))); s.SetEnd0(pcbnew.VECTOR2I(mm(c[0]), mm(c[1])))
        s.SetDrawCoord()
        fp.Add(s)


def edge_keepouts():
    """0.7 mm strip inside every board edge: no tracks or vias (Freerouting ignores KiCad's edge clearance)."""
    w = 0.7
    W, H, nw, nh = BOARD_W, BOARD_H, NOTCH_W, NOTCH_H
    return [
        [(nw, 0), (W, 0), (W, w), (nw, w)],
        [(W - w, 0), (W, 0), (W, H), (W - w, H)],
        [(0, H - w), (W, H - w), (W, H), (0, H)],
        [(0, nh), (w, nh), (w, H), (0, H)],
        [(0, nh), (nw + w, nh), (nw + w, nh + w), (0, nh + w)],
        [(nw, 0), (nw + w, 0), (nw + w, nh + w), (nw, nh + w)],
    ]


def place(b, fps, comps, nets, pinnet, Pfun):
    pl = Placer(b, fps)
    # ---- front: keys, OLED header, LED
    for n in range(1, 17):
        r, c = (n - 1) // 4, (n - 1) % 4
        fix_switch_courtyard(fps["SW%d" % n])
        pl.set("SW%d" % n, KEY_COL_X[c] - 6.25, KEY_ROW_Y[r] - 2.5, 0, "F")
        pl.commit("SW%d" % n)
    # OLED header: horizontal row on the module's top edge, centred on x = 38.
    # ASSUMPTION (vendor-dependent): hole row 1.5 mm below the module top edge.
    hy = OLED_CENTER[1] - OLED_MODULE[1] / 2 + 1.5
    pl.orient("J3", "F", (0, 1), (1, 0))
    pl.align("J3", pl.local["J3"]["1"][0], (38.0 - 1.5 * 2.54, hy))
    pl.commit("J3")
    pl.set("D18", LED_CHARGE[0], LED_CHARGE[1], 0, "F"); pl.commit("D18")
    cx, cy = OLED_CENTER; w, h = OLED_MODULE
    pl.occ["F"].append((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2))

    # ---- back: ESP32, antenna end at the left edge over the notch
    set_courtyard(fps["U1"], (-9.75, -16.04, 9.75, 10.6))  # module body + pads; lib courtyard includes the antenna zone
    pl.orient("U1", "B", (0, 1), (1, 0))                    # local +y = away from the antenna
    pl.align("U1", (0.0, -15.79), (0.0, 11.5))               # antenna end of the module at x = 0
    pl.commit("U1")

    # audio corner (top right, back)
    pl.orient("J2", "B", (0, -1), (0, -1))                  # plug opening at the top edge
    pl.align("J2", (0.0, -8.5), (EDGE_PARTS["J_AUDIO"]["x"], -0.5))
    pl.commit("J2")
    pl.set("U7", 53.0, 9.0, 0, "B"); pl.commit("U7")
    pl.set("U6", 50.0, 24.0, 0, "B"); pl.commit("U6")
    pl.set("U4", 41.0, 26.0, 0, "B"); pl.commit("U4")
    pl.set("U5", 63.0, 24.0, 0, "B"); pl.commit("U5")

    # bottom edge: USB-C, ESD, charger, LDO, battery, slide switch, CH340, SD
    pl.orient("J1", "B", (0, 1), (0, 1))
    pl.align("J1", (0.0, 3.65), (38.0, BOARD_H + 0.6))
    pl.commit("J1")
    pl.set("U9", 38.0, 109.5, 0, "B"); pl.commit("U9")
    pl.set("U2", 50.0, 112.0, 0, "B"); pl.commit("U2")
    pl.set("U3", 58.0, 104.5, 0, "B"); pl.commit("U3")
    ys = EDGE_PARTS["SW_POWER"]["y"]
    pl.orient("SW17", "B", (0, 1), (1, 0))
    pl.align("SW17", (0.0, 3.15), (BOARD_W + 0.3, ys))       # knob 1 mm past the right edge
    pl.commit("SW17")
    pl.orient("J4", "B", (0, 1), (0, -1))                   # wire entry faces up (battery behind the keys)
    pl.align("J4", (0.0, 0.0), (62.0, 114.5))
    pl.commit("J4")
    pl.set("U8", 27.5, 106.5, 90, "B"); pl.commit("U8")
    yd = EDGE_PARTS["J_SD"]["y"]
    pl.orient("J5", "B", (0, 1), (-1, 0))
    pl.align("J5", (0.0, 8.12), (1.0, yd))
    pl.commit("J5")
    pl.set("BZ1", 29.0, 70.0, 0, "B"); pl.commit("BZ1")
    pl.near("SW18", 34.0, 6.0); pl.near("SW19", 34.0, 14.5)

    # ---- key diodes, under each key next to switch pin 1
    for n in range(1, 17):
        r, c = (n - 1) // 4, (n - 1) % 4
        pl.near("D%d" % n, KEY_COL_X[c] - 2.0, KEY_ROW_Y[r] - 2.5, "B", rots=(0, 180))

    order = sorted([r for r in fps if r not in pl.placed and r[0] in "CRDQFLT"],
                   key=lambda r: (_prio(comps[r]), r))
    for ref in order:
        tx, ty = _target(pl, ref, comps, pinnet, fps)
        pl.near(ref, tx, ty, "B")

    for ref, fp in fps.items():
        t = fp.Reference()
        t.SetLayer(pcbnew.B_Fab if fp.IsFlipped() else pcbnew.F_Fab)
        t.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8))); t.SetTextThickness(mm(0.12))
        t.SetMirrored(fp.IsFlipped())
        fp.Value().SetVisible(False)
    add_front_silk(b)
    check_silk(b)
    check_case_zones(pl)
    return pl


TALL_OK = ("R", "C", "D", "Q", "FB", "TH", "F", "U4", "U5", "U3", "U9")  # <= 1.1 mm (SOT-23-5 1.1 typ)


def check_case_zones(pl):
    for ref, fp in pl.fps.items():
        if not fp.IsFlipped():
            continue
        x0, y0, x1, y1 = pl.rect(ref)
        for hx, hy in MOUNT_HOLES:
            nx, ny = min(max(hx, x0), x1), min(max(hy, y0), y1)
            if math.hypot(nx - hx, ny - hy) < BOSS_DIA / 2:
                print("CASE: %s inside boss circle at (%.1f, %.1f)" % (ref, hx, hy))
        bx0, by0, bx1, by1 = BATTERY_ZONE
        if x0 < bx1 and x1 > bx0 and y0 < by1 and y1 > by0 and not ref.startswith(TALL_OK):
            print("CASE: %s (tall) in battery zone" % ref)


def _prio(c):
    note = c["fields"].get("Note", "")
    v = c["value"]
    if any(k in note for k in ("flying", "VNEG", "HPVSS", "HPVDD", "LDOO")):
        return 0
    if v.startswith("100nF") or "series R" in note or note.startswith("at U1"):
        return 1
    if note.startswith(("U", "J")):
        return 2
    return 3


SPECIAL_TARGET = {
    "TH1": ("J4", "1", (-4, -3)), "Q1": ("J4", "1", (0, -5)), "R7": ("J4", "1", (3, -5)),
    "R13": ("SW17", "2", (-4, 0)),
    "C13": ("U1", "3", (0, 2.5)), "R14": ("U1", "3", (1.8, 2.5)), "R15": ("U1", "25", (0, -2.5)),
    "Q2": ("U8", "14", (4, 0)), "Q3": ("U8", "13", (4, 0)), "R19": ("U8", "13", (6.5, 0)), "R20": ("U8", "14", (6.5, 0)),
    "R1": ("J1", "A5", (-1, -3.5)), "R2": ("J1", "B5", (1, -3.5)), "F1": ("J1", "A9", (5, -5)),
    "R36": ("BZ1", "1", (0, -3)), "D19": ("BZ1", "2", (-3, 0)), "Q4": ("BZ1", "2", (0, 4)), "R37": ("BZ1", "2", (0, 7)),
    "R17": ("U1", "24", (2.5, 0)),
    "D20": ("J2", "T", (-2.5, 0)), "D21": ("J2", "R", (2.5, 1)), "R38": ("J2", "TN", (-3, 2)),
    "R21": ("J3", "4", (0, 3)), "R22": ("J3", "3", (0, 3)),
    "R23": ("J5", "2", (2.5, 0)), "R24": ("J5", "3", (2.5, 0)), "R25": ("J5", "7", (2.5, 0)),
    "R26": ("J5", "8", (2.5, 0)), "R27": ("J5", "1", (2.5, 0)),
    "C18": ("J5", "4", (3, 0)), "C19": ("J5", "4", (3, 1)),
    "R39": ("U1", "6", (0, 3)), "R40": ("U1", "7", (0, 3)), "R41": ("U1", "5", (0, 3)), "R42": ("U1", "23", (0, 3)),
    "R9": ("U1", "9", (0, 3)), "R10": ("U1", "27", (0, -3)), "R16": ("U1", "14", (0, 3)),
    "R11": ("U1", "4", (0, 4)), "R12": ("U1", "4", (1.8, 4)), "C4": ("U1", "4", (0, 2.5)),
    "D17": ("U2", "9", (0, -4)), "R8": ("D18", "2", (0, -3)),
    "FB1": ("U6", "20", (0, -2.5)),
    "C16": ("J3", "2", (0, 3)), "C17": ("J3", "2", (1, 3)),
    "C11": ("U1", "2", (0, 3)), "C12": ("U1", "2", (0, 2)),
    "C14": ("U8", "16", (0, -2)), "C15": ("U8", "4", (0, 2)), "R18": ("U8", "4", (0, 3.5)),
    "C5": ("U3", "1", (0, 2.5)), "C6": ("U3", "5", (0, -2.5)),
    "C7": ("U4", "1", (0, 2.5)), "C8": ("U4", "5", (0, -2.5)),
    "C9": ("U5", "1", (0, 2.5)), "C10": ("U5", "5", (0, -2.5)),
    "R32": ("U6", "6", (-2.5, 0)), "R34": ("U6", "7", (-2.5, 0)),
    "R33": ("U6", "6", (-2.5, 2)), "R35": ("U6", "7", (-2.5, 2)),
    "C29": ("U7", "2", (-3, 2)),
    "R3": ("U2", "16", (1.2, -2.6)), "R6": ("U2", "15", (-0.3, -4.6)), "R5": ("U2", "14", (-1.8, -2.6)),
    "R28": ("U1", "30", (0, 2.5)), "R29": ("U1", "11", (0, -2.5)), "R30": ("U1", "10", (0, -2.5)),
    "R31": ("U1", "36", (0, 2.5)), "C30": ("U7", "3", (-3, 2)),
}


def _target(pl, ref, comps, pinnet, fps):
    t = _target0(pl, ref, comps, pinnet, fps)
    x0, y0, x1, y1 = ESP32_BODY
    if x0 - 0.5 <= t[0] <= x1 + 0.5 and y0 - 1 <= t[1] <= y1 + 0.5:
        # U1 pins escape below the module (top-row pins via tented vias under the module edge)
        return max(t[0], 13.5), y1 + 2.0
    return t


def _target0(pl, ref, comps, pinnet, fps):
    if ref in SPECIAL_TARGET:
        a, pin, (dx, dy) = SPECIAL_TARGET[ref]
        x, y = pad_xy(fps[a], pin)
        return x + dx, y + dy
    note = comps[ref]["fields"].get("Note", "")
    m = re.match(r"(?:DC block |)(U\d+|J\d+)\b.*?(?:pins? )(\d+)", note)
    if m and m.group(1) in fps:
        x, y = pad_xy(fps[m.group(1)], m.group(2))
        cx, cy = xy(fps[m.group(1)].GetPosition())
        v = np.array([x - cx, y - cy]); v = v / (np.linalg.norm(v) + 1e-9)
        return x + 1.8 * v[0], y + 1.8 * v[1]
    my = [n for (r, p), n in pinnet.items() if r == ref]
    for pref in ("UJSB", "UJSBCRDQ"):
        for n in my:
            if n in PLANE_NETS:
                continue
            for (r, p), n2 in pinnet.items():
                if n2 == n and r != ref and r in pl.placed and r[0] in pref:
                    return pad_xy(fps[r], p)
    return 38.0, 60.0


# ---------------------------------------------------------------- front silkscreen (aesthetics-market)
SILK_TEXT = [  # text, x, y, height, justify ("c" centred on x/y, "l" left at x, "r" right at x; y = baseline for l/r)
    ("PREV", 13, 70, 1.2, "c"), ("PLAY", 29, 70, 1.2, "c"), ("NEXT", 45, 70, 1.2, "c"),
    ("VOL+", 63, 54, 1.2, "c"), ("VOL-", 63, 70, 1.2, "c"), ("VIEW", 63, 86, 1.2, "c"),
    ("MENU", 13, 101.8, 1.2, "c"), ("MUTE", 29, 101.8, 1.2, "c"), ("SOURCE", 63, 101.8, 1.2, "c"),
    ("HOLD LOCK", 13, 103.95, 1.0, "c"),
    ("FR4 DECK", 7, 108.8, 2.5, "l"), ("16-KEY TACTILE AUDIO TERMINAL", 69, 108.8, 1.2, "r"),
    ("DAP-ESP32-M16  REV 2.0  2026", 7, 111.6, 1.2, "l"), ("DESIGNED BY GEO / NID AMARAVATI", 69, 111.6, 1.2, "r"),
    ("CHG", 41.0, 113.5, 1.2, "lc"),
]


SILK_ITEMS = []
SILK_FONT = "IBM Plex Mono Medm"   # Medium weight (Regular is below the silk stroke check at 1.2 mm); OFL, installed system-wide; KiCad 7 renders TrueType silk headless


def patch_fonts(path):
    """KiCad 7's Python API has no KIFONT binding, so the face is written into the saved file:
    every board-level F.SilkS text gets (face "IBM Plex Mono") and full-width glyphs (Plex is already narrow)."""
    s = open(path).read()
    def fix(m):
        head = m.group(1); h = max(float(m.group(2)), float(m.group(3)))
        if 'face "' in head:
            return m.group(0)
        return head + '(face "%s") (size %g %g)' % (SILK_FONT, h, h)
    s = re.sub(r'(\(gr_text "[^"]*" \(at [^)]*\) \(layer "F\.SilkS"\)[^\n]*\n\s*\(effects \(font )\(size ([\d.]+) ([\d.]+)\)', fix, s)
    open(path, "w").write(s)


def check_silk_file(path):
    """overlap check on the saved board (TrueType boxes differ from stroke-font boxes)."""
    b = pcbnew.LoadBoard(path)
    SILK_ITEMS.clear()
    SILK_ITEMS.extend(d for d in b.GetDrawings() if d.GetClass() == "PCB_TEXT" and d.GetLayer() == pcbnew.F_SilkS)
    return check_silk(b)


def silk_boxes(pad=0.3):
    out = []
    for t in SILK_ITEMS:
        bb = t.GetBoundingBox()
        out.append((t.GetText(), pcbnew.ToMM(bb.GetLeft()) - OX - pad, pcbnew.ToMM(bb.GetTop()) - OY - pad,
                    pcbnew.ToMM(bb.GetRight()) - OX + pad, pcbnew.ToMM(bb.GetBottom()) - OY + pad))
    return out


def check_silk(b):
    """front silk text must not touch other text, front pads, or front footprint outlines."""
    boxes = silk_boxes(0.0)
    bad = 0
    for i, a in enumerate(boxes):
        for c in boxes[i + 1:]:
            if a[1] < c[3] and a[3] > c[1] and a[2] < c[4] and a[4] > c[2]:
                print("SILK overlap:", a[0], "/", c[0]); bad += 1
        for f in b.GetFootprints():
            if f.IsFlipped():
                continue
            for p in f.Pads():
                if not p.IsOnLayer(pcbnew.F_Cu):
                    continue
                bb = p.GetBoundingBox()
                x0, y0 = pcbnew.ToMM(bb.GetLeft()) - OX, pcbnew.ToMM(bb.GetTop()) - OY
                x1, y1 = pcbnew.ToMM(bb.GetRight()) - OX, pcbnew.ToMM(bb.GetBottom()) - OY
                if a[1] < x1 + 0.2 and a[3] > x0 - 0.2 and a[2] < y1 + 0.2 and a[4] > y0 - 0.2:
                    print("SILK on pad:", a[0], f.GetReference(), p.GetNumber()); bad += 1
            for g in f.GraphicalItems():
                if g.GetLayer() == pcbnew.F_SilkS and g.GetClass() != "FP_TEXT":
                    bb = g.GetBoundingBox()
                    x0, y0 = pcbnew.ToMM(bb.GetLeft()) - OX, pcbnew.ToMM(bb.GetTop()) - OY
                    x1, y1 = pcbnew.ToMM(bb.GetRight()) - OX, pcbnew.ToMM(bb.GetBottom()) - OY
                    if a[1] < x1 + 0.2 and a[3] > x0 - 0.2 and a[2] < y1 + 0.2 and a[4] > y0 - 0.2:
                        print("SILK on outline:", a[0], f.GetReference()); bad += 1; break
    print("silk check:", bad, "problems")
    return bad


def _silk_line(b, x0, y0, x1, y1, w=0.15):
    s = pcbnew.PCB_SHAPE(b)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.F_SilkS); s.SetWidth(mm(w))
    s.SetStart(P(x0, y0)); s.SetEnd(P(x1, y1))
    b.Add(s)


def add_front_silk(b):
    for txt, x, y, hgt, j in SILK_TEXT:
        t = pcbnew.PCB_TEXT(b)
        t.SetText(txt); t.SetLayer(pcbnew.F_SilkS)
        wf = 1.0 if hgt >= 2.0 or j == "c" or j == "lc" else 0.8   # long 1.2 mm lines set narrow so the two columns do not meet
        t.SetTextSize(pcbnew.VECTOR2I(mm(hgt * wf), mm(hgt)))
        t.SetTextThickness(mm(max(0.15, hgt * 0.15)))
        t.SetPosition(P(x, y))
        if j == "c":
            t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        elif j == "lc":
            t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT); t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        else:
            t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT if j == "l" else pcbnew.GR_TEXT_H_ALIGN_RIGHT)
            t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_BOTTOM)
        b.Add(t)
        SILK_ITEMS.append(t)
    # display frame: 1 mm outside the planned 34 x 20 plate aperture
    x0, y0, x1, y1 = 38 - 18, 20 - 11, 38 + 18, 20 + 11
    # skipped: it would sit under the OLED module body (module 35.4 x 33.5 covers it); see mechanical-interface.md
    # edge rulers, y 40..100, broken 4 mm around M3 pads
    breaks = {"L": [38.0, 70.0], "R": [70.0]}
    for side, x_edge, sgn in (("L", 0.6, 1), ("R", 75.4, -1)):
        for yy in range(40, 101):
            if any(abs(yy - c) < MOUNT_PAD / 2 + 2.0 for c in breaks[side]):
                continue
            ln = 2.5 if yy % 5 == 0 else 1.2
            _silk_line(b, x_edge, yy, x_edge + sgn * ln, yy)


# ---------------------------------------------------------------- routing helpers
FIDUCIALS = [("F", (10.0, 116.5)), ("F", (66.0, 116.0)), ("F", (68.0, 14.0)),
             ("B", (4.0, 99.0)), ("B", (72.0, 99.0)), ("B", (47.0, 3.5))]


def antenna_keepouts():
    x0, y0, x1, y1 = KEEP_FREE[0]
    return [([(0.0, NOTCH_H), (x1, NOTCH_H), (x1, y1), (0.0, y1)], "ANTENNA_RF_CLEARANCE")]


def power_zones():
    full = [(NOTCH_W + 0.5, 0.5), (BOARD_W - 0.5, 0.5), (BOARD_W - 0.5, BOARD_H - 0.5), (0.5, BOARD_H - 0.5),
            (0.5, NOTCH_H + 0.5), (NOTCH_W + 0.5, NOTCH_H + 0.5)]
    return [("/+3V3", pcbnew.In2_Cu, full, 0)]


def pad_layer(p):
    return pcbnew.B_Cu if (p.IsOnLayer(pcbnew.B_Cu) and not p.IsOnLayer(pcbnew.F_Cu)) else pcbnew.F_Cu


def preroute(b):
    """Fan-out: every SMD pad on a plane net (/GND -> L2, /+3V3 -> L3) gets a short stub and a
    tented via next to it. Freerouting does not connect pads to planes, so this is done here."""
    pads = [p for f in b.GetFootprints() for p in f.Pads()]
    rects = []
    for p in pads:
        bb = p.GetBoundingBox()
        rects.append((p, pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())))
    holes = [(pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y), pcbnew.ToMM(p.GetDrillSize().x) / 2)
             for p in pads if p.GetDrillSize().x > 0]
    holes += [(OX + x, OY + y, MOUNT_PAD / 2) for x, y in MOUNT_HOLES]
    vias = []
    stubs = []  # (x0, y0, x1, y1, net, layer)
    keep = [(OX + a, OY + bb, OX + c, OY + d) for a, bb, c, d in KEEP_FREE]
    keep += [(OX + fx - 1.7, OY + fy - 1.7, OX + fx + 1.7, OY + fy + 1.7) for _, (fx, fy) in FIDUCIALS]
    R, VCLR, TW = 0.3, 0.2, 0.3

    def dist_rect(x, y, r):
        _, x0, y0, x1, y1 = r
        dx = max(x0 - x, 0, x - x1); dy = max(y0 - y, 0, y - y1)
        return math.hypot(dx, dy)

    def ok(px, py, vx, vy, pad, netname):
        bx, by = vx - OX, vy - OY
        if bx < 1.0 or by < 1.0 or bx > BOARD_W - 1.0 or by > BOARD_H - 1.0:
            return False
        if bx < NOTCH_W + 1.0 and by < NOTCH_H + 1.0:
            return False
        for k in keep:
            if k[0] - R <= vx <= k[2] + R and k[1] - R <= vy <= k[3] + R:
                return False
        for (hx, hy, hr) in holes:
            if math.hypot(vx - hx, vy - hy) < hr + R + 0.3:
                return False
        for (ux, uy) in vias:
            if math.hypot(vx - ux, vy - uy) < 2 * R + VCLR + 0.05:
                return False
            for i in range(0, 13):
                sx = px + (vx - px) * i / 12; sy = py + (vy - py) * i / 12
                if math.hypot(sx - ux, sy - uy) < R + TW / 2 + VCLR + 0.05 and (ux, uy) != (vx, vy):
                    return False
        n = 12
        lay = pad_layer(pad)
        for (sx0, sy0, sx1, sy1, snet, slay) in stubs:
            if snet == netname:
                continue
            for i in range(0, n + 1):
                qx = sx0 + (sx1 - sx0) * i / n; qy = sy0 + (sy1 - sy0) * i / n
                if math.hypot(vx - qx, vy - qy) < R + TW / 2 + VCLR + 0.05:
                    return False
                if slay == lay:
                    for k in range(0, n + 1):
                        ux = px + (vx - px) * k / n; uy = py + (vy - py) * k / n
                        if math.hypot(ux - qx, uy - qy) < TW + VCLR + 0.05:
                            return False
        for r in rects:
            q = r[0]
            if q is pad:
                continue
            same = q.GetNetname() == netname
            if dist_rect(vx, vy, r) < R + (0.1 if same else VCLR + 0.05):
                return False
            if not same and q.IsOnLayer(lay):
                for i in range(1, n + 1):
                    sx = px + (vx - px) * i / n; sy = py + (vy - py) * i / n
                    if dist_rect(sx, sy, r) < TW / 2 + VCLR + 0.05:
                        return False
        return True

    nets = b.GetNetsByName()
    added = 0
    for f in b.GetFootprints():
        fc = f.GetPosition()
        for p in f.Pads():
            nn = p.GetNetname()
            if nn not in PLANE_NETS or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                continue
            # pads that already have plated holes of the same number (QFN thermal vias, module EPAD)
            if any(q.GetNumber() == p.GetNumber() and q.GetDrillSize().x > 0 for q in f.Pads()):
                continue
            px, py = pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)
            bb = p.GetBoundingBox()
            half = max(pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())) / 2
            ax, ay = px - pcbnew.ToMM(fc.x), py - pcbnew.ToMM(fc.y)
            a0 = math.atan2(ay, ax) if (ax or ay) else 0.0
            done = False
            for d in [half + 0.45 + 0.25 * k for k in range(20)]:
                for da in (0, 45, -45, 90, -90, 135, -135, 180):
                    a = a0 + math.radians(da)
                    vx, vy = px + d * math.cos(a), py + d * math.sin(a)
                    if ok(px, py, vx, vy, p, nn):
                        t = pcbnew.PCB_TRACK(b)
                        t.SetStart(p.GetPosition()); t.SetEnd(pcbnew.VECTOR2I(mm(vx), mm(vy)))
                        t.SetWidth(mm(TW)); t.SetLayer(pad_layer(p))
                        t.SetNet(nets[nn]); t.SetLocked(True); b.Add(t)
                        v = pcbnew.PCB_VIA(b)
                        v.SetPosition(pcbnew.VECTOR2I(mm(vx), mm(vy))); v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3))
                        v.SetNet(nets[nn]); v.SetLocked(True); b.Add(v)
                        vias.append((vx, vy)); stubs.append((px, py, vx, vy, nn, pad_layer(p)))
                        added += 1; done = True
                        break
                if done:
                    break
            if not done:
                # fallback: straight 0.25 mm track to the nearest same-net pad on the same layer
                # (QFN ground pins to their exposed pad, TSSOP ground pins to the decoupling cap)
                lay = pad_layer(p)
                best = None
                for r in rects:
                    q = r[0]
                    if q is p or q.GetNetname() != nn or not q.IsOnLayer(lay):
                        continue
                    qx, qy = pcbnew.ToMM(q.GetPosition().x), pcbnew.ToMM(q.GetPosition().y)
                    dd = math.hypot(qx - px, qy - py)
                    if dd > 4.0 or (best and dd >= best[0]):
                        continue
                    clear = True
                    for r2 in rects:
                        q2 = r2[0]
                        if q2.GetNetname() == nn or not q2.IsOnLayer(lay):
                            continue
                        for i in range(0, 21):
                            sx = px + (qx - px) * i / 20; sy = py + (qy - py) * i / 20
                            if dist_rect(sx, sy, r2) < 0.125 + 0.2 + 0.01:
                                clear = False; break
                        if not clear:
                            break
                    if clear:
                        best = (dd, q, qx, qy)
                if best:
                    t = pcbnew.PCB_TRACK(b)
                    t.SetStart(p.GetPosition()); t.SetEnd(best[1].GetPosition())
                    t.SetWidth(mm(0.25)); t.SetLayer(lay); t.SetNet(nets[nn]); t.SetLocked(True); b.Add(t)
                    stubs.append((px, py, best[2], best[3], nn, lay))
                    done = True
            if not done:
                print("WARN no fan-out via for", f.GetReference(), p.GetNumber(), nn)
    print("fan-out vias:", added)


def patch_dsn(path):
    """inner layers are planes (L2 GND, L3 +3V3): no signal routing there."""
    s = open(path).read()
    for ln in ("In1.Cu", "In2.Cu"):
        s = s.replace("(layer %s\n      (type signal)" % ln, "(layer %s\n      (type power)" % ln)
    open(path, "w").write(s)


def postroute(b):
    gnd = b.GetNetsByName()["/GND"]
    full = [(NOTCH_W + 0.5, 0.5), (BOARD_W - 0.5, 0.5), (BOARD_W - 0.5, BOARD_H - 0.5), (0.5, BOARD_H - 0.5),
            (0.5, NOTCH_H + 0.5), (NOTCH_W + 0.5, NOTCH_H + 0.5)]
    for layer, name in ((pcbnew.F_Cu, "GND_F"), (pcbnew.B_Cu, "GND_B")):
        z = pcbnew.ZONE(b)
        z.SetLayer(layer); z.SetNet(gnd); z.SetAssignedPriority(0)
        z.SetLocalClearance(mm(0.3)); z.SetMinThickness(mm(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(mm(0.3)); z.SetThermalReliefSpokeWidth(mm(0.4))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetZoneName(name)
        o = z.Outline(); o.NewOutline()
        for x, y in full:
            o.Append(mm(OX + x), mm(OY + y))
        b.Add(z)
