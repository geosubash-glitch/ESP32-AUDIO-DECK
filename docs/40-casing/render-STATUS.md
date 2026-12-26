# Render status

Updated 2026-12-26 17:45.

| Item | State |
|---|---|
| Pipeline (casing/renders/pipeline/) | done; re-runs from hardware/kicad/fr4-deck.kicad_pcb (routed, moved holes) and casing/cad/out/fr4-deck-v2-assembly.glb (rev B: M2.5 screws, battery +5.5 mm) |
| Blend files (casing/renders/blend/) | all six re-saved 17:40, packed (12 of 12 images), final settings. Include the RF-can text fix and the dark amber OLED flex |
| PCB stills (casing/renders/pcb/) | 7 reference renders from the first set (still show the two fixed faults) |
| Device stills (casing/renders/device/) | front and hero_34 from rev B; back.png older (pre rev B, half a stop bright) |
| Videos | not rendered here; the owner renders them from pcb_turntable, device_turntable, device_exploded |

Waiting on:
- pcb-layout silk fix ("2026" overlaps "DESIGNED BY", CHG on the LED outline). The board file has not changed since 11:38. When it lands: run steps 1-3 and 5 (about 2 minutes, commands in renders.md) and the six files are re-saved.
- Key button shape (no datasheet for TS-1010DGD-BR04326).
