# Casing verification, FR4 Deck v2

Checked 2026-12-26 against `hardware/kicad/fr4-deck.kicad_pcb` (the routed board, newer than
`fr4-deck-placed.kicad_pcb`) and `hardware/scripts/placement_spec.py`. Decisions that follow from this are in
`FINAL-PLAN.md`.

Verdict: **pass with corrections.** One real fault (jack opening 2.5 mm off the jack), one keep-out breach (cell
pouch near the antenna) and one weak spot (plate web at H1) were found and fixed in the model. The rest of the
design holds. Model re-run after the fixes: 0 FAIL, 35 PASS, 8 INFO (`casing/cad/out/check-report.txt`).

## 1. Re-run

`cd casing/cad && /usr/bin/python3 deck_case.py` runs in about 2 min 20 s (20 s with `--no-draw`) and writes
everything listed in `casing-design.md` section 4. The first re-run, before any change, matched the designer's
report line for line except the tallest part over the cell, which moved from R34 to D4 (both 1.1 mm) because the
board had been re-routed. Stack and body thickness unchanged at 21.9 mm.

## 2. Independent checks against the board

Done with my own script reading the board through `pcbnew` (pads, Fab and courtyard layers), not the casing
script's data.

| Check | Found | Result |
|---|---|---|
| Key caps on switches | All 16 switch centres from the pads (12.5 x 5.0 pad grid) equal `placement_spec.py` to 0.01 mm | OK |
| Jack J2 opening | Board: plug axis x 61.5 (J2 peg holes at (61.5, 5.5) and (61.5, 12.5)). Case: opening at x 64.0, and the jack body in the model was typed in at x 61-67, so the interference check could not see the error | **Fault, fixed**: opening and body now come from the board |
| USB-C J1, slide SW17, microSD J5 | Fab centres x 38.00, y 107.00, y 109.00: same as the case | OK |
| Back parts in the cell zone | 0603 R/C, BAT54WS (SOD-323, 1.1 max), key leads, and U4 LP5907MFX in SOT-23-5 at (42.0, 31.0). The script gave every part not in its table 1.1 mm, so U4 was counted at 1.1. TI's DBV outline is 1.45 max | U4 is 0.35 over the 1.1 budget, but its underside is still 1.05 mm above the cell top (>= the 1.0 swell room). Not blocking; board asked to move it |
| Cell pouch vs antenna | Cell at x 12.5 was 11.4 mm in plan from the antenna region (0-6.2, 2.5-20.5). The pouch is aluminium laminate, so it falls under the same 15 mm keep-out the screws are held to (`mechanical-interface.md`: no metal, foil or metallic paint within 15 mm) | **Breach, fixed**: cell moved to x 18.0, 15.15 mm |
| Screws and inserts vs antenna | Nearest is H1, 16.15 mm with the M2.5 head (15.65 with M3) | OK |
| OLED module vs antenna | About 14.1 mm (assumed module outline). Board-level item, already listed by pcb-electrical | Not a casing item |
| Bosses (dia 8) vs back parts | Nearest bodies: D21 4.18 mm from H2, R25 4.15 from H5, R7 4.27 from H6: all outside r 4.0. SW1's lead pad edge is 3.81 mm from H1, inside the boss face | Fixed with a 0.5 x 45 deg chamfer on every boss top (contact face r 3.5, still covers the 6.4 mm hole pad) |
| Tracks under the bosses | One non-GND back track within r 4 of H1, two at H5. Plastic boss on solder mask | OK, no short path |
| Interference, all case parts vs all modelled parts | 0 pairs (after the jack fix the jack body is the real one) | OK |

## 3. Manufacturing

| Item | Guidance | Design | Result |
|---|---|---|---|
| FDM walls | Hubs: 0.8 mm minimum | 1.7 side, 1.2 floor | OK |
| MJF walls | Not re-checked here; HP's guide is usually quoted at about 0.5-1.0 mm. ASSUMPTION | 1.2 minimum | OK on any quoted figure |
| Heat-set insert boss, M3 (as designed) | Accu HTBI-M3: 4.0 mm hole, -0/+0.1, minimum wall 1.8 mm; MakerWorld PLA test found 4.1 best | 4.0 hole, 2.0 wall | OK, but see the M2.5 change |
| Heat-set insert, M2.5 (after the change) | No vendor sheet could be opened. Accu does not list a heat-fix insert in M2.5. Model uses L 4.0, OD 4.0, hole 3.6 as ASSUMPTION | wall 2.2, engagement 4.0 >= 3.75 (1.5 d) | Set the hole from the bought insert's sheet; print a test boss first |
| Laser-cut acrylic web | Sculpteo: minimum distance between cut paths = sheet thickness (2.0). Acrylite (drilled holes): hole centre >= 1.5 x hole diameter from an edge. Pololu: cast acrylic cracks less than extruded; cut screw holes by laser, do not drill | M3: seat web 0.62, through web 1.92 (under 2.0). M2.5: 1.12 / 2.17. Edge distance 5.75 >= 4.35 | **Fixed** by M2.5 |
| Screw torque into acrylic | No published figure found for a 2 mm cast sheet clamped on nylon. ASSUMPTION: 0.2 N m with a torque driver, stop when the head seats | in drawing note 6 and assembly order | Test on the first plate, see FINAL-PLAN |
| SLA caps | Roof under legend 1.2 / 0.9 vs 0.8 used as a minimum; plunger dia 3.0; lip 0.5 thick | | OK; lip is the thinnest part, check on the first print |
| Tolerance on plate thickness | Sculpteo: continuous-cast acrylic can vary up to 20 %. ASSUMPTION for a 2 mm sheet from a local shop: +/-0.2 | | Measure the sheet before cutting |

