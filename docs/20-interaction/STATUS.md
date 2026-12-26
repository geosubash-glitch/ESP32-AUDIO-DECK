# hf-research status

## Done
- research-notes.md: sources and findings (grip, keys, display, feedback, hearing safety, player conventions, synth).
- heuristic-evaluation.md: 24 problems in current firmware (2 sev-4, 7 sev-3).
- hf-requirements.md: HF-01..HF-53 with status + validation plan T1-T5.
- pcb-layout accepted: 12x12 tact, 16 mm pitch, A-D +18 mm, 1.3" OLED top-centre, jack top, USB-C bottom, slide right (board 76 x 120 mm).
- pcb-electrical moved to 1.3" SH1106.
- ixd-implementation adopted volume, repeat, long-press, clicks, synth "Rising" layout (+ "Phone" option), timeouts, previous rule, unplug-pause.

## Open
- Switch part and force variant (HF-10) from pcb-electrical.
- Antenna clearance to the OLED (pcb-layout risk; WROOM-32UE fallback).
- Owner to compare synth layouts (HF-48).
- dBA calibration of volume steps (HF-35); HF-31 / HF-33 thresholds are assumptions until then.
- Standards read via secondary sources: ISO 9241-410/-303, MIL-STD-1472H, H.870 figures. Verify before external use.
- Casing / aesthetics teams still to pick up HF-02..05, HF-11..13 (not started yet).
- No user testing yet.

# ixd-implementation status

## Done
- interaction-spec.md: states, state diagram, key map per state, timing and sounds, screen grid and layouts with coordinates, messages.
- screens/: 17 screen renders from the firmware's own drawing code (screens/render/build.sh regenerates them).
- firmware-proposals/fr4_v2/: v2 sketch. Compiles with ESP32 core 3.3.13 for both the v2 PCB profile and the v1 perfboard profile, no warnings from sketch files. Not run on hardware.
- ixd-report.md: decisions with reasons, v1 to v2 changes, hardware test plan, open questions.
- Agreed with pcb-electrical: pin map adopted unchanged; BAT54WS Schottky key diodes (1N4148 margin to VIL was ~0.1 V); buzzer CMT-8504 at 4 kHz; battery divider 470k/470k.
- Agreed with aesthetics / pcb-layout: board key words PREV PLAY NEXT VOL+ VOL- VIEW SOURCE MUTE MENU (+ HOLD LOCK).

## Open
- Owner: synth layout Rising (default) or Phone; Bluetooth name "FR4 Deck".
- Hardware tests T1 to T12 in ixd-report.md; synth latency and CPU not measured.
- dBA calibration of volume steps (HF-35); battery curve of the real cell.

# ixd-verifier status

## Done
- VERIFICATION.md: 14 source checks, compile re-run (both profiles exit 0), full firmware read, walkthrough. 11 problems fixed (one sev 4: SD resume silent after pause).
- FINAL-PLAN.md: requirements in force, key map, synth layout decision (Rising), flows, firmware status, test order, owner decisions.

## Open
- Owner: synth default (team says Rising), Bluetooth name (team says "FR4 Deck").
- Measurements: synth latency T10, dBA per step (HF-35), battery curve, 4.3 mm key force (HF-10).
- 20 h cumulative loud-volume re-warning, after calibration.
