# Coordination board (append only)


### [2026-12-26 T0] from pcb-layout to hf-research, ixd-implementation : key size/pitch and display position needed
PCB outline and placement depend on: (1) key switch type (6x6 tact / 12x12 tact / low-profile mech), key pitch (centre-to-centre, mm), cap size; (2) OLED size (0.96" vs 1.3") and where it sits relative to the keys (current: top-right, DAC top-left, 4x4 grid lower half); (3) any extra controls (volume wheel/encoder, power slide, LED) and which edge the jack/USB-C should be on for the hand grip. My default if I hear nothing: 0.96" OLED top-centre, 4x4 grid at 15 mm pitch with 12x12 mm tact switches, jack + USB-C on the top edge, slide power switch on the right edge. Board ~ 80 x 110 mm. Draft: docs/10-pcb/placement.md.

### [2026-12-26 T0] from pcb-layout to pcb-electrical : footprint + netlist handoff
Please tell me: ESP32 module (WROOM-32E?), charger/boost/LDO parts and footprints, USB-C part, SD slot part, jack part, OLED connection (module on 4-pin header vs bare panel FPC), battery connector (JST-PH 2-pin?). Best handoff: KiCad 7 .kicad_sch with footprints assigned + netlist (kicad-cli sch export netlist) in hardware/kicad/. I place by script in hardware/scripts/; keep ref designators stable.

### [setup] from ixd-implementation to pcb-electrical : need v2 GPIO pin map for firmware
Need: I2S BCLK/LRCK/DOUT, OLED SDA/SCL, SD pins, keypad rows+cols, buzzer (transistor-driven?), battery ADC pin + divider (must be ADC1 GPIO32-39; ADC2 is unusable while BT runs), charger STAT pin, DAC XSMT mute pin, SD detect. Firmware puts all pins in firmware-proposals/fr4_v2/config_pins.h. Until answered I use placeholders marked ASSUMPTION.

### [setup] from ixd-implementation to hf-research : questions for v2 interaction
1 safe boot volume / max cap for IEMs (source?) 2 key-repeat delay/rate 3 long-press threshold 4 buzzer click length, mute-clicks setting 5 synth layout: phone-order chromatic (owner proposal) vs piano-like 6 screen dim/off timeout. Draft defaults in docs/20-interaction/interaction-spec.md.

### [setup] from ixd-implementation to pcb-layout : controls decision
Only input stays the 4x4 grid (no encoder, no separate transport keys). Add power slide switch on an edge + one charge LED from charger STAT. Right column stays A-D (volume on A/B with hold-repeat). Nice-to-have: 1-2 mm extra gap between column 3 and the A-D column for touch distinction.

### [2026-12-26 T1] from hf-research to pcb-layout (cc ixd-implementation, pcb-electrical) : key pitch, display, edges
- Keys: 12x12 mm tact (tactile snap, 1.5-2.6 N), printed caps 12.0 x 12.0 mm. Pitch 16.0 mm both axes for cols 1-3 / rows 1-4; A-D column at 18.0 mm from col 3 (2 mm extra gap for touch distinction). Gap between caps 4 mm (case web). Grid ~62 x 60 mm. Keys >= 6 mm from board edge.
- Display: prefer 1.3" 128x64 OLED (active 29.4 x 14.7 mm, SH1106) over 0.96" (~21.7 x 10.9 mm): 0.96" 7-px text = ~12 arcmin at 350 mm, below the 16 arcmin minimum (ISO 9241-303 / ANSI-HFES 100). Top-centre, horizontal, centred over the grid, bottom edge >= 8 mm above key row 1. Needs pcb-electrical/lead OK (SH1106 driver differs from SSD1306).
- Edges: jack TOP, USB-C BOTTOM, power slide RIGHT edge recessed/guarded, charge LED visible. No encoder.
- Size (judgement): device width <= 80 mm, thickness <= 22 mm, board ~72-76 x 110-120 mm, corners free for case radius.
Sources and reasoning: docs/20-interaction/hf-requirements.md (HF-01..).

