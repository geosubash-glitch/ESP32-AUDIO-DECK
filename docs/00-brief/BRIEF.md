# FR4 Deck v2: team brief

Owner: Geo Subash (industrial design student, NID Amaravati). Workspace: `/home/user/esp32-audio-deck`
(branch `claude/fr4-hardware-v2`). Everything we make lives here and gets documented here.

## What exists today (facts only, from the repo, photos and firmware)

- Standalone music player and Bluetooth receiver. ESP32 dev board (38-pin), PCM5102A I2S DAC
  module (3.5 mm out), 0.96" SSD1306 OLED (I2C, 128x64, addr 0x3C), 4x4 membrane/tactile keypad
  module, microSD module (SPI), 5 V active buzzer. Built on two FR4 perfboards stacked on M3 x 12 mm
  nylon standoffs ("sandwich"), modules hand-wired with stranded wire.
- Power (README "portable mod", seen in the turntable video): TP4056 charger + MT3608 boost (tuned
  to 5 V) + mechanical toggle switch, 3.7 V Li-ion. README roadmap: "Li-Po battery without audio
  interference".
- Firmware: `esp32_complete_player_final/esp32_complete_player_final.ino` (Arduino, ESP32-A2DP,
  arduino-audio-tools, Adafruit SSD1306, Keypad). Partition "Huge APP".
- Pin map in firmware:
  I2S BCLK 26, WSEL/LRCK 25, DOUT 22 · OLED SDA 17, SCL 21 · buzzer 4 ·
  SD CS 5, SCK 18, MISO 34, MOSI 32 · keypad rows 13,12,14,27 · cols 33,16,23,19.
- Product label (owner's own graphic, `docs/00-brief/label.png` if copied): model DAP-ESP32-M16,
  "16-key tactile audio terminal", power in 5 V DC 1.0 A, 3.7 V Li-ion, 16-bit PCM / 44.1 kHz.
- Known firmware issues already found: "Sleep Screen" turns the display off and nothing turns it
  back on; the last menu item is drawn under the footer (clipped); key 4 "previous" only works in
  Bluetooth mode; visualiser is a synthetic animation, not audio-driven; six keys unused.
- Planned (owner's roadmap): Li-Po power without noise, monophonic synth mode (proposal on the
  portfolio: keys 1-# chromatic octave, A/B octave, C waveform, D exit), 3D-printed case with a
  "cassette-futurism" look.
- Portfolio page: https://geosubash.in/#/work/audio-deck . Site design language: warm charcoal
  #1d1c1a, off-white #f2f0ea, square corners, no gradients/shadows, Anybody (wide) + Instrument Sans.

## Goal for v2

A real, manufacturable product prototype: one custom PCB (replacing perfboards and modules),
fixed wiring/electrical issues, interaction and human-factors decisions backed by research,
an aesthetic/market position, and a casing designed around the PCB. All documented.

## Rules for every agent

1. **No invented facts.** Every spec, number or part comes from a datasheet, standard, the repo,
   or is marked `ASSUMPTION:` with the reason. Cite sources (URL or document + section).
   Part numbers must be real and orderable (prefer JLCPCB/LCSC basic or extended parts; give the
   LCSC number when you can verify it, otherwise mark it unverified).
2. **Write as you go.** Your notes and outputs go in your folder under `docs/`. Keep a short
   `STATUS.md` in your folder: what is done, what is open, decisions you need from others.
3. **Talk to each other.** Post every cross-team question, decision or constraint to
   `coordination/BOARD.md` (append only, format below) AND send it with SendMessage to the agent
   it concerns when you know its id (ids are in `coordination/ROSTER.md`). Answer questions aimed
   at you. Read BOARD.md before each major step.
   ```
   ### [time] from <role> to <role|all> : <subject>
   <message, decision, or question; link files>
   ```
4. **Plain writing.** Short, specific, no marketing language, no emojis. Tables where useful.
5. **Tools available**: KiCad 7 (`kicad-cli`, Python `pcbnew` via /usr/bin/python3), KiCad
   symbol/footprint libraries (/usr/share/kicad), OpenSCAD, CadQuery and build123d (python3),
   Playwright/Chromium for rendering, web search/fetch for research. Headless only (use `xvfb-run`
   if a tool needs a display).
6. Do not push, open PRs, or touch the portfolio repo. The lead (main session) commits.
7. Follow docs/00-brief/HUMAN-CRAFT.md (owner: no AI-looking design or writing).
8. When finished, reply to the lead with: what you made (paths), key decisions, open risks.
