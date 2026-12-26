# Aesthetics and market plan, FR4 Deck v2 (final)

Decided 2026-12-26. Evidence and sources: market-research.md, positioning.md, styling-directions.md,
cmf.md; checks in VERIFICATION.md. Where this file and the casing brief differ, this file wins.
`ASSUMPTION` marks numbers that are ours and need a quote or a test.

## 1. Owner decisions (closed)

- Direction B "Clear Cassette" approved.
- No portfolio styling on the device: no Anybody, no portfolio colours.
- All device text in IBM Plex Mono: silkscreen, cap legends, back label.
- Back tray warm grey.

## 2. Positioning

An open pocket music player with 16 keys, worked by feel, with its circuit board as its face and a
toy synth as the extra. It does not compete on sound specs: every player in the market table beats a
PCM5102A and Bluetooth SBC path on paper. It competes on three things no player in its price range has
together: a full physical keypad that works eyes-free, open firmware with published hardware, and a
synth mode.

Daily use: play, pause, skip, volume and lock from a pocket, with in-ear monitors, from microSD or
from the phone over Bluetooth.

## 3. Target user

An Indian design or engineering student, 18 to 25, who already owns in-ear monitors in the ₹1,000-5,000
range and has built at least one thing with an Arduino or ESP32. Wants music off the phone some of the
time, likes objects that show how they are made, and would open the case and reflash it.

This is a hypothesis drawn from indirect evidence (the IEM catalogue at Indian shops, maker devices
selling, the owner fitting the profile). Test it before the small batch: put the prototype in the hands
of five such people for a day each and note what they use, what they open, and what they would pay.

## 4. Price band

| Case | Band | Basis |
|---|---|---|
| Assembled unit, 100-unit run | ₹7,500-9,000 incl. GST | about 2x unit cost of ₹3,700 (section 5) plus 18% GST |
| Draft band (dropped) | ₹4,000-7,000 | set before any cost was known; at or below cost |

At that price it sits next to the FiiO CP13 (₹8,799) and Snowsky DISC (₹8,999), which sell on form.
That is the honest comparison. The biggest cost lever is the MJF tray (about ₹1,100 a unit); a
moulded or well-made FDM tray would bring the band down by roughly ₹1,500.

## 5. Unit cost estimate

Exchange rate ₹88 per US $ (ASSUMPTION). LCSC prices from listings checked 2026-12-26 (VERIFICATION.md).
Costs at 1 unit carry the full minimum order (5 bare boards, 2 assembled), so the second and third
units from the same order cost far less.

| Item | 1 unit | 10 units (each) | 100 units (each) | Source or assumption |
|---|---|---|---|---|
| Electronic parts on the board | ₹1,350 | ₹1,200 | ₹1,050 | ESP32 module $3.1-3.75, PCM5102A $1.1-1.4, TPA6132A2 $1.3 (LCSC); BQ24074 ~$2, CH340C ~$0.5, connectors, 16 tact switches, buzzer, passives: ASSUMPTION |
| Bare PCB, 4 layers, black mask, ENIG | ₹4,400 | ₹530 | ₹220 | ASSUMPTION: ~$50 for the 5-board minimum, ~$60 for 10, ~$2.5 each at 100; get a live JLCPCB quote |
| SMT assembly fixed fees | ₹7,900 | ₹790 | ₹80 | JLCPCB setup $51.12 two sides (or $25.56 back only, front keys hand-soldered), stencil, ~20 extended parts x $1.5 |
| SMT per-unit labour | ₹50 | ₹50 | ₹50 | ASSUMPTION |
| Shipping and import duty to India | ₹4,000 | ₹600 | ₹250 | ASSUMPTION |
| 1.3" OLED module | ₹300 | ₹280 | ₹220 | ₹265-340 incl. GST at Indian shops |
| Li-Po 103450 1800 mAh, protected | ₹340 | ₹320 | ₹250 | ₹287 + GST (Probots) |
| Clear acrylic plate 2 mm, laser cut | ₹300 | ₹120 | ₹60 | IndiaMART job work ₹75-80/sq ft; minimum charges at 1 (ASSUMPTION) |
| Tray, MJF PA12 ~45 g | ₹2,000 | ₹1,300 | ₹1,100 | JLC3DP $0.275/g plus shipping; Indian bureaus ₹35/cm³ to ₹60/g |
| Key caps, SLA, 16 | ₹600 | ₹300 | ₹200 | IndiaMART SLA asks ₹20-65/g, minimum charges (ASSUMPTION) |
| Screws, standoffs, label | ₹150 | ₹120 | ₹80 | ASSUMPTION |
| Assembly and test labour | owner | ₹150 | ₹150 | ASSUMPTION |
| **Total** | **about ₹21,000** | **about ₹5,800** | **about ₹3,700** | |

Not included: GST on the final sale, packaging, failed boards, warranty, a Bluetooth/radio approval
(WPC) for selling in India, and the owner's time. The FDM PETG fit trays for the prototype cost a
few hundred rupees in material and are not in the 1-unit column.