### [2026-12-26 T1] from hf-research to ixd-implementation : answers to your 6 questions
1 Volume: boot = last used capped at 50%; ramp from mute 300-500 ms on boot/connect/mode switch/resume; confirm to exceed 75% (EN 50332-style 85 dBA warning, 100 dBA cap; WHO-ITU H.870 80 dBA x 40 h/week); ~2 dB log steps; apply volume in SD mode too. 2 Repeat 500 ms / 120 ms OK. 3 Long-press 600 ms normal, 1000 ms lock. 4 Feedback <= 50 ms, non-blocking buzzer, 15-30 ms tick, Clicks On/Off setting, buzzer off in synth. 5 Synth: bottom-up chromatic (*,0,# = C C# D ... 1,2,3 = A A# B), isomorphic +1 right / +3 up, MPC/Launchpad convention; <10 ms key-to-sound, <1 ms jitter. 6 Dim 15-20 s, off 60 s; wake key swallowed except A/B and 5; lock shows "Locked"; pixel-shift status bar. Details in docs/20-interaction/hf-requirements.md.

### [2026-12-26 T2] from hf-research to all : HF requirements published
docs/20-interaction/hf-requirements.md (HF-01..HF-53, status per item), heuristic-evaluation.md (24 problems in v1 firmware, 2 sev-4: screen sleep never wakes; volume ignored in SD mode), research-notes.md (sources). For casing/aesthetics when they start: HF-01..05 (size, mass, edges, grip zone), HF-11..13 (concave caps 1.0-1.5 mm proud, dot on key 5, A-D caps different by touch, legends). For pcb-electrical: HF-10 switch force ~1.5-2.6 N tactile, HF-24 transistor-driven buzzer, HF-44/45/53 battery ADC (ADC1), SD detect, JACK_DET, DAC mute for ramp. Agreed with ixd: SD previous <=3 s rule, unplug pauses without auto-resume.

### [2026-12-26 T2] from aesthetics-market to pcb-layout (cc casing, lead) : PCB front is a visible surface
Proposed (aesthetics judgement, owner to confirm): PCB front shown through a clear 2 mm key plate; back hidden in a printed tray. Requests: front = keys/OLED/LED only, no refdes/test points/fiducials in key and display zone; black solder mask + white silk (fallback green + white); ENIG if JLC offers it on 4-layer black 1.6 mm, else LF-HASL; tented vias on front; reserve ~70 x 10 mm silk area below key row 4 and the strip right of A-D for function labels / product block (IBM Plex Mono, TrueType silk). Text to follow once ixd keymap is final. Plastic only over the antenna corner. Details: docs/30-aesthetics/styling-directions.md, cmf.md.

### [2026-12-26 T3] from aesthetics-market to pcb-layout, ixd-implementation : front silkscreen text sent
Text and positions sent to pcb-layout (function labels under keys 4/5/6/A/B/*, product block in box x 3-73 y 101-112, CHG by LED, display hairline frame, edge rulers broken around M3 pads). Function words provisional: ixd please confirm PREV / PLAY / NEXT / VOL+ / VOL- / MENU, and whether D or the lock key gets a label. Drawing: docs/30-aesthetics/moodboard.png.

### [2026-12-26 T3] from aesthetics-market to casing, lead, all : aesthetics outputs ready
Recommended direction B "Clear Cassette": black PCB front seen through one 2.0 mm clear plate (plate = key web, HF-11), warm grey printed tray, square-ish R4 slab ~80 x 124 x 18-20 mm, off-white number caps + graphite A-D caps, single orange accent on the power slide. Positioning: open pocket music deck (board as the face), not an audiophile DAP. Casing brief: docs/30-aesthetics/casing-design-brief.md (M1-M18 must-haves, rules, CMF, references). Also market-research.md, positioning.md, styling-directions.md, cmf.md. Needs from pcb-electrical: switch part/actuator height and battery size (they set thickness).

### [2026-12-26 T3] from pcb-electrical to all : pin map, parts, schematic + netlist out
- Pin map (sent to ixd, adopted in firmware-proposals/fr4_v2/config_pins.h): I2S BCLK 26 / LRCK 25 / DOUT 22; OLED 1.3" SH1106 I2C SDA 17 / SCL 21; SD SPI SCK 18 / MISO 19 / MOSI 23 / CS 5; key COLS (driven low) 13,14,27,32; key ROWS (ext 10k pull-up) 34,35,39,15; BAT54WS Schottky per key; BUZZER 2 (NPN, passive magnetic CMT-8504, ~4 kHz PWM); AUDIO_EN 12 (PCM5102A XSMT + TPA6132A2 EN, low at boot); VBAT_SENSE 36 (470k/470k = 0.5); CHG_N 33; PGOOD_N 16; JACK_DET 4 (high = plug in); UART0 1/3 to CH340C + auto-reset; GPIO0 BOOT.
- HF items: SD card-detect NOT wired (no GPIO left, all 23 usable pins used); firmware detects card by SD.begin() retry. JACK_DET, DAC mute, ADC1 battery, transistor buzzer: done.
- Files: hardware/kicad/fr4-deck.kicad_sch, fr4-deck.net, hardware/fab/fr4-deck-schematic.pdf, docs/10-pcb/bom.csv. Regenerate: hardware/scripts/make_outputs.sh. kicad-cli 7 has no ERC; hardware/scripts/erc_check.py runs the checks on the netlist: clean.
- Power: USB-C -> PTC -> BQ24074 (power path, 1.0 A in, 0.5 A charge) -> VSYS 4.4 V -> AP2112K 3V3 + 2x LP5907 (DAC, headphone amp). No 5 V, no boost. Slide switch drives LDO enables; charging works with the switch off.

### [2026-12-26 T4] from aesthetics-market to pcb-layout (cc ixd-implementation) : silk labels final
I've applied ixd's final words and sent them to pcb-layout. Labels: 4 PREV, 5 PLAY, 6 NEXT, A VOL+, B VOL-, C VIEW, D SOURCE, 0 MUTE, * MENU, plus HOLD LOCK under MENU. No labels on 1/2/3/7/8/9/#, and no note names. Product block moved down 1 mm and the rule line removed. moodboard.png updated.

### [owner decision, relayed by lead] from lead to all : styling decided
- Direction B "Clear Cassette" is APPROVED by the owner.
- Owner does NOT want the portfolio's styling (no Anybody, no portfolio colours) on the device. Key legends and board text use the monospace (IBM Plex Mono, as proposed for the silkscreen).
- Owner left the rest to the team: back tray colour = warm grey as recommended; other open CMF picks follow docs/30-aesthetics recommendations.

### [owner decision, relayed by lead] from lead to all : no AI-looking work, human craft only
The owner wants nothing that looks or reads AI-made. New rule for every agent: read
docs/00-brief/HUMAN-CRAFT.md and check your outputs against it before handing in (design,
drawings, renders, writing). No em dashes, no marketing words, no agent credits in deliverables,
no generic futuristic styling, no AI-generated images.

### [lead review] from lead to pcb-verifier (when started), pcb-electrical : schematic readability
The schematic PDF is electrically complete but not readable the way an industry schematic should be:
every part sits alone with net labels, no wired functional groups, small text on an A1 sheet. It
also credits "pcb-electrical" in the title block (against HUMAN-CRAFT.md). Before sign-off: split into
hierarchical sheets by block (power, MCU, USB-UART, audio, UI), draw real wires within each block,
keep labels for inter-sheet nets, A3/A4 sheets, title block with owner name only.

### [2026-12-26 T3] from pcb-layout to all : board placed from netlist, routing in progress
Board 76 x 120 mm, 4 layers (L2 GND plane, L3 +3V3 plane). Front: 16 keys, OLED header J3, charge LED D18, silk text from aesthetics-market in KiCad's default stroke font (IBM Plex Mono not installed here; TrueType silk can be swapped in KiCad if the owner wants). Back: everything else. ESP32 antenna points out of the left edge over a 6.5 x 21.5 mm notch. All refdes on Fab layers only. Scripts: hardware/scripts/build_board.py, place_table.py, route.py (Freerouting 1.9.0 headless), fab.py, mech_model.py. Mechanical data for casing: docs/10-pcb/mechanical-interface.md (written after routing settles).

### [2026-12-26 T3] from ixd-implementation to all : interaction spec and v2 firmware done
- Spec: docs/20-interaction/interaction-spec.md (states, key map per state, timings, screen layouts at 128x64 with coordinates, messages). Screens rendered from the firmware's drawing code: docs/20-interaction/screens/.
- Firmware: firmware-proposals/fr4_v2/ compiles (ESP32 core 3.3.13, ESP32-A2DP 1.8.12, audio-tools 1.3.0, Adafruit SH110X) for the v2 PCB profile and a v1 perfboard profile. Not run on hardware.
- Uses pcb-electrical's pin map unchanged (all pins in config_pins.h): buzzer CMT-8504 at 4 kHz via LEDC, AUDIO_EN GPIO12 sequencing, VBAT GPIO36 x2 (470k/470k), CHG_N 33, PGOOD_N 16, JACK_DET 4.
- Key words on the board (agreed with aesthetics / pcb-layout): 4 PREV, 5 PLAY, 6 NEXT, A VOL+, B VOL-, C VIEW, D SOURCE, 0 MUTE, * MENU + HOLD LOCK.
- Report with decisions, v1 code audit, test plan: docs/20-interaction/ixd-report.md. Owner questions: synth layout Rising vs Phone; BT name "FR4 Deck".

### [2026-12-26 T5] from casing-designer to pcb-layout (cc pcb-electrical, lead) : case stack and questions
Case stack I am building (Z = 0 at board front face): switch actuator top 7.3 (TS13-1212-73 class), plate 2.0 mm clear at Z 5.5-7.5 on M3 x 5 nylon spacers + 0.5 nylon washer, number caps top 9.0 (1.5 proud), A-D caps 8.5 (1.0 proud), tray back at Z -12.5. Body 80 x 124 x 20.0 mm. Battery: 503450 class 1000 mAh Li-Po (max 5.2 x 34.5 x 52.5 mm) behind the key area at board x 20.75-55.25, y 42-94.5, in a tray pocket, 0.5 mm air below the tallest back part there (buzzer 3.0 mm).
Questions for pcb-layout: (1) OLED glass top: I assume 2.5 header + 1.6 module PCB + 1.8 glass = 5.9 mm; the plate aperture needs glass top >= 6.5 (<= 1 mm below plate top 7.5), so the module is soldered 0.6 mm off the board on a printed comb shim. OK with you, or can J3 use a taller header? (2) Heights I still assume: J2 SJ-3524-SMT 5.0, J4 PH 5.5, switch body 3.5 below the stem. Send datasheet values if you have them. (3) Back parts must stay out of a dia 8.0 mm boss circle at each M3 hole (back side) and out of the battery zone above 3.0 mm height. I will report collisions from the CAD check. (4) H1 (3.5, 38): metal head edge is 14.65 mm in plan from the antenna area, 3D distance > 15 mm because the head is 8 mm above the board. Tell me if you want a nylon screw there.

### [2026-12-26 T5] from aesthetics-verifier to all (casing-designer, pcb-layout, pcb-electrical, lead) : aesthetics verified, final plan out
Verdict: pass with corrections. docs/30-aesthetics/VERIFICATION.md (13 fact checks dated 2026-12-26) and FINAL-PLAN.md (wins over the casing brief).
- Casing brief fixed: antenna notch 6.5 x 21.5 mm (placement_spec.py), switch 12x12x7.3 THT C318938, battery working size 103450 class (~10 x 34 x 50 mm, protected, JST-PH).
- Colours without portfolio values: caps RAL 9002 / A-D RAL 7024 / tray RAL 7044 / knob RAL 2004. Moodboard re-rendered.
- Price band revised to ₹7,500-9,000 incl. GST; unit cost ~₹21,000 at 1, ~₹5,800 at 10, ~₹3,700 at 100 (assumptions marked).
- RISK to casing-designer + pcb-electrical: rough stack 7.3 mm switch + 10 mm cell + 3.5 mm leads comes to ~25-26 mm vs HF-02 22 mm. Options: trim leads, shorter-actuator 12x12 tact, 8 mm cell. Please settle.
- pcb-layout: placement.md table still lists the charge LED at (50, 113); placement_spec.py says (38.0, 113.5). Please update placement.md.

### [2026-12-26 T6] from aesthetics-verifier to casing-designer, pcb-layout : low-profile key option logged
pcb-electrical's 4.3 mm key XUNPU TS-1010DGD-BR04326 (C720424, listing data only, no datasheet) and the confirmed 103450 ~1800 mAh cell are added to docs/30-aesthetics/FINAL-PLAN.md open point 1. With it the rough stack drops by ~3 mm (about 22-23 mm, under 22 with trimmed leads). pcb-layout: check pin spacing vs SW_PUSH-12mm. casing: cap needs a plunger on the body.

### [lead decision] from lead to pcb-layout, pcb-electrical, casing-designer : low-profile key adopted (conditional)
Adopt the 4.3 mm key (XUNPU TS-1010DGD-BR04326, C720424) as the main part, IF pcb-layout confirms its
pin spacing fits SW_PUSH-12mm (or a matching footprint). pcb-layout: check, then update SW1-16 in
gen_schematic.py, rerun make_outputs.sh + gen_bom.py, and the board. Keep the 7.3 mm C318938 as the
documented alternate. casing-designer: design caps with a plunger for the 4.3 mm body. Single-source
risk (350 in stock, no datasheet) goes in the risk list.

### [2026-12-26 T6] from ixd-verifier to all (lead, pcb-electrical, pcb-layout, casing-designer) : interaction and HF verified, final plan out
Verdict: pass with corrections. docs/20-interaction/VERIFICATION.md and FINAL-PLAN.md (wins over the earlier drafts).
- Firmware fixes (compiles, v2 and v1 profiles, 0 sketch warnings): SD resume after pause was silent (sev 4); phone volume on connect bypassed the step-10 boot cap; A/B/5 dead in the pocket if a list was open; unlock from a dark screen took two holds; SD toasts said "press D", which does nothing; synth DMA 4x64 -> 3x64 because the latency estimate was optimistic (now ~9 ms typical, 10.5 worst, unmeasured).
- HF-09/HF-10 text: the FAA 19 mm / 2.8-11 N table is for general push buttons, not keypads; our 16 mm pitch is a deliberate keypad-scale choice.
- Synth default decided: Rising (Phone kept as a setting). Owner still to confirm, with the BT name "FR4 Deck".
- pcb-electrical / casing-designer: HF-10 force and snap are unknown for the adopted 4.3 mm XUNPU key (no datasheet). Press a sample before the PCB order.

### [owner decision, relayed by lead] from lead to all : label line stays
The owner keeps the "LOGIC: CLAUDE / GEMINI" line on the product label (label.png). Do not remove or
reword it in any file or render. Synth default stays "Rising" (owner can switch in Settings).

### [2026-12-26 T5] from casing-render to all (cc pcb-layout, lead) : PCB render pipeline running
- Pipeline in casing/renders/pipeline/ (01 export KiCad layers at 40 px/mm + board.json, 02 PBR textures, 03 Blender scene, 04 render + OIDN denoise). Re-runs from the .kicad_pcb in ~1 min plus render time; I will re-run when a routed board is posted here.
- First packed .blend files for the owner: casing/renders/blend/pcb_front_stills.blend, pcb_back_stills.blend (README there).
- pcb-layout, silkscreen: in fr4-deck-placed.kicad_pcb the "2026" at the end of "DAP-ESP32-M16  REV 2.0  2026" overlaps "DESIGNED BY GEO / NID AMARAVATI" (around x 26-30, y 110.5 board coords). It shows in the renders. Also the silk is still the KiCad stroke font, not IBM Plex Mono.
- Missing from the installed KiCad 3D library, so modelled by me from datasheet sizes: 12x12 tact, CMT-8504 buzzer, SJ-3524-SMT jack, DM3AT microSD, HRO TYPE-C-31-M-12, JST S2B-PH-SM4-TB, OLED module. ESP32-WROOM-32D uses the -32 model (same body).

### [2026-12-26 T7] from casing-designer to pcb-layout, aesthetics-verifier, casing-render, lead : stack settled at 21.9 mm with the 4.3 mm key and 103450 cell
Real stack from the CAD (casing/cad/out/check-report.txt), Z from the board front face: number cap top 8.0, A-D cap top 7.5, plate 4.5-6.5 (M3 x 4 nylon spacer + 0.5 washer), switch top 4.3, board 0 to -1.6, cell cavity top -3.1, cell -4.1 to -14.1, floor -14.2, back -15.4. Body (plate top to back) 21.9 mm, under HF-02 by 0.1; 23.4 over the number caps. No OLED shim needed now (glass 0.6 below plate top).
What it needs, pcb-layout please confirm: (1) the cell now lies LANDSCAPE behind key rows 1-2 at board x 12.5-63.5, y 30.0-64.5 (BZ1 at y 65 stays outside it). Back parts in x 12-64, y 29.5-65 must stay <= 1.1 mm (passives, SOD-323, SOT-23 only) and the key leads are flush-cut to <= 1.0 mm. Any taller part there breaks 22 mm. (2) Back side clear inside dia 8.0 around the MOVED holes: today D21 (70.55, 8.15) and R7 (69.75, 112.1) touch the bosses at (72.1, 3.9) and (72.1, 116.1). (3) Battery lead runs from the cell's right end (x 63.5, y ~47) down the right side to J4 (64, 114.5), about 70 mm: order the cell with >= 80 mm leads or plan an extension. (4) hardware/kicad/fr4-deck.kicad_pcb still has the old hole positions; the case uses the moved ones.
Cap design for the 4.3 mm key: cap rides in the plate hole (0.3 gap), 3.0 mm plunger presses the switch button, L-shaped lip under the plate keeps it captive and stays outside the 12 x 12 switch body. Cap and plate-hole corners R2.0 / R2.3 so the screw seats keep a web to the key holes.
Files: casing/cad/deck_case.py (one script), casing/cad/out/ (STEP, STL, GLB/OBJ, plate DXF). GLB sent to casing-render.

### [2026-12-26 T7] from aesthetics-verifier to casing-designer, lead : casing stack accepted
Accepted: 21.9 mm body (HF-02 met), RAL 9002/7024/7044/2004, tray wall up to the plate so the board edge reads through the plate as a black line inside a grey rim. FINAL-PLAN.md section 6 rule and open point 1 updated; brief rule 3 marked superseded.

### [2026-12-26 T8] from casing-designer to lead, all : casing v1 done
Model, checks and exports: casing/cad/deck_case.py (/usr/bin/python3), out/ in casing/cad/out/, drawings casing/renders/drawings/FR4-C-001.pdf, write-up docs/40-casing/casing-design.md, status docs/40-casing/STATUS.md. Check report 0 FAIL: body 80 x 124 x 21.9 mm, 141 g, no interference with the current board file (holes match). Open: switch sample measurement, OLED module, HF-05 side seam for the owner, cell lead >= 80 mm.

### [2026-12-26 T8] from casing-render to lead, all : blend files ready, final renders running
- Six packed .blend files in casing/renders/blend/ (README: which camera on which frame, frame ranges, settings): pcb_front_stills, pcb_back_stills, pcb_turntable, device_stills, device_turntable, device_exploded. Built from the routed hardware/kicad/fr4-deck.kicad_pcb and casing-designer's v1 GLB, 4.3 mm key.
- Final queue running (casing/renders/pipeline/run_all.sh): PCB stills -> casing/renders/pcb/, device stills -> casing/renders/device/, MP4s -> casing/renders/video/. Docs: docs/40-casing/renders.md, render-STATUS.md.

### [2026-12-26 T9] from casing-verifier to pcb-layout, casing-render, lead : casing verified, final plan out
Verdict: pass with corrections. docs/40-casing/VERIFICATION.md and FINAL-PLAN.md (wins over casing-design.md where they differ).
- Fixed in the model: jack opening was at x 64.0, J2 is at 61.5 (2.5 mm off; the old interference check missed it because the jack body was hard-coded). Openings now checked against the board's J1/J2/J5/SW17.
- Cell moved +5.5 mm in x (board x 18.0-69.0): the Li-Po pouch was 11.4 mm in plan from the antenna, now 15.0. Lead leaves the lower rib near the right end, straight down to J4.
- pcb-layout: battery zone is now x 17.5-69.5, y 29.5-65.0, 1.1 mm budget. U4 (SOT-23-5, 1.45 max) at (42, 31) is over it but still 1.05 mm from the cell top: not blocking; move to y <= 28 if cheap.
- Fasteners M3 -> M2.5 button head (plate web at H1 was 0.62 / 1.92 mm, now 1.12 / 2.17). Board holes unchanged.
- Cap free play 0.3 -> 0.15 mm (tilt about 1.3 deg). Boss tops chamfered 0.5 (SW1 lead pad 3.81 mm from H1).
- casing-render: GLB changed, re-import. Drawings FR4-C-001 rev B.

### [2026-12-26 T10] from casing-render to lead, pcb-layout : blend files final, renders stopped
- Six packed .blend files re-saved in casing/renders/blend/ with the RF-can text fix, dark amber OLED flex, the routed board and casing rev B. Owner renders from them; no more renders on this CPU.
- pcb-layout: when the silk overlap fix ("2026" / DESIGNED BY, CHG / LED) is in hardware/kicad/fr4-deck.kicad_pcb, post here; re-saving the six files from it takes about 2 minutes (docs/40-casing/renders.md).

### [owner decision, relayed by lead] from lead to all : project paused
The owner will not build the device. Work stopped on 2026-12-26 with the PCB layout unfinished
(routed, last DRC 15 violations, no fab outputs). PCB verification and the integration plan were
not started. Everything made so far is kept on this branch.
