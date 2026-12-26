# Casing final plan, FR4 Deck v2

Decided 2026-12-26 after verification (`VERIFICATION.md`). Where this file and `casing-design.md` differ, this
file wins. Model and exports: `casing/cad/deck_case.py` (run with `/usr/bin/python3`), `casing/cad/out/`.
Drawings: `casing/renders/drawings/FR4-C-001.pdf` rev B. `ASSUMPTION` marks numbers that need a part in hand
or a quote.

## 1. What changed from the designer's v1

| Item | v1 | Final | Reason |
|---|---|---|---|
| Jack opening | x 64.0 | x 61.5 | J2 is at 61.5 on the board; v1 would have half-blocked the plug |
| Cell position | board x 12.5-63.5 | x 18.0-69.0 (y unchanged 30.0-64.5) | Pouch foil 15 mm from the antenna, same rule as the screws |
| Cell lead | out of the right rib, down the right side | out of the lower rib at x 59.5-67.5, straight down to J4 | Clear of the H4 boss; route about 65 mm, keep the >= 80 mm lead order |
| Fasteners | M3 x 12 button head, M3 x 5.7 insert, OD 6 spacer/washer | M2.5 x 12 button head, M2.5 x 4 insert, OD 5 spacer/washer | Plate web at H1: through-cut 1.92 -> 2.17 mm, over the 2.0 sheet thickness |
| Boss top | square edge | 0.5 x 45 deg chamfer | SW1 lead pad 3.81 mm from H1 |
| Cap free play up | 0.30 | 0.15 | Less rock and rattle |
| Drawing | rev A, labels overlapping | rev B | Section 5 of VERIFICATION.md |

Body stays 80 x 124 x 21.9 mm, 138 g (PCB and cell weights assumed).

## 2. Part list

| # | Part | Qty | Prototype (1-5) | Small batch (50-500) |
|---|---|---|---|---|
| 1 | Tray, `out/stl/tray.stl` | 1 | FDM PETG, 0.4 nozzle, 3 perimeters, 0.2 layers, open side up, no supports | MJF PA12, grey dye or bead-blast + paint near RAL 7044 (quote: JLC3DP, or an Indian MJF bureau); fallback dyed black |
| 2 | Front plate, `out/plate-laser.dxf` (CUT, ENGRAVE_1.0_DEEP) | 1 | Cast acrylic 2.0 clear, local laser job shop | Polycarbonate 2.0 clear, laser or CNC; ask the shop how they cut PC (laser leaves a brown edge on PC; CNC routing avoids it) |
| 3 | Number caps, `out/stl/caps_number_x12_ral9002.stl` | 12 | SLA (Formlabs-class or a bureau), sanded, legends paint filled | SLA or MJF, pad print or laser mark |
| 4 | A-D caps, `out/stl/caps_AD_x4_ral7024.stl` | 4 | as above | as above |
| 5 | Slide sleeve, `out/stl/slide_sleeve.stl` | 1 | SLA, painted RAL 2004 | same |
| 6 | Screw M2.5 x 12 socket button head, A2 | 6 | Accu SSB-M2.5-12-A2 (dk 4.7, k 1.5, hex 1.5) or equal | same |
| 7 | Heat-set insert M2.5, brass | 6 | CNC Kitchen or ruthex M2.5; hole from their sheet (model: 3.6, L 4.0, ASSUMPTION) | same |
| 8 | Spacer M2.5 x 4, OD 5, PA66, unthreaded | 6 | | |
| 9 | Washer DIN 433 M2.5, PA66, 5.0 x 0.5 | 6 | | |
| 10 | Li-Po 103450 ~1800 mAh, protected, JST-PH, lead >= 80 mm (route about 65 mm) | 1 | as in aesthetics FINAL-PLAN s5 | |
| 11 | Double-sided tape 0.1 mm, polyimide tape 0.05 mm over the key leads | 1 each | | |
| 12 | Back label, vinyl of `docs/00-brief/label.png` | 1 | | |

## 3. Assembly

