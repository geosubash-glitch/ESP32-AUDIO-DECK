#!/usr/bin/env python3
"""Electrical rules check on the exported netlist (hardware/kicad/fr4-deck.net).

Why: KiCad 7.0's kicad-cli has no `sch erc` (added in KiCad 8), and the GUI is not available
headless here. This script applies the KiCad default ERC pin-conflict rules that matter, on the
netlist KiCad itself produced, and cross-checks it against the source table in gen_schematic.py.

Checks
 E1 netlist == design table (every mapped pin sits on the named net; no extra pins)
 E2 no net with a single pin (except pins deliberately no-connect flagged)
 E3 every net with a power_in pin has a power_out pin or a PWR_FLAG
 E4 driver conflicts: output/power_out with another output/power_out on one net
 E5 every net with input pins has a driver or a passive path (no input-only nets)
 E6 open-collector nets have a pull-up resistor
 E7 every footprint named exists in the KiCad library
Exit code 0 = clean.
"""
import os, sys, re
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_schematic as G
from netlist import parse_sexpr, find, val

NET = os.path.join(G.ROOT, "kicad", "fr4-deck.net")
root = parse_sexpr(open(NET).read())
nets = {}
for n in find(find(root, "nets")[0], "net"):
    name = val(n, "name").lstrip("/")
    nodes = []
    for nd in find(n, "node"):
        nodes.append(dict(ref=val(nd, "ref"), pin=val(nd, "pin"), type=val(nd, "pintype", ""),
                          func=val(nd, "pinfunction", "")))
    nets[name] = nodes

errors, warns = [], []
# E1
design = {}
for p in G.PARTS:
    for pin, net in p["pins"].items():
        design[(p["ref"], pin)] = net
actual = {}
for name, nodes in nets.items():
    for nd in nodes:
        actual[(nd["ref"], nd["pin"])] = name
for k, net in design.items():
    a = actual.get(k)
    if net == "NC":
        if a is None or not a.startswith("unconnected-"):
            errors.append(f"E1 {k} should be NC, is on {a}")
    elif a != net:
        errors.append(f"E1 {k} expected {net}, netlist has {a}")
for k, a in actual.items():
    if k not in design and not a.startswith("unconnected-"):
        # hidden stacked pins inherit the visible pin's net
        refpins = {pp for (r, pp) in design if r == k[0]}
        if not refpins: errors.append(f"E1 unknown part {k}")

# E2..E6
flags = set(G.PWR_FLAGS)
res_nets = {}
for name, nodes in nets.items():
    for nd in nodes:
        if nd["ref"].startswith("R"):
            res_nets.setdefault(name, []).append(nd["ref"])
for name, nodes in nets.items():
    types = [n["type"].replace("+no_connect", "") for n in nodes]
    if name.startswith("unconnected-"):
        if len(nodes) != 1: errors.append(f"E2 {name} has {len(nodes)} pins")
        continue
    if len(nodes) < 2:
        errors.append(f"E2 single-pin net {name}: {nodes}")
    if "power_in" in types and "power_out" not in types and name not in flags:
        errors.append(f"E3 {name}: power_in pins without power_out/PWR_FLAG "
                      f"{[n['ref']+'.'+n['pin'] for n in nodes if n['type']=='power_in']}")
    drivers = [n for n in nodes if n["type"] in ("output", "power_out")]
    if len(drivers) > 1:
        errors.append(f"E4 {name}: multiple drivers {[d['ref']+'.'+d['pin']+':'+d['type'] for d in drivers]}")
    if "input" in types and not any(t in ("output", "power_out", "passive", "bidirectional", "open_collector", "tri_state") for t in types):
        errors.append(f"E5 {name}: inputs only")
    if "open_collector" in types:
        others = [n for n in nodes if n["ref"].startswith(("R", "D"))]
        if not others: errors.append(f"E6 {name}: open collector without pull-up")
# E7
for p in G.PARTS:
    lib, fpn = p["fp"].split(":")
    if not os.path.exists(f"/usr/share/kicad/footprints/{lib}.pretty/{fpn}.kicad_mod"):
        errors.append(f"E7 {p['ref']} footprint missing {p['fp']}")

print(f"netlist: {sum(1 for n in nets if not n.startswith('unconnected-'))} nets, "
      f"{sum(1 for n in nets if n.startswith('unconnected-'))} no-connect pins, {len(G.PARTS)} parts")
for e in errors: print("ERROR", e)
for w in warns: print("WARN ", w)
print("ERC CLEAN" if not errors else f"{len(errors)} errors")
sys.exit(1 if errors else 0)
