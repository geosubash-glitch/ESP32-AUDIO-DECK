#!/usr/bin/python3
"""Builds hardware/kicad/fr4-deck-placed.kicad_pcb (placed, unrouted) from pcb-electrical's netlist.

Run:  /usr/bin/python3 hardware/scripts/build_board.py
Steps: board + 4-layer stackup + design rules + net classes -> outline, holes, antenna keepout,
fiducials -> footprints from the netlist (stock KiCad 7 libraries) -> placement (place_table.py)
-> GND / power zones. Routing is done afterwards by route.py.
"""
import os, sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import netlist
from placement_spec import *
import place_table

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
KICAD_DIR = os.path.join(ROOT, "hardware", "kicad")
NET_FILE = os.environ.get("NET_FILE", os.path.join(KICAD_DIR, "fr4-deck.net"))
OUT = os.environ.get("OUT_PCB", os.path.join(KICAD_DIR, "fr4-deck-placed.kicad_pcb"))
FP_ROOT = "/usr/share/kicad/footprints"

OX, OY = 50.0, 50.0  # board top-left on the KiCad sheet (mm)
mm = pcbnew.FromMM
def P(x, y): return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


def setup_board():
    b = pcbnew.BOARD()
    b.SetCopperLayerCount(4)
    ds = b.GetDesignSettings()
    ds.SetBoardThickness(mm(1.6))
    ds.m_TrackMinWidth = mm(0.15)
    ds.m_MinClearance = mm(0.15)
    ds.m_ViasMinSize = mm(0.6)
    ds.m_MinThroughDrill = mm(0.2)  # JLC multilayer min drill 0.2 mm (QFN thermal vias in the footprints)
    ds.m_ViasMinAnnularWidth = mm(0.15)
    ds.m_CopperEdgeClearance = mm(0.5)
    ds.m_HoleClearance = mm(0.25)
    ds.m_HoleToHoleMin = mm(0.5)
    ds.m_MinSilkTextHeight = mm(0.8)
    ds.m_MinSilkTextThickness = mm(0.15)
    ns = ds.m_NetSettings
    d = ns.m_DefaultNetClass
    d.SetTrackWidth(mm(0.2)); d.SetClearance(mm(0.2)); d.SetViaDiameter(mm(0.6)); d.SetViaDrill(mm(0.3))
    for name, w, c, vd, vh in place_table.NETCLASSES:
        nc = pcbnew.NETCLASS(name)
        nc.SetTrackWidth(mm(w)); nc.SetClearance(mm(c)); nc.SetViaDiameter(mm(vd)); nc.SetViaDrill(mm(vh))
        ns.m_NetClasses[name] = nc
    return b


def add_outline(b):
    pts = [(NOTCH_W, 0), (BOARD_W, 0), (BOARD_W, BOARD_H), (0, BOARD_H), (0, NOTCH_H), (NOTCH_W, NOTCH_H)]
    for i in range(len(pts)):
        s = pcbnew.PCB_SHAPE(b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.1))
        s.SetStart(P(*pts[i])); s.SetEnd(P(*pts[(i + 1) % len(pts)]))
        b.Add(s)


def load_fp(libfp):
    lib, name = libfp.split(":")
    fp = pcbnew.FootprintLoad(os.path.join(FP_ROOT, lib + ".pretty"), name)
    if fp is None:
        raise RuntimeError("footprint not found: " + libfp)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def add_holes(b, gnd):
    for i, (x, y) in enumerate(MOUNT_HOLES):
        fp = load_fp("MountingHole:MountingHole_3.2mm_M3_Pad_Via")
        fp.SetReference("H%d" % (i + 1)); fp.SetValue("M3")
        fp.Reference().SetVisible(False); fp.Value().SetVisible(False)
        fp.SetPosition(P(x, y))
        fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_BOARD_ONLY)
        for pad in fp.Pads():
            pad.SetNet(gnd)
        # drop the courtyard: the screw head clearance to the switch pins was checked by hand
        # (head 5.5 mm, nearest switch pad edge >= 2.3 mm away), see layout-report.md
        for g in list(fp.GraphicalItems()):
            if g.GetLayer() in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
                fp.Remove(g)
        b.Add(fp)


def add_fiducials(b):
    for n, (side, (x, y)) in enumerate(place_table.FIDUCIALS, 1):
        fp = load_fp("Fiducial:Fiducial_1mm_Mask2mm")
        fp.SetReference("FID%d" % n); fp.SetValue("Fiducial")
        fp.Reference().SetVisible(False); fp.Value().SetVisible(False)
        fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_BOARD_ONLY)
        fp.SetPosition(P(x, y))
        b.Add(fp)  # add before Flip: Flip on a footprint without a board segfaults in KiCad 7
        if side == "B":
            fp.Flip(fp.GetPosition(), False)


