#!/usr/bin/python3
"""Routes fr4-deck-placed.kicad_pcb -> fr4-deck.kicad_pcb.

1. pre-routes critical nets by script (place_table.preroute: short fixed tracks, GND vias at pads,
   antenna via fence) so the autorouter cannot take a worse path for them;
2. exports Specctra DSN, runs Freerouting headless (xvfb-run), imports the SES;
3. refills zones and saves.

Freerouting v1.9.0 (GPL-3, https://github.com/freerouting/freerouting/releases/tag/v1.9.0) is
downloaded to $FREEROUTING_JAR (default: hardware/scripts/.cache/freerouting-1.9.0.jar), SHA-256 checked.
"""
import os, sys, subprocess, hashlib, urllib.request
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import place_table

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
KICAD_DIR = os.path.join(ROOT, "hardware", "kicad")
SRC = os.path.join(KICAD_DIR, "fr4-deck-placed.kicad_pcb")
DST = os.path.join(KICAD_DIR, "fr4-deck.kicad_pcb")
JAR = os.environ.get("FREEROUTING_JAR", os.path.join(HERE, ".cache", "freerouting-1.9.0.jar"))
JAR_URL = "https://github.com/freerouting/freerouting/releases/download/v1.9.0/freerouting-1.9.0.jar"
JAR_SHA = "9084a4888937a7f31f857ecc12aa7a37407f51160e4d2892dff9c9bb47ae3102"
PASSES = os.environ.get("FR_PASSES", "40")


def get_jar():
    if not os.path.exists(JAR):
        os.makedirs(os.path.dirname(JAR), exist_ok=True)
        urllib.request.urlretrieve(JAR_URL, JAR)
    h = hashlib.sha256(open(JAR, "rb").read()).hexdigest()
    if h != JAR_SHA:
        raise SystemExit("freerouting jar checksum mismatch: " + h)


def import_ses(b, path):
    """KiCad 7's ImportSpecctraSES only works inside the pcbnew GUI, so parse the SES here.
    SES units: (resolution um 10) -> 0.1 um; Y axis is negated relative to KiCad."""
    import re
    import netlist as nl
    root = nl.parse_sexpr(open(path).read())
    routes = nl.find(root, "routes")[0]
    res = nl.find(routes, "resolution")[0]
    scale = {"um": 1000, "mm": 1000000, "mil": 25400, "inch": 25400000}[res[1]] / float(res[2])  # -> nm
    layers = {b.GetLayerName(l): l for l in range(pcbnew.PCB_LAYER_ID_COUNT)}
    nets = b.GetNetsByName()
    nt = nv = 0
    for net in nl.find(nl.find(routes, "network_out")[0], "net"):
        ni = nets[net[1]]
        for w in nl.find(net, "wire"):
            for path_ in nl.find(w, "path"):
                layer = layers[path_[1]]
                width = int(float(path_[2]) * scale)
                xy = [float(v) for v in path_[3:] if not isinstance(v, list)]
                pts = [pcbnew.VECTOR2I(int(xy[i] * scale), int(-xy[i + 1] * scale)) for i in range(0, len(xy), 2)]
                for a, c in zip(pts, pts[1:]):
                    t = pcbnew.PCB_TRACK(b)
                    t.SetStart(a); t.SetEnd(c); t.SetWidth(width); t.SetLayer(layer); t.SetNet(ni)
                    b.Add(t); nt += 1
        for v in nl.find(net, "via"):
            m = re.search(r"_(\d+):(\d+)_um", v[1])
            dia, drill = (int(m.group(1)) * 1000, int(m.group(2)) * 1000) if m else (600000, 300000)
            via = pcbnew.PCB_VIA(b)
            via.SetPosition(pcbnew.VECTOR2I(int(float(v[2]) * scale), int(-float(v[3]) * scale)))
            via.SetWidth(dia); via.SetDrill(drill); via.SetViaType(pcbnew.VIATYPE_THROUGH)
            via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); via.SetNet(ni)
            b.Add(via); nv += 1
    print("SES import: %d segments, %d vias" % (nt, nv))


def fill(b):
    f = pcbnew.ZONE_FILLER(b)
    f.Fill(b.Zones())


def main():
    get_jar()
    b = pcbnew.LoadBoard(SRC)
    place_table.preroute(b)
    dsn = os.path.join(KICAD_DIR, "fr4-deck.dsn")
    ses = os.path.join(KICAD_DIR, "fr4-deck.ses")
    # freerouting must not route inside zones-as-obstacles: zones are filled after import
    if not pcbnew.ExportSpecctraDSN(b, dsn):
        raise SystemExit("DSN export failed")
    place_table.patch_dsn(dsn)
    if os.path.exists(ses):
        os.remove(ses)
    cmd = ["xvfb-run", "-a", "java", "-jar", JAR, "-de", dsn, "-do", ses, "-mp", PASSES, "-da"]
    print(" ".join(cmd))
    subprocess.run(cmd, check=False, timeout=3600)
    if not os.path.exists(ses):
        raise SystemExit("no SES produced")
    import_ses(b, ses)
    # extra passes: re-export the routed board and let Freerouting rip up and finish what is left
    for k in range(int(os.environ.get("FR_EXTRA", "0"))):
        fill(b)  # plane connections only count once L2/L3 are filled
        b.BuildConnectivity()
        left = b.GetConnectivity().GetUnconnectedCount(True)
        print("unrouted connections after pass %d: %d" % (k + 1, left))
        if left == 0:
            break
        pcbnew.ExportSpecctraDSN(b, dsn)
        place_table.patch_dsn(dsn)
        os.remove(ses)
        subprocess.run(cmd, check=False, timeout=3600)
        if not os.path.exists(ses):
            break
        for t in list(b.GetTracks()):
            if not t.IsLocked():
                b.Remove(t)
        import_ses(b, ses)
    fill(b)
    b.BuildConnectivity()
    print("unrouted connections final: %d" % b.GetConnectivity().GetUnconnectedCount(True))
    place_table.postroute(b)
    fill(b)
    pcbnew.SaveBoard(DST, b)
    place_table.patch_fonts(DST)
    place_table.write_project(DST, [n for n in b.GetNetsByName().keys()])
    print("saved", DST)


if __name__ == "__main__":
    main()
