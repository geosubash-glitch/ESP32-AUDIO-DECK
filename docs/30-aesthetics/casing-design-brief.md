# Casing design brief, FR4 Deck v2

Brief for the casing design. Read with: `docs/20-interaction/hf-requirements.md` (HF-xx),
`docs/10-pcb/placement.md` and `mechanical-interface.md` (board coordinates, origin top-left, front view),
`styling-directions.md` (direction B and its rules), `cmf.md`, `moodboard.png` (our own drawing).
Board coordinates always win over this brief; if they change, follow the board and post the change on coordination/BOARD.md.
Final decisions: `FINAL-PLAN.md` in this folder (it wins over this brief where they differ).

## 1. What you are designing

Direction B "Clear Cassette": the black PCB is the front face, seen through one flat 2.0 mm clear plate; a
warm grey printed tray closes the back and holds the battery. Side view reads plate / board line / tray.
Positioning: an open pocket music deck you work by feel (positioning.md). It must look finished, survive a
pocket, and open with one screwdriver.

## 2. Must-haves (from HF and the board)

| # | Requirement | Source |
|---|---|---|
| M1 | Width <= 80 mm (board 76 x 120 mm, so walls <= 2 mm a side) | HF-01 |
| M2 | Thickness <= 22 mm at the grip; target 18-20 mm, constant (slab) | HF-02, styling |
| M3 | Mass <= 200 g with battery | HF-03 |
| M4 | Plan corners R >= 3 mm (use R4); hand-contact edges R1 or 1 mm chamfer; nothing sharp | HF-04 |
| M5 | Sides and lower half free of seams, proud screws, sharp parting lines; top 20 mm not a grip zone | HF-05 |
| M6 | Jack opening top edge, USB-C bottom edge, usable while charging; openings fit a typical plug overmould (check 3.5 mm L-plug and USB-C cable boots) | HF-06 |
| M7 | Power slide on right edge, knob >= 0.5 mm below the case surface or guarded | HF-07 |
| M8 | Charge LED visible from the front (LED at board (38, 113.5) under the clear plate) | HF-08, pcb-layout |
| M9 | Key caps 12.0 x 12.0 mm at 16.0 mm pitch, A-D column 18.0 mm from column 3; cap centres x = 13, 29, 45, 63; y = 46, 62, 78, 94 | HF-09, placement.md |
| M10 | Caps 1.0-1.5 mm proud of the plate; plate is the web between keys; dished tops on number keys | HF-11 |
| M11 | Dot on key 5 (0.5-0.8 mm high, ~1.5 mm dia); A-D caps different by touch (suggest 0.5 mm lower, flat top) | HF-12 |
| M12 | Legends on caps (1-9, *, 0, #, A-D), high contrast; function labels are silkscreen on the board, read through the plate | HF-13 |
| M13 | OLED: aperture in the plate over the glass, glass <= 1 mm below plate surface, no tint | HF-15 |
| M14 | No metal over the antenna corner (top-left notch, 6.5 x 21.5 mm per hardware/scripts/placement_spec.py, plus Espressif clearance drawn in placement.png). Plate and tray are plastic there; no metal screw within 15 mm of the antenna | layout-rules.md s4 |
| M15 | Mount on the board's 6 x M3 holes: (3.5, 38), (72.5, 3.5), (3.5, 70), (72.5, 70), (22, 116.5), (72.5, 116.5) | placement.md |
| M16 | microSD card enters from the LEFT edge at the bottom (zone x 0-18, y 101-120): slot opening with a finger notch | placement.md |
| M17 | Key switch is a 12 x 12 x 7.3 mm THT tact (bom.csv SW1-16, LCSC C318938, unverified). Model the cap socket from that part's datasheet. 7.3 mm is height above the board; check the stack against M2 and M10 (see FINAL-PLAN.md open points: a shorter actuator may be needed) | HF-10, bom.csv |
| M18 | Battery: 1S Li-Po with its own protection PCB, JST-PH 2 mm to J4 (bom.csv). Size is a casing choice (electrical-design.md assumes 1000-2000 mAh); working size 103450 class, about 10 x 34 x 50 mm, behind the key area. Tray holds it without pressure on the board; no metal in contact with the cell | electrical-design.md |

## 3. Styling rules (direction B)

1. Outline follows the board, ~80 x 124 mm, R4 corners on plate and tray, aligned.
2. Flat faces, small consistent edges (1 mm chamfer preferred). No pebble radii, no grip bulges, no texture
   patterns, no decorative vents.
3. PCB edge visible as a dark line through the clear plate, inset inside a grey tray rim (superseded in CAD: the tray wall rises to the plate to close the key space; see FINAL-PLAN.md).
4. Front screws: flush (countersunk into the plate, ISO 10642, or low button heads below cap height). Treat
   them as a visible, ordered detail; same head type everywhere.
5. Plate: one piece, no extra parts on top, no printing on it (all graphics are silkscreen on the board).
   Key holes = cap + ~0.3 mm per side (check on print). Display aperture corners R0.5.
6. Tray: plain, warm grey, back face flat for the label sticker (label.png, ~50 x 45 mm area, ASSUMPTION).
   Openings for jack, USB-C, slide, microSD only.
7. One accent colour: signal orange on the power slide knob. Nothing else coloured.
8. No logos other than the owner's; no taglines on the device.

## 4. CMF summary (details in cmf.md)

| Part | Prototype | Batch |
|---|---|---|
| Plate | Laser-cut clear cast acrylic 2.0 mm, nylon washers | Clear PC 2.0 mm |
| Tray | FDM PETG for fit, then MJF PA12 | MJF PA12 dyed; moulding only at volume |
| Caps | SLA resin, recessed legends paint-filled; 12 off-white, 4 graphite | SLA/MJF + pad print or laser marking |
| Screws | M3 stainless, countersunk or button | same |
| Board | Black mask, white silk, ENIG or HASL | same |

Typography (owner decision 2026-12-26): cap legends in IBM Plex Mono, same as the board; no portfolio
type or styling on the device. Cap height 4.5-5 mm. Board text is placed by pcb-layout in the KiCad stroke font (IBM Plex Mono was not installed).

## 5. References (described and linked, not copied)

1. **Teenage Engineering Pocket Operator** (PO-33 K.O!): a bare circuit board as the product, white
   silkscreen graphics, LCD on the board, keys straight on the PCB; batteries on the back. Shows how much
   graphic quality a silkscreen can carry, and what we improve on (no protection, no key web).
   https://teenage.engineering/products/po
2. **FiiO CP13 transparent edition**: a 2020s portable cassette player in a clear shell showing the mechanism;
   proof that a clear shell reads as intentional in this market and price band (₹8,799 in India).
   https://www.whathifi.com/news/you-can-now-buy-fiios-portable-cassette-player-in-a-trendy-transparent-finish
3. **Nothing Phone (1)**: flat clear back over a composed interior; screws and parts arranged as graphics;
   design director notes transparency adds design work (everything is on show).
   https://www.dezeen.com/2022/08/19/nothing-phone-1-design/
4. **Sony TPS-L2 Walkman (1979)**: the first personal headphone music player; compact slab with a metal and
   plastic two-tone body and a single coloured key. For proportion, two-tone layering and the single accent.
   https://www.moma.org/collection/works/185344 and https://collections.vam.ac.uk/item/O58358/stowaway-tps-l2-personal-stereo-sony

## 6. Deliverables expected from casing

- CAD (CadQuery/build123d or OpenSCAD) of plate, tray, caps; STEP + STL; DXF of the plate for laser cutting.
- Section through a key showing stack heights (PCB, switch, plate, cap) against M2 and M10.
- A render of the assembled front and side to compare against `moodboard.png`.
- A list of anything in this brief you could not meet, with the reason.

## 7. Open points

- Switch part and actuator height (pcb-electrical) drive the stack; final thickness depends on it and on the
  battery.
- Exact OLED module outline and glass size (vendor), for the aperture.
- Owner decided (2026-12-26): direction B approved; legends IBM Plex Mono; tray warm grey.