## 4. Human factors

| Item | Value | Need | Result |
|---|---|---|---|
| Body thickness | 21.9 nominal; 21.35-22.45 worst case on assumed tolerances (sheet 0.2, spacer 0.1, washer 0.05, board 0.1, printed floor 0.1) | HF-02 22 (judgement) | Nominal OK; see margin plan |
| Width / mass | 80.0 / 138 g (PCB 45 g and cell 38 g assumed) | 80 / 200 g | OK |
| Cap proud | 1.5 numbers, 1.0 A-D (A-D 0.5 lower, flat, 1 mm bevel, plus the 2 mm wider gap) | HF-11, HF-12 | OK |
| Dot on 5 | dia 1.5, 0.6 high | HF-12 0.5-0.8 | OK |
| Edges | R4 plan, 1 mm chamfer front and back | HF-04 R >= 3, >= 1 mm | OK |
| Screw heads | 0.5 proud with M2.5 (0.65 with M3), below the A-D caps | HF-05 nothing proud in the grip | OK. H3 and H4 sit on the side edges at y 70, which is in the grip zone, but flush-ish and below cap height |
| Side seam | plate/tray line 2 mm below the face, all round | HF-05 asks for seam-free sides | Not met, by choice; owner decides after holding a print |
| USB-C opening | 13.0 x 7.2, receptacle face 1.4 inside | USB Type-C spec plug overmould 12.35 x 6.5 (recalled; the USB-IF document needs a login and was not opened) | OK for spec-size overmoulds; oversize cable boots will stop short. Test with the owner's cables |
| Jack opening | dia 9, jack face 1.5 inside | 3.5 mm plug sleeve OD 3.5. No published plug-boot limit found; OpenAT guide uses a 7 mm hole for PCB jacks | Straight plugs with housings up to about 8.6 mm seat. Fat or right-angle boots will not. Test with the owner's IEMs |

## 5. Drawing

Sheet 1 fixes in `drawings.py` (regenerated, rev B):
- Detail B: the two levels below the frame (-14.1 cell bottom, -15.4 back face) are now the last lines of the
  Z column instead of loose text under the frame; NOTES are placed from the column's real bottom, so they cannot
  overlap whatever the stack does.
- Jack label moved left of the opening; dimension now 63.5 (jack at x 61.5).
- OLED width (35.1) moved below the aperture, off the module outline.
- microSD label set vertically in the margin beside the slot, off the left view.
- Power slide note moved right of the view with a leader.
- USB-C: the dimension reads 13.0; the opening size sits outside the view on a leader.
- Note 6 and the parts list now say M2.5; assembly order says 0.2 N m, 1.5 mm key, lead out of the lower rib.

## 6. Changes made to the model (deck_case.py)

| # | Change | Why |
|---|---|---|
| V-01 | `JACK_X` 64.0 -> 61.5; J2 body from the board's Fab box | Jack opening was off the jack |
| V-02 | `BAT_C` x 38.0 -> 43.5 (cell x 18.0-69.0); rib gap moved to the lower rib, x 59.5-67.5 | Antenna keep-out; the lead now drops straight to J4 at x 62 and avoids the H4 boss |
| V-03 | M3 -> M2.5: screw M2.5 x 12 button head (Accu SSB-M2.5-12-A2: dk 4.7, k 1.5, hex 1.5), plate hole 2.9, seat 5.0, insert M2.5 x 4 (ASSUMPTION), spacer and washer OD 5 | Plate web at H1 |
| V-04 | Boss top chamfer 0.5 x 45 deg | SW1 lead pad inside the boss face at H1 |
| V-05 | `LIP_GAP` 0.3 -> 0.15; check rewritten | The old check read "lip gap >= travel", but the lip moves away from the plate when pressed. The gap is free play upward, and smaller is better as long as it never preloads the switch |
| V-06 | Height table: SOT-23-5 1.45, SOT-23 1.12, SOD-323 1.1. Stack set by the agreed 1.1 budget; new check: each part over the cell vs the cell's swell room | U4 was being counted at 1.1 |
| V-07 | New checks: openings vs board connectors (<= 0.2), cell pouch to antenna, through-cut web >= sheet thickness, insert OD in the antenna check, thickness tolerance stack | The faults above were not caught by the old checks |

## 7. Not verified

- Espressif's own wording for the 15 mm clearance: docs.espressif.com, documentation.espressif.com and
  jlcpcb.com cannot be reached from this session. The 15 mm figure is the project's rule from
  `placement_spec.py` / `mechanical-interface.md`; a JLCPCB blog summary seen in search results gives the same number.
- TI DBV 1.45 mm height and the USB-C 12.35 x 6.5 overmould: from memory of the documents, not re-opened.
- M2.5 insert dimensions; key switch body height (3.5) and button size; OLED module stack; jack and JST heights.
- Accu M2.5 screw data comes from a search-result extract of the vendor page.

Sources: Accu SSB-M2.5-3-A2 page (accu-components.com/au/socket-button-screws/8089-SSB-M2-5-3-A2); Accu HTBI-M3
(accu-components.com/us/brass-threaded-inserts/845137-HTBI-M3-BR); Accu insert hole chart
(accu-components.com/p/488-threaded-insert-hole-size-charts-for-3d-printing-pla-petg-resin); MakerWorld insert
test (makerworld.com/models/198751); Sculpteo acrylic guide (sculpteo.com/en/lasercutting/laser-cutting-materials/acrylic-material/);
Acrylite hole-to-edge (acrylite.co knowledge base); Pololu laser cutting materials (pololu.com/docs/0J24);
OpenAT 3.5 mm jack guide (makersmakingchange.github.io/OpenAT_Design_Guide); TI LP5907 product page (ti.com/product/lp5907).
