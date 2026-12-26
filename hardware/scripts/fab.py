#!/usr/bin/python3
"""Fab outputs for hardware/kicad/fr4-deck.kicad_pcb -> hardware/fab/

- DRC report (pcbnew.WriteDRCReport; kicad-cli 7 has no 'pcb drc')
- Gerbers + Excellon drill (kicad-cli), zipped for JLCPCB
- JLCPCB BOM (Comment, Designator, Footprint, LCSC Part #) and CPL (Designator, Mid X, Mid Y, Layer, Rotation)
- layer SVG/PDF plots and a front/back PNG (Chrome headless)
- outline DXF and a board-only STEP (component envelope STEP comes from mech_model.py)
"""
import os, sys, csv, subprocess, zipfile, glob, shutil
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PCB = os.path.join(ROOT, "hardware", "kicad", "fr4-deck.kicad_pcb")
FAB = os.path.join(ROOT, "hardware", "fab")
GERB = os.path.join(FAB, "gerbers")
OX, OY = 50.0, 50.0


def sh(*a):
    print("$", " ".join(a))
    subprocess.run(a, check=True)


def drc():
    b = pcbnew.LoadBoard(PCB)
    rpt = os.path.join(FAB, "drc-report.txt")
    pcbnew.WriteDRCReport(b, rpt, pcbnew.EDA_UNITS_MILLIMETRES, True)
    txt = open(rpt).read()
    print("\n".join(l for l in txt.splitlines() if l.startswith("**")))
    return rpt


def gerbers():
    shutil.rmtree(GERB, ignore_errors=True); os.makedirs(GERB)
    layers = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts"
    sh("kicad-cli", "pcb", "export", "gerbers", "-o", GERB + "/", "-l", layers, "--subtract-soldermask", PCB)
    sh("kicad-cli", "pcb", "export", "drill", "-o", GERB + "/", "--format", "excellon", "--drill-origin", "absolute",
       "--excellon-units", "mm", "--excellon-separate-th", "--generate-map", "--map-format", "pdf", PCB)
    z = os.path.join(FAB, "fr4-deck-gerbers-jlcpcb.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(glob.glob(GERB + "/*")):
            if not f.endswith(".pdf"):
                zf.write(f, os.path.basename(f))
    return z


def bom_cpl():
    b = pcbnew.LoadBoard(PCB)
    groups, cpl = {}, []
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        attr = fp.GetAttributes()
        if attr & pcbnew.FP_EXCLUDE_FROM_BOM or ref.startswith(("H", "FID", "TP")):
            continue
        lcsc = fp.GetProperty("LCSC") if fp.HasProperty("LCSC") else ""
        key = (fp.GetValue(), fp.GetFPID().GetLibItemName().wx_str(), lcsc)
        groups.setdefault(key, []).append(ref)
        if attr & pcbnew.FP_EXCLUDE_FROM_POS_FILES:
            continue
        pos = fp.GetPosition()
        x = pcbnew.ToMM(pos.x) - OX
        y = -(pcbnew.ToMM(pos.y) - OY)  # JLC CPL: Y up, origin at board top-left -> negative Y
        layer = "Top" if fp.GetLayer() == pcbnew.F_Cu else "Bottom"
        rot = fp.GetOrientationDegrees() % 360
        cpl.append([ref, "%.3fmm" % x, "%.3fmm" % y, layer, "%.1f" % rot])
    def natkey(r):
        import re
        m = re.match(r"([A-Z_]+)(\d+)", r)
        return (m.group(1), int(m.group(2))) if m else (r, 0)
    with open(os.path.join(FAB, "fr4-deck-bom-jlcpcb.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fpn, lcsc), refs in sorted(groups.items(), key=lambda kv: natkey(sorted(kv[1], key=natkey)[0])):
            w.writerow([val, ",".join(sorted(refs, key=natkey)), fpn, lcsc])
    with open(os.path.join(FAB, "fr4-deck-cpl-jlcpcb.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for row in sorted(cpl, key=lambda r: natkey(r[0])):
            w.writerow(row)


def plots():
    d = os.path.join(FAB, "plots"); os.makedirs(d, exist_ok=True)
    for name, layers, extra in [
        ("front", "F.Cu,F.SilkS,F.Mask,Edge.Cuts", []),
        ("back", "B.Cu,B.SilkS,B.Mask,Edge.Cuts", ["--mirror"]),
        ("in1-gnd", "In1.Cu,Edge.Cuts", []),
        ("in2-power", "In2.Cu,Edge.Cuts", []),
        ("assembly-front", "F.Fab,F.CrtYd,Edge.Cuts", []),
        ("assembly-back", "B.Fab,B.CrtYd,Edge.Cuts", ["--mirror"]),
    ]:
        out = os.path.join(d, name + ".svg")
        sh("kicad-cli", "pcb", "export", "svg", "-o", out, "-l", layers, "--page-size-mode", "2",
           "--exclude-drawing-sheet", *extra, PCB)
    sh("kicad-cli", "pcb", "export", "pdf", "-o", os.path.join(d, "fr4-deck-layers.pdf"),
       "-l", "F.Cu,In1.Cu,In2.Cu,B.Cu,F.SilkS,B.SilkS,Edge.Cuts", PCB)
    for name in ("front", "back", "assembly-front", "assembly-back"):
        svg = os.path.join(d, name + ".svg"); png = os.path.join(d, name + ".png")
        html = os.path.join(d, "_tmp.html")
        open(html, "w").write('<html><body style="margin:0;background:#fff"><img src="%s" style="width:900px"></body></html>' % os.path.basename(svg))
        subprocess.run(["google-chrome", "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                        "--screenshot=" + png, "--window-size=900,1420", html],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
        os.remove(html)


def mech():
    sh("kicad-cli", "pcb", "export", "dxf", "-o", os.path.join(FAB, "fr4-deck-outline.dxf"), "-l", "Edge.Cuts",
       "--output-units", "mm", "--exclude-refdes", "--exclude-value", PCB)
    sh("kicad-cli", "pcb", "export", "step", "-f", "--board-only", "-o", os.path.join(FAB, "fr4-deck-board.step"), PCB)


if __name__ == "__main__":
    os.makedirs(FAB, exist_ok=True)
    steps = sys.argv[1:] or ["drc", "gerbers", "bom_cpl", "plots", "mech"]
    for s in steps:
        globals()[s]()
