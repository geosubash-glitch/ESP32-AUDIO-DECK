# FR4 Deck v2: PCB layout rules

Owner: pcb-layout. Applies to `hardware/kicad/fr4-deck.kicad_pcb`. The numeric rules are written into the
board by `hardware/scripts/build_board.py` (design settings + net classes), so DRC enforces them.

Source access note: in this session direct page fetches of jlcpcb.com, docs.espressif.com and ti.com were
blocked by the network policy. The numbers below come from web-search extracts of those pages (URLs given).
Re-check each against the live page before ordering. Where extracts conflicted, the conservative value is used.

## 1. Fab target: JLCPCB

| Item | JLCPCB published limit | Value we use | Source |
|---|---|---|---|
| Min trace / space, 1-2 layer, 1 oz | 5 mil / 5 mil (0.127 mm) | n/a (4-layer) | JLCPCB capabilities, https://jlcpcb.com/capabilities/pcb-capabilities |
| Min trace / space, 4-6 layer | 3.5 mil (0.09 mm) | 0.15 / 0.15 mm minimum, 0.2 mm default | same |
| Min via drill | 0.2 mm multilayer (0.3 mm on 1-2 layer) | 0.3 mm drill / 0.6 mm pad | same; JLCPCB help 110 "minimum via size vs. minimum annular ring size" |
| Min annular ring, 1 oz | 0.13 mm (some rows give 0.25 mm for PTH pads) | 0.15 mm vias, >= 0.25 mm THT pads | same |
| Copper to routed outline | 0.2 mm (older table 0.25 mm) | 0.5 mm | same |
| Board thickness | 1.6 mm standard | 1.6 mm | same |
| Silkscreen line / text height | ASSUMPTION 0.15 mm / 1.0 mm (not verified this session) | 0.15 / 1.0 mm | verify on capabilities page |

