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
