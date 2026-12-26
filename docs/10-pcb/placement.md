# FR4 Deck v2: board outline and placement

Owner: pcb-layout. Drawing: `placement.svg` / `placement.png` (front view). Numbers come from
`hardware/scripts/placement_spec.py`, which the board script also uses, so the drawing and the PCB cannot
drift apart. Final as-built coordinates are in `mechanical-interface.md`.

## Inputs (who decided what)

| Decision | Value | From |
|---|---|---|
| Only input = 4x4 grid, right column A-D | kept | ixd-implementation (BOARD.md, "controls decision") |
| Key switch | 12 x 12 mm THT tact, XUNPU TS-1010DGD-BR04326, 4.3 mm tall, 260 gf (alt. C318938, 7.3 mm) | hf-research HF-10, lead decision |
| Key pitch | 16.0 mm; A-D column 18.0 mm from column 3 | hf-research + ixd (touch distinction of function keys) |
| Key to board edge | >= 6 mm (we have 7 mm) | hf-research (case wall) |
| Display | 1.3" 128x64 OLED (SH1106), top-centre, centred on the grid, bottom >= 8 mm above row 1 | hf-research (16 arcmin legibility at ~350 mm) |
| Jack | top edge | hf-research (cable to the ears, pocket jack-up) |
| USB-C | bottom edge | hf-research (charge cable away from headphone cable) |
| Power switch | slide, right edge, recessed | hf-research + ixd |
| Charge LED | one, front-visible | ixd |
| Parts and partition | audio corner near jack, power at bottom, ESP32/CH340/SD middle-back | pcb-electrical |
| Antenna | WROOM-32E PCB antenna out of the left edge, over a notch | pcb-electrical suggestion, Espressif guideline (layout-rules.md section 4) |
| Board size | 76 x 120 mm | pcb-layout: 62 mm grid + 2 x 7 mm margins; height from OLED + grid + power band |

## Outline

- 76.0 x 120.0 mm rectangle, 1.6 mm FR4, with a 6.5 x 21.5 mm notch at the top-left corner so there is no
  board under the ESP32 antenna (module body y 2.5 to 20.5, antenna end x 0 to 6.2).
- Corners square on the PCB; the case rounds its own corners (hf-research asks for >= 3 mm case radius, the
  nearest parts are >= 3.5 mm from each corner).
- 6 x M3 holes (3.2 mm plated, 6.4 mm pad, GND), at (3.9, 39), (72.1, 3.9), (3.9, 70), (72.1, 70),
  (22.0, 116.1), (72.1, 116.1). They started 3.5 mm from the edges; DRC showed the 6.4 mm pad 0.3 mm from the
  edge, so they moved 0.4 mm in. Two mid-height holes stop the board flexing under the keys. The upper-left hole
  is 18.5 mm below the antenna end, so an M3 head (5.5 mm) stays more than 15 mm away; metal or nylon both work.

## Front side (faces the user)

| Item | Position (centre, mm) | Notes |
|---|---|---|
| OLED module 35.4 x 33.5 | (38.0, 19.75) | ASSUMPTION: common 1.3" module size; header J3 on its top edge |
| OLED active area 29.4 x 14.7 | (38.0, ~20) | depends on the module vendor |
| Keys, columns | x = 13, 29, 45, 63 | 16 / 16 / 18 mm |
| Keys, rows | y = 46, 62, 78, 94 | row 1 cap top at y = 40; OLED glass bottom ~31, so ~9 mm gap |
| Charge LED (0603) | (38, 113.5) | just above the USB-C, under a light pipe or window in the case |

Nothing else goes on the front, so a faceplate can sit directly on the switch bodies.

## Back side zones

| Zone | Area (x0,y0)-(x1,y1) | Parts |
|---|---|---|
| Digital | (0,0)-(30,36) | U1 ESP32 (antenna at left edge), boot/reset buttons, I2S series resistors |
| Audio | (44,6)-(76,36) | U6 PCM5102A, U4/U5 LP5907 LDOs, U7 TPA6132A2, J2 jack at the top edge |
| Key matrix | under the keys | D1-D16 diodes beside each switch, buzzer, OLED I2C pull-ups |
| Storage | (0,101)-(18,120) | J5 microSD, card enters from the left edge |
| Power + USB | (20,101)-(76,120) | J1 USB-C (bottom edge), U9 ESD, U2 BQ24074, U3 AP2112K, J4 battery, SW17 slide (right edge), U8 CH340C + auto-reset |

Why this arrangement:
1. Audio and power are at opposite ends (> 60 mm apart), so the charger's switching-free but high-current
   paths and the USB cable entry never run past the DAC. The DAC sits next to the jack: shortest analog path.
2. The antenna is at the top-left, away from the hand (the lower half is held) and away from the battery,
   which sits behind the key area.
3. CH340 sits next to USB-C, so D+/D- are a few mm long.
4. The SD slot uses the left edge below the grid: the left edge above it is taken by the antenna clearance.
   SD traces run ~80 mm down the left side over the solid GND plane; at the firmware's SPI clock this is
   acceptable (layout-rules.md section 6).
5. The battery (behind the key area, case side) is not on the PCB. J4 is at the bottom so the lead is short.

## Open items

- OLED module dimensions and header position vary by vendor: confirm with the exact part (pcb-electrical / lead)
  before the case is cut.
- Battery size and position are a casing decision; the back of the key area is kept free of tall parts
  (tallest there: buzzer 3 mm, switch pins about 2 mm past the back face).
