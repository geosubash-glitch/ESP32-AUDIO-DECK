# STATUS: aesthetics-market

## Done
- market-research.md: market map (DAPs, cassette revival, TE/Playdate/Analogue, ESP32 handhelds, dumbphones), prices checked 2026-12-26 with sources, India prices where found.
- positioning.md: three positions, recommendation "open pocket music deck" (board as the face, one-job player, synth as extra).
- styling-directions.md: references, directions A Open Deck / B Clear Cassette / C Instrument; recommend B; form rules.
- cmf.md: prototype and small-batch materials, colours, finishes, India feasibility and cost signals.
- casing-design-brief.md: must-haves M1-M18, styling rules, CMF, 4 references.
- moodboard.html / moodboard.png: own drawing of direction B from placement.md numbers.
- PCB: pcb-layout agreed black mask + white silk, ENIG-or-HASL at quote, tented vias, clean front, reserved silk box x 3-73 y 101-112. Silk text and positions sent; final words confirmed by ixd (PREV PLAY NEXT VOL+ VOL- VIEW SOURCE MUTE MENU, HOLD LOCK) and resent. As placed by pcb-layout (hardware/scripts/place_table.py SILK_TEXT): KiCad stroke font (Plex not installed), product block 1.2 mm lines at 0.8 width, baselines 108.8 / 111.6, MENU/MUTE/SOURCE y 101.8, HOLD LOCK 103.7, CHG x 41.0; display frame dropped (under OLED module body). Accepted.

## Open
- pcb-electrical: switch actuator height and battery size (drive thickness, HF-02).
- OLED module glass outline (plate aperture, silk frame).
- JLC live quote: is ENIG offered with black mask on 4-layer 1.6 mm.
- Owner decisions (2026-12-26): direction B approved; legends in IBM Plex Mono, no portfolio styling; tray warm grey (team pick, owner left it to us).
- Not checked: BT receiver/DAC prices (FiiO BTR, Qudelix), Flipper official price, injection tooling cost, tinted MJF availability.

## Verified (2026-12-26)
- VERIFICATION.md and FINAL-PLAN.md written. Pass with corrections: price band revised to ₹7,500-9,000, notch 21.5 mm, portfolio colours replaced by RAL picks, agent credits removed. Open: thickness stack vs HF-02.