### 2-layer vs 4-layer price
JLCPCB lists "1-4 Layer Standard PCB, 5 pcs, 100 x 100 mm, from $2.00"
(https://jlcpcb.com/news/discount-on-quality-4-layer-pcbs). A third-party table (Zbotic, March 2026,
https://zbotic.in/pcb-layer-stack-2-layer-vs-4-layer-design-guide-india/) gives 5 pcs 100 x 100 mm at
$2-5 (2-layer) and $18-25 (4-layer). Our board is 76 x 120 mm, so expect about $20-30 for 5 bare
4-layer boards (ASSUMPTION from the quoted range; check the live quote).

### Assembly (JLCPCB SMT)
- Economic PCBA: 10 x 10 to 470 x 500 mm, fiducials and rails not required. Standard PCBA: 3-4 fiducials
  >= 3.35 mm from the edge, tooling holes, >= 5 mm rails
  (https://jlcpcb.com/capabilities/pcb-assembly-capabilities,
  https://jlcpcb.com/help/article/how-to-add-edge-rails-fiducials-for-pcb-assembly-order).
- This board is double-sided (section 10), so it needs Standard PCBA for the back side. 3 fiducials per
  side are placed >= 3.35 mm from the edge. Rails/tooling holes are added by JLC on request (a 5 mm rail
  panel is not drawn here).
- THT parts (16 tact switches, OLED header, battery connector if THT) are on the top side and are
  hand-soldered or ordered as JLC THT assembly after the SMD reflow.

## 2. Stackup: 4-layer, JLC7628, 1.6 mm, 1 oz outer

| Layer | Use |
|---|---|
| L1 F.Cu (front, keys side) | key switches, OLED, LED; key matrix routing; GND pour |
| L2 In1.Cu | solid GND plane. No traces. |
| L3 In2.Cu | +3V3 pour; a few slow signals where unavoidable |
| L4 B.Cu (back) | all SMD electronics and their routing; GND pour |

JLC7628 4-layer: 7628 prepreg ~0.2 mm L1-L2 and L3-L4, ~1.065 mm core
(https://jlcpcb.com/quote/pcbOrderFaq/PCB%20Stackup; Dk 4.4 for 7628 on the capabilities page).
ASSUMPTION: thickness read from a garbled table extract; only matters if impedance is calculated.

Why 4-layer:
1. Espressif's guideline has separate sections for power routing on four-layer and two-layer boards and
   starts the RF guidance from a complete ground under the module (ESP32 Hardware Design Guidelines,
   chapter "PCB Layout Design",
   https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32/pcb-layout-design.html).
2. The board mixes a 2.4 GHz radio, a switching converter and a DAC driving IEMs. The owner's roadmap item
   is "Li-Po battery without audio interference". A solid GND plane one prepreg under every trace keeps each
   return current directly under its own trace, so boost and radio currents do not flow through the audio
   return. On 2 layers the key matrix and SD/I2S routing would chop the bottom ground into islands.
3. Prototype cost difference is about $20 (section 1).

## 3. Net classes (enforced)

| Class | Nets | Width | Clearance | Via |
|---|---|---|---|---|
| Default | all signals not listed | 0.20 mm | 0.20 mm | 0.6 / 0.3 mm |
| Power | VBUS, VBUS_C, VSYS, VBAT, VBAT_CONN | 0.50 mm | 0.15 mm | 0.8 / 0.4 mm |
| Plane | GND, +3V3 (reach L2 / L3 through a fan-out via at every SMD pad) | 0.30 mm | 0.15 mm | 0.6 / 0.3 mm |
| Rail | +3V3_DAC, +3V3_HP, +3V3_DACD, charge-pump and VNEG/LDOO nets, buzzer coil | 0.25 mm | 0.20 mm | 0.6 / 0.3 mm |
| Audio | DAC_L/R, AMP_IN*, TPA_IN*, HP_L/R | 0.25 mm | 0.20 mm | 0.6 / 0.3 mm |
| USB | USB_DP, USB_DM | 0.25 mm | 0.15 mm | 0.7 / 0.3 mm |

How these numbers were reached (first try did not pass):
- The first routing used 0.15 mm clearance everywhere. DRC then found vias of different nets with only 0.40 to
  0.45 mm between hole edges. JLCPCB's table gives 0.5 mm hole-to-hole for different nets and 0.254 mm for the
  same net (https://jlcpcb.com/capabilities/pcb-capabilities, confirmed by a JLCPCB reply on the EasyEDA forum,
  https://easyeda.com/forum/topic/Clarification-on-Capabilities-5a2e99688fd74b519a145c5023dda7c9). With 0.6 mm
  vias, 0.2 mm copper clearance gives exactly 0.5 mm between 0.3 mm holes, so 0.2 mm became the default.
- Power and USB keep 0.15 mm clearance so they can leave the 0.5 mm pitch USB-C and QFN pads; their bigger vias
  (0.8 and 0.7 mm) keep the 0.5 mm hole spacing.
- 0.5 mm, 1 oz outer: about 1.5 A at 10 C rise on the IPC-2221 external-layer chart (ASSUMPTION: read from the
  chart, not re-derived). The input limit is 1.0 A (BQ24074 ILIM, R4 1.54 k), so this has margin.
- Router-finished links (finish_route.py) are 0.20 mm wide whatever their class; on a Power net this is only
  used for the last millimetres at a connector pin. Listed in layout-report.md.
- Minimum drill is set to 0.2 mm because the QFN footprints (U2, U7) carry 0.2 mm thermal vias; JLCPCB's
  multilayer minimum is 0.2 mm (section 1).

## 4. ESP32 module and antenna

Footprint `RF_Module:ESP32-WROOM-32D` (same 18 x 25.5 mm outline and pads as the WROOM-32E per the module
datasheets; KiCad 7 has no -32E footprint).

Espressif ESP32 Hardware Design Guidelines, "PCB Layout Design" chapter, section "Positioning a Module on a
Base Board" and its placement figure (positions 1-5) (v2.x PDF:
https://vdoc.ai-thinker.com/_media/esp32/esp32_hardware_design_guidelines_en.pdf; current HTML above):
- Antenna outside the base board, feed point close to the board edge; position 3 (corner, antenna past the
  edge) "highly recommended".
- "The antenna area of the module and the area 15 mm outside the antenna should be kept clean."
- "If there is base board under the antenna area, it is recommended to cut it off."
- "Sufficient ground copper and dense ground vias should be placed on the base board near the antenna."

Applied:
- First plan: module at the top-left corner with the antenna on the top edge. That put the 1.3 in OLED module
  about 3 mm from the antenna. Changed (pcb-electrical's suggestion): the module is turned 90 degrees so the
  antenna points out of the left edge over a 6.5 x 21.5 mm notch, with no FR4 under it. Antenna end to OLED
  module edge is now about 14 mm, to the nearest key cap about 21 mm.
- KiCad rule area (no tracks, vias or pours on any layer) on the board below the antenna end: x 0 to 12,
  y 21.5 to 35.5. The 15 mm figure cannot be met on the module side because the module body itself is there.
- The module's pad 39 has plated holes in the KiCad footprint, which tie it to L2.
- The library courtyard of RF_Module:ESP32-WROOM-32D includes the antenna clearance drawing (48 x 41 mm); the
  build script replaces it with the module body plus pads so neighbouring parts can be placed.
- Casing: no metal within 15 mm of the antenna end (mechanical-interface.md). The cell was moved 5.5 mm right
  by the casing team to keep its aluminium pouch 15 mm away.

## 5. Audio: PCM5102A

TI PCM510xA datasheet SLAS859C, section 12 "Layout" (https://www.ti.com/lit/ds/symlink/pcm5102a.pdf;
https://ti.com/document-viewer/PCM5102A/datasheet/layout):
- 12.1: "most engineers use a shared common ground for an entire device"; "GND can be considered AGND and
  DGND connected". So one ground, no split, no star point. AGND (pin 9), DGND (pin 19), CPGND (pin 3) each
  get their own via to L2.
- Pin functions table: LDOO needs a 0.1 uF cap; AVDD and CPVDD are 3.3 V.
- Charge pump (CAPP/CAPM flying cap, VNEG cap) closest of all parts, same side, no vias in the flying-cap
  loop (12.2 layout example; same rule in TI TLV320AIC3262 layout section,
  https://www.ti.com/document-viewer/lit/html/SLAS679A/layout).
- Every decoupling cap within ~2 mm of its pin, GND via at the cap pad.

Partition (by placement, since the ground is shared):
- Audio zone: DAC, its caps, output filter parts, ESD at jack, jack. Top-right of the back side, far from the
  power block (bottom) and beside, not under, the antenna corner.
- No digital or switching trace crosses the audio zone on any layer. I2S enters from the module side.
- DAC outputs to jack: on B.Cu over unbroken L2, short, 0.3 mm, GND pour between L and R.
- Separate low-noise 3.3 V for AVDD/CPVDD if pcb-electrical provides it; placed inside the audio zone.

## 6. I2S, SD, I2C, keypad

- I2S (BCLK 1.41 MHz at 44.1 kHz x 16 bit x 2; LRCK 44.1 kHz; DOUT): B.Cu over L2, no layer change where
  possible, under 50 mm. Series resistors at the ESP32 end if pcb-electrical fits them.
- SD (SPI, up to 20-40 MHz SCK): short, max one via per net, continuous L2 under it.
- I2C to OLED (400 kHz per README): uncritical, either outer layer.
- Keypad matrix: DC scan, routed on F.Cu between switch pins, with vias to B.Cu.

## 7. Switching regulators

TI SLVA773 "Five Steps to a Good PCB Layout of a Boost Converter" (https://www.ti.com/lit/an/slva773/slva773.pdf):
- "The output capacitor location is the most important for any boost converter" - next to IC/diode,
  short wide copper. Hot loop: switch -> rectifier -> output cap -> switch ground.
- "The SW-node is the noisy source ... any trace of a sensitive node, such as FB, should be far away";
  keep SW copper small.
- Input cap GND, output cap GND and IC GND form one local power ground, several vias to L2 at the caps.
Applied: hot loop on one layer, FB divider at the FB pin on the side away from SW, no other traces under the
inductor on L1/L4, power block at the bottom edge, >= 60 mm from the DAC.
If pcb-electrical uses a linear LDO only (no boost), section 7 reduces to: input/output caps at the pins.

## 8. USB-C

- Sink: CC1 and CC2 each with their own 5.1 kohm 1 % pull-down, not shared
  (https://www.pcbway.com/blog/PCB_Design_Layout/USB_Type_C_Pinout_Why_Are_5_1K_Pull_Down_Resistors_Needed_7037c2b7.html).
- ESD "as close to the connector as possible" (TI TPD4S014 layout,
  https://www.ti.com/document-viewer/TPD4S014/datasheet/layout), target <= 1.3 mm from the pins
  (https://jlcpcb.com/blog/pcb-layout-guidelines-for-usb-type-c). Path: connector -> TVS -> circuit.
- D+/D- (only if a USB-UART bridge is fitted): pair, length-matched within 1 mm, no stubs, A6/B6 and A7/B7
  joined at the connector. Full speed (12 Mbit/s) does not need controlled impedance at this length.
- Shell tabs to GND via each tab.

## 9. ESD on touchable parts

- Jack tip/ring: low-capacitance ESD at the jack pins if pcb-electrical includes it.
- SD slot shell and USB shell to GND at the part.
- Tact switch actuators are plastic; nothing extra.

## 10. Key switches and sides (from hf-research and ixd-implementation, BOARD.md)

- 12 x 12 mm THT tact switch, footprint `Button_Switch_THT:SW_PUSH-12mm` (pins 12.5 x 5.0 mm).
- Pitch 16.0 mm both axes for columns 1-3 and rows 1-4; column 4 (A-D) at 18.0 mm from column 3.
  Grid outline over caps: 62 x 60 mm. Keys >= 6 mm from the board edge (we have 7 mm).
- Front side carries only switches, OLED and the charge LED so the faceplate can sit flat on them; every
  other part is on the back. Reason: board width is fixed at 76 mm by the grid + 7 mm margins, which leaves no
  front-side room for the module, DAC, SD and power.

## 11. General

- SMD passives 0603 (hand rework; JLC basic parts).
- Thermal reliefs on THT GND pads; solid connection on SMD GND pads.
- GND stitching vias across the board ~10 mm grid and along the edge where free.
- Silkscreen only ref-des and polarity; key labels belong to the caps/faceplate.
- Mounting holes M3: 3.2 mm plated, 6 mm pad, connected to GND (they are >= 15 mm from the antenna).
