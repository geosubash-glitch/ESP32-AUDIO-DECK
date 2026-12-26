#!/usr/bin/env python3
"""Write docs/10-pcb/bom.csv from the design table in gen_schematic.py."""
import csv, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_schematic as G
# LCSC numbers confirmed by web search on 2026-12-26 (LCSC/JLCPCB product pages; see electrical-design.md)
VERIFIED = {"C701341", "C54313", "C51118", "C80670", "C107671", "C69901", "C84681", "C7519", "C165948",
            "C2991936", "C22359707", "C700954", "C295747", "C221841", "C114218"}
groups = {}
for p in G.PARTS:
    v = "12x12 tact key" if p["fp"].endswith("SW_PUSH-12mm") else p["val"]
    k = (v, p["fp"], p.get("mpn", ""), p.get("lcsc", ""))
    groups.setdefault(k, []).append(p["ref"])
def keyref(r):
    import re
    m = re.match(r"([A-Z]+)(\d+)", r); return (m.group(1), int(m.group(2)))
rows = sorted(groups.items(), key=lambda kv: keyref(sorted(kv[1], key=keyref)[0]))
out = os.path.join(os.path.dirname(G.ROOT), "docs", "10-pcb", "bom.csv")
with open(out, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Refs", "Qty", "Value", "MPN", "Footprint", "LCSC", "LCSC status", "Side"])
    for (val, fp, mpn, lcsc), refs in rows:
        refs = sorted(refs, key=keyref)
        status = "verified" if lcsc in VERIFIED else ("unverified" if lcsc else "not on LCSC / pick equivalent")
        if fp.startswith(("Resistor_SMD", "Capacitor_SMD")) and lcsc and lcsc not in VERIFIED:
            status = "unverified (JLC basic passive, check)"
        side = "top" if refs[0].startswith("SW") and refs[0] not in ("SW17", "SW18", "SW19") or refs[0] in ("J3", "D18") else "bottom"
        w.writerow([" ".join(refs), len(refs), val, mpn, fp, lcsc, status, side])
print("wrote", out, len(rows), "lines")
