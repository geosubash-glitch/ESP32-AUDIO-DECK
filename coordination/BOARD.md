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
