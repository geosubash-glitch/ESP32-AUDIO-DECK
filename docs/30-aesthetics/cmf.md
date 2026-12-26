# CMF: colour, material, finish

Owner: aesthetics-market. Direction B "Clear Cassette" (styling-directions.md). Two paths: the v2 prototype
(1-5 units, now) and a small batch (50-500 units, later). Prices from web-search extracts on 2026-12-26;
IndiaMART figures are seller asks, not quotes. Every cost estimate is ASSUMPTION until a real quote.

## 1. Part list and recommended CMF

| Part | Prototype (1-5) | Small batch (50-500) | Colour / finish | Why |
|---|---|---|---|---|
| PCB (visible face) | JLCPCB 4-layer 1.6 mm (layout-rules.md) | same | Black solder mask, white silkscreen; ENIG if offered for 4-layer black at 1.6 mm, else lead-free HASL. Vias tented | Board is the face. JLC lists black mask and describes it as "not too matte or too glossy" ([JLC PCB colour FAQ](https://jlcpcb.com/quote/pcbOrderFaq/PCB%20Color)); 4-layer ENIG with black not confirmed in the capabilities extract, check the live quote. Agreed by pcb-layout (BOARD.md) |
| Front key plate | Laser-cut clear cast acrylic (PMMA), 2.0 mm | Laser-cut or CNC clear polycarbonate 2.0 mm, or acrylic with hard coat | Clear, untinted, gloss both sides. Edges flame-polished (acrylic) or machined | Acrylic is cheap and local in India: job work listed at about ₹75-80 per sq ft ([IndiaMART acrylic cutting](https://m.indiamart.com/impcat/acrylic-cutting-service.html)); the plate is ~0.1 sq ft, so minimum charges dominate. PC resists cracking at screw holes and drops better; scratches more easily (ASSUMPTION, general material knowledge) |
| Back tray (holds battery, covers back electronics) | FDM PETG (owner or college printer) for fit checks; then MJF PA12 | MJF PA12, dyed and bead-blasted; injection-moulded PC/ABS only above ~1,000 units (tooling cost not quoted) | Warm mid grey. MJF is natural grey and is usually dyed black; a painted or tinted warm grey needs a quote. Fallback: dyed black tray with the board's black reading as one mass | JLC3DP MJF PA12 $0.275/g after its Dec 2025 price change ([JLC3DP pricing update](https://jlc3dp.com/blog/drastic-material-price-cuts-and-adjusted-post-processing-service-fees)). India MJF asks ₹55-60/g ([IndiaMART](https://m.indiamart.com/impcat/3d-printing-services.html)); iamRapid lists ₹35/cm³ for HP MJF PA12 ([iamRapid](https://iamrapid.com/pricing/)). Tray mass ~40-50 g (ASSUMPTION: 2 mm walls on 80 x 124 x 14 mm) gives about $11-14 at JLC or ₹1,500-3,000 in India before shipping |
| Key caps (16) | SLA resin print (standard grey/white resin), sanded; legends recessed 0.3 mm and paint-filled | SLA or MJF caps with pad-printed or laser-marked legends; double-shot moulding only at volume | 12 off-white, 4 graphite (A-D). Matte | SLA gives the dished top and dot on key 5 cleanly. India SLA asks ₹20-65/g ([IndiaMART SLA](https://m.indiamart.com/impcat/sla-3d-printing.html)); 16 caps are a few grams in total |
| Cap stem | Press-fit onto the 12 x 12 tact switch actuator | same | - | Actuator shape depends on the switch pcb-electrical picks (HF-10). Casing designer must model the socket from that datasheet, not from a guess |
| Power slide knob | Stock switch knob, painted or a printed sleeve | Printed or moulded cap | Signal orange, the only accent | Visible, guarded (HF-07) |
| Charge LED window | Through the clear plate (LED at board (38, 113.5)) | same | - | No light pipe needed with a clear plate |
| Screws | M3 stainless, low-profile (ISO 7380 button or countersunk ISO 10642 into a countersunk plate) | same; black-oxide optional | Bare stainless | Shown on the face (Nothing-like detail) but flush, nothing proud of the plate in the grip zone (HF-05) |
| Standoffs | M3 nylon or brass, length from switch height | same | hidden | v1 used M3 x 12 nylon standoffs (BRIEF.md) |
| Back label | Printed vinyl sticker of the owner's label (label.png) | Laser-marked tray or printed label | Black on off-white | Keep only true marks: WEEE symbol is reasonable for a battery device; any CE/BIS mark must not be added until tested |

## 2. Colour table

| Name | Use | Value | Note |
|---|---|---|---|
| Board black | PCB mask | JLC "black" | fab colour, not specifiable as a code |
| Silk white | all graphics | JLC white silkscreen | |
| Warm grey | tray | target near RAL 7044 / RAL 7038 family (ASSUMPTION; pick from a physical swatch) | lighter than the board so the layers read |
| Off-white | number caps | near #f2f0ea (portfolio off-white) | resin colour closest available |
| Graphite | A-D caps | near #3a3936 | |
| Signal orange | power knob only | near RAL 2004 (ASSUMPTION) | single accent |
| Clear | plate | untinted | HF-15: no contrast-reducing tint over the display |

## 3. Finish notes

- Acrylic: protective film stays on until assembly; drill/laser screw holes 0.2-0.3 mm oversize and use nylon
  washers so the plate is not clamped hard (acrylic cracks at stressed holes; ASSUMPTION from common practice).
- No paint on the PCB face. If the ENIG ring pads around the M3 holes show through, keep them: they are a
  true detail of the board.
- Matte keys against a gloss plate: touch can tell key from plate.
- Avoid: gradients, soft-touch coatings (they wear sticky), chrome, rainbow or neon colours, more than one
  accent.

## 4. Feasibility in India (prototype)

| Step | Where | Note |
|---|---|---|
| PCB + assembly | JLCPCB (import) | already planned by pcb-layout |
| Acrylic plate | any local laser cutter (Vijayawada / Guntur or college workshop, ASSUMPTION) or IndiaMART vendors | DXF from casing designer |
| Tray | FDM at NID workshop for fit; MJF via JLC3DP or an Indian bureau | MJF needs ~2 weeks with shipping (ASSUMPTION) |
| Caps | SLA via Indian bureau or JLC3DP | order 2 sets: caps are cheap and the first fit is rarely right |

## 5. Small batch path (later)

1. Keep PCB and acrylic/PC plate as is (they scale fine).
2. Tray in MJF PA12 dyed, up to a few hundred units; injection moulding only if numbers justify tooling
   (get quotes; no tooling price was found this session).
3. Premium option (direction C): CNC aluminium faceplate, anodised, with a plastic insert over the antenna
   corner. Not recommended for v2.
