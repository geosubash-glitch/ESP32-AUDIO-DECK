#!/bin/sh
# Regenerate schematic, netlist, PDF and run the netlist ERC. Run from anywhere.
set -e
H="$(cd "$(dirname "$0")/.." && pwd)"
python3 "$H/scripts/gen_schematic.py"
kicad-cli sch export netlist -o "$H/kicad/fr4-deck.net" "$H/kicad/fr4-deck.kicad_sch"
kicad-cli sch export pdf -o "$H/fab/fr4-deck-schematic.pdf" "$H/kicad/fr4-deck.kicad_sch"
python3 "$H/scripts/erc_check.py"
