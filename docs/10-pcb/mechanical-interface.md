# FR4 Deck v2: PCB mechanical interface

For the case design. Source of truth: `hardware/scripts/placement_spec.py` and the board file
`hardware/kicad/fr4-deck.kicad_pcb`. If this file and the board disagree, the board wins; tell pcb-layout.

Coordinates: front view (key side facing you), millimetres, origin at the board's top-left corner,
x to the right, y downwards. Z = 0 is the front copper face, the back face is Z = -1.6.

## Files

| File | What |
|---|---|
| `hardware/fab/fr4-deck-outline.dxf` | Edge.Cuts outline in mm. The KiCad sheet offset applies: board top-left is at (50, 50) in the DXF |
| `hardware/fab/fr4-deck-board.step` | bare board with holes (kicad-cli; no parts because the KiCad 3D model library is not installed here) |
| `hardware/fab/fr4-deck-envelope.step` | board plus one box per part (courtyard x nominal height); front parts up, back parts down |
| `hardware/fab/component-envelopes.csv` | the same boxes as a table, with the source of each height |
| `docs/10-pcb/placement.png` | front-view placement drawing |

## Board

| Item | Value |
|---|---|
| Outline | 76.0 x 120.0 mm, square corners |
| Notch (antenna) | x 0 to 6.5, y 0 to 21.5. No FR4 under the ESP32 antenna |
| Thickness | 1.6 mm FR4, 4 layers, black mask, white silk (finish chosen at order) |
| Mounting holes | 6 x 3.2 mm plated, 6.4 mm pad on both sides, tied to GND (case uses M2.5 screws) |
| Hole centres | (3.9, 39.0) (72.1, 3.9) (3.9, 70.0) (72.1, 70.0) (22.0, 116.1) (72.1, 116.1) |
| Boss keep-clear, back | dia 8.0 mm around each hole: no parts (agreed with casing) |
| Battery zone, back | x 17.5 to 69.5, y 29.5 to 65.0 (cell x 18.0 to 69.0, y 30.0 to 64.5): only parts up to 1.1 mm (passives, SOD-323, SOT-23); key leads cut to 1.0 mm or less |

## Front side (Z > 0)

| Item | Position | Height above board | Note |
|---|---|---|---|
| 16 keys, 12 x 12 mm tact | switch centres: x = 13, 29, 45, 63; y = 46, 62, 78, 94 | 4.3 mm to actuator top (XUNPU TS-1010DGD-BR04326); 7.3 mm with the alternate C318938 | pitch 16.0 mm; column 4 is 18.0 mm from column 3. Pin grid 12.5 x 5.0 mm assumed (datasheet not reachable) |
| OLED module 1.3 in on J3 | module centre (38.0, 19.75), 35.4 x 33.5 mm | about 5.9 mm to glass top (2.5 header, 1.6 PCB, 1.8 glass) | ASSUMPTION: vendor module size. Casing shims it 0.6 mm to meet the plate aperture |
| J3 header holes | 4 holes, 2.54 mm pitch, centred on x = 38.0, y = 4.5 | 2.5 mm plastic | pin order GND VCC SCL SDA must match the module bought |
| Charge LED D18 (0603) | (38.0, 113.5) | 0.8 mm | needs a light pipe or a clear window |
| Silkscreen | function words under keys, product block y 104 to 111.2, edge rulers y 40 to 100 | flat | KiCad stroke font: IBM Plex Mono is not installed here |

## Back side (Z < -1.6)

| Item | Position | Height below back face | Note |
|---|---|---|---|
| ESP32-WROOM-32E U1 | body x 0 to 25.6, y 2.5 to 20.5; antenna end x 0 to 6.2 over the notch | 3.2 mm | no metal within 15 mm of the antenna end (screws, inserts, foil, metallic paint) |
| 3.5 mm jack J2 | opening on the top edge, plug axis x = 61.5; body y 0 to about 18 | 5.0 mm (ASSUMPTION) | snout 0.5 mm past the top edge |
| USB-C J1 | opening on the bottom edge, centre x = 38.0 | 3.3 mm | receptacle front 0.6 mm past the bottom edge |
| Power slide SW17 (C&K PCM12) | right edge, y = 107.0 | 1.5 mm body | knob tip 1.0 mm past the right edge, slides along y. The case recesses and guards it |
| microSD J5 (Hirose DM3AT) | left edge, card centre y = 109.0 | 2.0 mm | card enters from the left; slot face 0.4 mm inside the edge; push-push |
| Battery connector J4 (JST PH side entry) | centre (62.0, 114.5), opening facing up | 5.5 mm (ASSUMPTION) | lead comes down from the cell behind the keys |
| Buzzer BZ1 (CMT-8504) | centre (29.0, 70.0), 8.5 x 8.5 mm, body top edge y 65.75 (outside the battery zone) | 3.0 mm | sound hole in the middle; a vent in the tray behind it helps |
| BOOT / RESET SW18, SW19 | near (34, 6) and (34, 14.5) | 2.5 mm | service only |
| Key switch leads | each key: centre x +/- 6.25, centre y +/- 2.5 | cut to 1.0 mm or less | insulating sheet between leads and the cell |
| All other parts | resistors, caps, QFN, SOT, SOIC | 1.75 mm or less | |

## Heights: checked and not checked

Vendor datasheet pages could not be opened in this session (network policy). The jack (5.0 mm) and battery
connector (5.5 mm) heights are estimates; check them on the real parts before printing the case. The ESP32
(3.1 mm), USB-C (3.26 mm), DM3AT (about 2 mm), CMT-8504 (3 mm) and key (4.3 mm) values come from part
listings and datasheet summaries.
