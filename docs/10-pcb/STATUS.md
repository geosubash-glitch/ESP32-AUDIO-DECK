# 10-pcb status (shared: pcb-electrical + pcb-layout)

## pcb-layout

Done
- layout-rules.md (JLCPCB limits, 4-layer stackup, antenna, audio, regulator, USB-C, ESD, key pitch; sources cited)
- placement.md + placement.svg/png (outline 76 x 120 mm, notch for antenna, holes, zones)
- Decisions taken from hf-research / ixd / pcb-electrical: see placement.md "Inputs"

In progress
- hardware/scripts/build_board.py (board from netlist), routing, DRC, fab outputs

Waiting on
- pcb-electrical: hardware/kicad/fr4-deck.net, buzzer footprint choice
- OLED module exact dimensions (vendor) before the case is cut