## 6. Styling rules (each with its reason)

| Rule | Reason |
|---|---|
| Black PCB front seen through one flat 2.0 mm clear plate; warm grey tray behind | Keeps the exposed-FR4 identity from the owner's label; the plate protects the board and is the key web (HF-11) |
| Plan outline follows the board, about 80 x 124 mm, R4 corners on plate and tray | HF-01 width; HF-04 asks R >= 3; same radius so the layers line up |
| Flat faces, 1 mm chamfer on hand edges, no pebble radii, no bulges, no texture, no vents | HF-04; chamfers print cleaner on FDM and MJF; nothing on the case that has no job |
| Side view reads plate / board line / tray; board edge 0.5 mm inside the outline | Shows how it is built (the v1 sandwich made clean) without the bare FR4 edge touching the hand |
| Screws shown on the face, same head everywhere, flush or below cap height | Opens with one driver; real fasteners, nothing proud in the grip zone (HF-05) |
| Caps 12 x 12 mm, 1.0-1.5 mm proud, dished number keys, flat lower A-D keys, dot on 5 | HF-09, HF-11, HF-12 |
| All graphics are white silkscreen on the board: function words under keys, product block, CHG, rulers | Labels say what a thing is; one process prints all of it; the plate stays unprinted |
| One typeface, IBM Plex Mono caps, 1.0 mm minimum | Owner decision; monospace matches the owner's label; 1.0 mm is the silk minimum |
| One accent: orange on the power slide knob only | Marks the one control that changes the device's state; nods to the v1 orange toggle and the Walkman hotline key |
| No logos other than the owner's, no taglines, no glow, no gradients, no fake marks | HUMAN-CRAFT.md; only regulatory marks that are true go on the back |

## 7. CMF

| Part | Prototype (1-5) | Small batch (50-500) | Colour and finish |
|---|---|---|---|
| PCB | JLCPCB 4 layers, 1.6 mm | same | Black mask, white silk; ENIG if offered with black on 4 layers, else lead-free HASL; tented vias |
| Front plate | Laser-cut clear cast acrylic 2.0 mm, holes 0.2-0.3 mm oversize, nylon washers | Clear polycarbonate 2.0 mm (does not crack at screw holes) | Clear, untinted, gloss |
| Tray | FDM PETG for fit checks, then MJF PA12 | MJF PA12, dyed and bead-blasted; moulding only past ~1,000 units | Warm grey near RAL 7044 silk grey, from a physical swatch. MJF is usually dyed black: get a quote for grey; fallback black tray |
| Key caps | SLA resin, sanded, legends recessed 0.3 mm and paint-filled | SLA or MJF with pad-printed or laser-marked legends | 12 off-white near RAL 9002, 4 graphite near RAL 7024 (A-D); matte |
| Power knob | Stock PCM12 knob with a printed or painted sleeve | printed or moulded cap | Orange near RAL 2004 |
| Screws | M3 stainless, ISO 10642 countersunk or ISO 7380 button | same | Bare stainless |
| Back label | Vinyl sticker of the owner's label.png | laser-marked tray or printed label | Black on off-white |

## 8. Open points

1. **Thickness risk (HF-02, <= 22 mm).** Rough stack, ASSUMPTION until casing CAD confirms: tray wall
   1.5 + 10 mm cell + 3.5 mm switch pins behind the key area + 1.6 PCB + 7.3 mm switch + ~1.5 mm cap top
   gives about 25-26 mm. Ways back under 22: trim switch leads flush (saves ~2 mm), a 12 x 12 mm tact
   with a shorter actuator (4.3-5 mm versions exist; pcb-electrical to pick an orderable part), or an
   8 mm cell (~1,200-1,500 mAh, shorter battery life). Casing designer and pcb-electrical to settle.
   Update 2026-12-26 from pcb-electrical: low-profile option XUNPU TS-1010DGD-BR04326 (LCSC C720424),
   12 x 12 mm THT, 4.3 mm, 2.55 N, electrical drop-in. Unverified: no datasheet found, height and force
   from the listing only, 350 in stock; pin spacing to be checked by pcb-layout; caps then need a plunger
   that presses on the body. Battery confirmed: 103450, ~1800 mAh, protected, JST-PH, ~9 h play.
2. JLCPCB live quote: black mask with ENIG on 4 layers at 1.6 mm, and the real board price.
3. Grey MJF or a painted tray: quote needed; fallback is a dyed black tray.
4. Exact OLED module outline and glass size from the module actually bought, before the plate is cut.
5. Bluetooth approval (WPC) and any other certification before anything is sold. No marks go on the
   label until tested.
6. Target user and price: test with five people (section 3).
7. Owner's label contains "LOGIC: CLAUDE / GEMINI"; it is the owner's graphic and stays unless the
   owner changes it.
8. Not checked: Bluetooth receiver prices (FiiO BTR, Qudelix), BQ24074 and CH340C prices, injection
   tooling cost.
