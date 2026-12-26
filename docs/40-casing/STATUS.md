# 40-casing status

## casing-designer

Done
- Parametric model, checks and exports: `casing/cad/deck_case.py` (run with /usr/bin/python3), drawings
  module `casing/cad/drawings.py`, font `casing/cad/fonts/` (IBM Plex Mono, OFL).
- Exports in `casing/cad/out/`: assembly STEP/GLB/OBJ, per-part STEP, STL (tray, caps x2 colours, slide
  sleeve), plate laser DXF, check report, model-data.json.
- Drawings `casing/renders/drawings/FR4-C-001.pdf` (2 sheets, also SVG/PNG).
- Design write-up `casing-design.md`.
- Check report: 0 FAIL, 32 PASS, 7 INFO. Body 21.9 mm, 80 x 124, 141 g.
- GLB and material names sent to casing-render.

Open
- Measure a TS-1010DGD-BR04326 sample (body height, button size), then print one cap set and a PETG tray.
- OLED module outline once bought.
- Owner: plate/tray side seam (HF-05) after holding a print.

Needs from others
- pcb-layout: back parts <= 1.1 mm in the cell zone (x 12-64, y 29.5-65), dia 8 keep-out at the six holes,
  key leads trimmed to 1.0 mm (BOARD.md T7).
- lead/owner: order the 103450 cell with leads >= 80 mm.

## casing-verifier

Done
- VERIFICATION.md (independent checks against fr4-deck.kicad_pcb), FINAL-PLAN.md (parts, processes, assembly,
  tolerances, test prints, risks). Model fixed (V-01..V-07), check report 0 FAIL, drawings rev B, GLB re-exported.

Open
- pcb-layout: U4 out of the cell zone (x 17.5-69.5, y 29.5-65.0) if cheap.
- Test prints T1-T8 (FINAL-PLAN s6); owner: side seam after holding a print.