def rule_area(b, poly, layers, name, pads=True, pours=True):
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(pads)
    z.SetDoNotAllowCopperPour(pours); z.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET()
    for l in layers:
        ls.AddLayer(l)
    z.SetLayerSet(ls)
    z.SetZoneName(name)
    o = z.Outline(); o.NewOutline()
    for x, y in poly:
        o.Append(mm(OX + x), mm(OY + y))
    b.Add(z)


def add_zone(b, net, layer, poly, prio=0, name="", clearance=0.3, min_w=0.25, thermal=True):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer)
    z.SetNet(net)
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(mm(clearance))
    z.SetMinThickness(mm(min_w))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL if thermal else pcbnew.ZONE_CONNECTION_FULL)
    z.SetThermalReliefGap(mm(0.3)); z.SetThermalReliefSpokeWidth(mm(0.4))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetZoneName(name)
    o = z.Outline(); o.NewOutline()
    for x, y in poly:
        o.Append(mm(OX + x), mm(OY + y))
    b.Add(z)
    return z


def board_poly(inset=0.0):
    i = inset
    return [(NOTCH_W + i, i), (BOARD_W - i, i), (BOARD_W - i, BOARD_H - i), (i, BOARD_H - i),
            (i, NOTCH_H + i), (NOTCH_W + i, NOTCH_H + i)]


def main():
    comps, nets = netlist.read(NET_FILE)
    b = setup_board()
    add_outline(b)

    netinfo = {}
    for name in nets:
        ni = pcbnew.NETINFO_ITEM(b, name)
        b.Add(ni)
        netinfo[name] = ni
    pinnet = {}
    for name, nodes in nets.items():
        for ref, pin in nodes:
            pinnet[(ref, pin)] = name

    fps = {}
    for ref, c in sorted(comps.items()):
        if not c["footprint"]:
            print("WARN no footprint:", ref); continue
        fp = load_fp(c["footprint"])
        fp.SetReference(ref); fp.SetValue(c["value"])
        for k, v in c["fields"].items():
            if k in ("LCSC", "MPN", "Manufacturer") and v:
                fp.SetProperty(k, v)
        for pad in fp.Pads():
            n = pinnet.get((ref, pad.GetNumber()))
            if n:
                pad.SetNet(netinfo[n])
        b.Add(fp)
        fps[ref] = fp

    place_table.place(b, fps, comps, nets, pinnet, P)

    gnd = netinfo.get("/GND")
    add_holes(b, gnd)
    add_fiducials(b)

    allcu = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
    for poly, nm in place_table.antenna_keepouts():
        rule_area(b, poly, allcu, nm)
    import math
    for side, (fx, fy) in place_table.FIDUCIALS:  # 3 mm clear copper ring around each fiducial (JLC guidance)
        poly = [(fx + 1.6 * math.cos(a * math.pi / 8), fy + 1.6 * math.sin(a * math.pi / 8)) for a in range(16)]
        rule_area(b, poly, [pcbnew.F_Cu if side == "F" else pcbnew.B_Cu], "FID_CLEAR", pads=False)
    # keep front tracks out from under the silk labels (they show through the black mask)
    for txt, x0, y0, x1, y1 in place_table.silk_boxes(0.3):
        z = pcbnew.ZONE(b)
        z.SetIsRuleArea(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(False)
        z.SetDoNotAllowPads(False); z.SetDoNotAllowCopperPour(False); z.SetDoNotAllowFootprints(False)
        z.SetLayer(pcbnew.F_Cu); z.SetZoneName("SILK_" + txt[:12])
        o = z.Outline(); o.NewOutline()
        for x, y in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
            o.Append(mm(OX + x), mm(OY + y))
        b.Add(z)
    for poly in place_table.edge_keepouts():
        rule_area(b, poly, allcu, "EDGE_CLEAR", pads=False, pours=False)

    add_zone(b, gnd, pcbnew.In1_Cu, board_poly(0.5), 0, "GND_L2", thermal=False)
    # F.Cu / B.Cu GND pours are added after routing (route.py -> place_table.postroute) so the
    # autorouter does not see them as obstacles
    for net, layer, poly, prio in place_table.power_zones():
        if net in netinfo:
            add_zone(b, netinfo[net], layer, poly, prio, net + "_pour", thermal=False)

    pcbnew.SaveBoard(OUT, b)
    place_table.patch_fonts(OUT)
    place_table.check_silk_file(OUT)
    # net classes are stored in the .kicad_pro; write patterns there
    place_table.write_project(OUT, list(nets))
    print("saved", OUT, "footprints:", len(fps), "nets:", len(nets))


if __name__ == "__main__":
    main()