1. Inserts into the six bosses with an iron and an M2.5 insert tip, flush with the chamfered top.
2. One strip of polyimide tape over the key leads behind rows 1-2 (the cell lies under them).
3. Cell taped into its rib pocket, lead out of the lower rib gap, down to J4. Plug it in.
4. Board into the tray onto the bosses.
5. Spacers and washers over the six holes.
6. Caps onto the switches, lip down.
7. Plate over the caps. Six screws, 0.2 N m (ASSUMPTION, check on the first plate), or by hand: stop when the
   head seats.
8. Orange sleeve onto the slide knob through the side slot.

## 4. Tolerances

| Feature | Value | Note |
|---|---|---|
| Printed tray | +/-0.2 | General, drawing title block |
| Laser plate | +/-0.1 on profile; sheet thickness measured, accept 1.9-2.1 | Cast sheet thickness varies (Sculpteo: up to 20 % on continuous cast) |
| Cap in plate hole | 0.30 per side | Tighten to 0.20 for the batch if caps rattle |
| Cap free play up | 0.15 | Set by plunger length; never let the lip preload the switch |
| Board to tray wall | 0.30 | |
| Screw hole in plate | 2.9 for M2.5 | |
| Insert pilot | from the insert sheet, -0/+0.1 (Accu's tolerance on its M3 hole) | |

## 5. Thickness margin (0.1 mm)

The nominal body is 21.9 mm against a 22 mm judgement limit (HF-02). On assumed tolerances it lands between
21.35 and 22.45 mm. The plan:

1. Measure the acrylic sheet before cutting; reject over 2.1 mm.
2. Measure the first assembled unit. Up to 22.3 mm is accepted: HF-02 is a judgement value, 0.3 mm is not
   something the hand finds, and the owner's grip test decides.
3. If more margin is wanted, in this order: cut the air above the zone budget from 0.4 to 0.2 mm (-0.2; only
   after U4 moves out of the cell footprint), then a 1.0 mm floor under the cell on the MJF tray (-0.2). Both
   are one-line parameter changes (`AIR_ABOVE`, `FLOOR_T`).
4. Fallback that always works: an 8 mm cell (about 1,200-1,500 mAh) gives about 20 mm.

## 6. Test-print plan

| Step | What | Pass |
|---|---|---|
| T1 | One key switch sample measured (height, body height, button size, travel) | Values in `deck_case.py` updated, model re-run, 0 FAIL |
| T2 | Insert test boss in PETG (3 holes: sheet value, -0.1, +0.1) | Insert flush, does not spin at 0.2 N m |
| T3 | One cap of each type plus three plunger lengths (-0.1, 0, +0.1) on a strip | Cap does not preload the switch, free play <= 0.2, clicks at the centre and at a corner |
| T4 | Plate cut from the measured sheet; six screws at 0.2 N m, then 10 open/close cycles | No crack or craze at H1-H6 |
| T5 | Full PETG tray, assembled | 0 interference, cell sits flat, thickness measured |
| T6 | Plugs: the owner's IEM plug and two other 3.5 mm plugs; three USB-C cables | All seat fully; note any that do not |
| T7 | HF T1/T2 grip and eyes-free tests (ixd FINAL-PLAN), including the side seam | Owner decides the seam |
| T8 | Bluetooth range with the case closed vs board bare | No large drop; if there is, look at the OLED module and cell first |

## 7. Open risks

1. Key switch (TS-1010DGD-BR04326): no datasheet, single source. Every cap and stack number depends on T1.
2. Plate cracking: reduced by M2.5 and the torque limit, not removed. Polycarbonate for the batch.
3. Side seam vs HF-05: owner decision after T7.
4. Plug and cable boots larger than the openings (T6).
5. U4 is 1.45 mm tall at the cell's top edge. It clears the cell by 1.05 mm, but uses the margin. Asked
   pcb-layout to move it out of the zone.
6. OLED module and its glass: ASSUMPTION until bought; the aperture is cut from that number.
7. M2.5 insert dimensions not confirmed (T2).
8. Antenna: the 15 mm keep-out is the project rule; Espressif's text could not be opened here. The OLED module
   at about 14 mm is a board-level risk already logged by pcb-electrical (fallback WROOM-32UE).
9. MJF in grey: needs a quote; fallback black tray.
