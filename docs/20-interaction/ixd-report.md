# FR4 Deck v2: interaction and firmware report

What was decided for the v2 interaction, why, what changed from v1, and how to test it on the
hardware. The behaviour itself is in `interaction-spec.md`; the code is in
`firmware-proposals/fr4_v2/`.

## 1. What v1 does wrong (code audit)

hf-research's heuristic evaluation (`heuristic-evaluation.md`, P-01 to P-24) covers what a user
meets. Reading `esp32_complete_player_final.ino` line by line found these as well:

| # | Problem | Where in v1 | Effect |
|---|---|---|---|
| C-1 | `switchToSD()` calls `a2dp_sink.end()`; `switchToBluetooth()` only restarts I2S and never calls `a2dp_sink.start()` | lines 485, 442-471 | After one trip to SD mode, Bluetooth very likely stays dead until a reboot. Not tested on hardware, but nothing in the code brings it back |
| C-2 | BT callbacks call `drawPlayer()` from the Bluetooth task while `loop()` also draws | lines 347, 354, 364 | Two tasks use the I2C bus and the frame buffer at once: garbled frames or a stuck bus are possible |
| C-3 | Volume only goes to `a2dp_sink.set_volume()` | lines 615, 625 | SD mode ignores volume (P-02) |
| C-4 | SD resume calls `playNextWAV()` | line 674 | Pause then play skips a track (P-06) |
| C-5 | `delay()` in click (30 ms), long beep (100 ms), errors (1 to 2 s), mode switch (200 ms) | lines 135-145, 414, 478 | SD copy loop starves; errors freeze the keys (P-14, P-15) |
| C-6 | `DISPLAYOFF` with no `DISPLAYON` anywhere | line 710 | Screen never comes back (P-01) |
| C-7 | Menu rows at y = 14 + 9i, footer line at 55 | lines 304-345 | Fifth row drawn under the footer (P-10) |
| C-8 | Keypad row on GPIO12 and SD CS on GPIO5 | lines 84, 70 | Strapping pins. GPIO12 sets the flash voltage at reset; anything that pulls it high then stops the module booting. v1 works, but it is fragile. The v2 pin map moves the keys off it |
| C-9 | Visualiser is three summed sines scaled by volume, labelled "LIVE" | lines 237-254 | Not audio (P-12) |

## 2. Decisions

| # | Decision | Reason | Req |
|---|---|---|---|
| D-1 | The 4 x 4 grid stays the only control. No encoder, no separate transport keys | The owner's label calls it a "16-key tactile audio terminal"; one grid also keeps the PCB outline simple (pcb-layout asked) | owner label |
| D-2 | Transport keys fixed: 5 play/pause, 4 previous, 6 next, A/B volume, on both player screens and in BT and SD | v1 lost them on the visualiser (P-08); fixed positions can be learned blind | HF-36 |
| D-3 | 5 gets the raised dot | Telephone keypad convention; 5 is also the most used key | HF-12 |
| D-4 | D opens a source picker (D, then 5), hold D enters synth, hold D again leaves it | v1 switched on one press and dropped the phone (P-04). Two steps protect the switch. Hold D in and hold D out is one gesture to remember. Synth entry is a 1 s hold, so it is not hit by accident, and it is undone the same way | HF-27, HF-41 |
| D-5 | Short `*` = menu, hold `*` 1 s = lock | iPod Hold convention, but on a key since there is no slide left. `*` is already "the system key", so lock sits with it. Not available in synth, where `*` is a note | HF-40 |
| D-6 | C = Now playing / Levels, 0 = mute | v1 used 1 for the visualiser, which is a number key in the middle of the grid. C sits with the other function keys in column 4. 0 for mute is easy to find at the bottom centre | P-18 |
| D-7 | 1, 2, 3, 7, 8, 9, # do nothing on the player; pressing one shows the key hints for 2 s and makes no click | Fewer functions to learn; the no-click rule tells the user the key was ignored; the hint teaches the map | HF-22, P-18, P-23 |
| D-8 | Menu navigation 2/8 up-down, 5 select, 4 back | Already the v1 pattern and the phone D-pad pattern; kept so the owner's existing habit carries over | HF-39 |
| D-9 | Screen off: A, B, 5 act and wake, other keys only wake | Pocket use: volume and pause must work without looking. Swallowing the other keys stops accidental skips while finding the device | HF-25, HF-26 |
| D-10 | One volume path, 20 steps of 2 dB, step 1 = -38 dB | IEMs are loud at low settings, so the quiet end needs fine steps; v1's linear 10/127 steps are coarse there | HF-30, HF-34 |
| D-11 | Boot and phone-connect at last volume capped at step 10; 400 ms ramp on every start; warning above step 15 that needs a second A press | EN 50332 / 62368-1 principle of a safe default and an acknowledged warning. The step numbers are assumptions until measured (HF-35) | HF-31..33 |
| D-12 | Synth layout "Rising" by default: `*` 0 # = C C# D, rows +3 semitones upward; owner's "Phone" layout as a setting | Pads (MPC, Launchpad) put low notes at the bottom; an isomorphic grid keeps chord shapes the same in every position. The owner's proposal was top-down phone order; both are kept so the owner can compare on the device | HF-48 |
| D-13 | Synth A/B = octave, C = wave, D = shift (D + A/B = volume), hold D = exit | Keeps the owner's proposal for A, B, C; volume still reachable; exit cannot be hit by a tap mid-play | HF-48, HF-51 |
| D-14 | Bluetooth always on; inactive sources are gated, not stopped | Fixes C-1, makes switching back instant and keeps the phone linked. Cost: radio current in SD and synth modes, not measured | P-04 |
| D-15 | Own key scanner task at 1 kHz instead of the Keypad library | Synth needs key-to-sound under 10 ms; the Keypad library runs in `loop()`, which every OLED flush blocks for about 25 ms | HF-49 |
| D-16 | Own WAV header parser instead of the audio-tools WAV decoder | Exact data position needed for resume, seek, elapsed time and the 3 s previous rule | HF-37, HF-38 |
| D-17 | Levels screen from real peaks measured before the volume control, label "LEVEL" | Honest visualiser; measured before volume so it still moves at low listening levels. No FFT: peak meters cost almost nothing and do not pretend to be a spectrum | HF-46 |
| D-18 | Status bar on every screen; footer only where there is a way out to explain | Source, lock and battery are always visible; lists and synth say how to leave | HF-19, HF-42 |
| D-19 | Volume number at 16 px on the player screen, plus a 1.2 s large overlay on change | Primary information at the size HF-16 asks for on the 1.3" panel | HF-16 |
| D-20 | All screen text in the built-in 5 x 7 monospace font, no icons beyond drawn glyphs (play, pause, stop, lock, battery, waveform) | Owner decision: monospace for all device text, utilitarian graphics. The built-in font costs no flash and is exact on the pixel grid | owner, HUMAN-CRAFT |
| D-21 | Errors as 2 s toasts that say what to do; SD mount retried every 3 s | No card-detect pin on the v2 board; never block keys | HF-45 |
| D-22 | Headphone unplug pauses; no auto-resume | Avoids music playing from nothing or draining the battery | HF-53 |

Rejected along the way:

- D short = switch BT/SD directly, D hold = synth. Rejected: one press still switches the source,
  which is what P-04 complains about.
- Piano layout for the synth (sharps on the top row). Three columns hold only three white keys,
  so an octave does not fit.
- Volume on A/B in synth and octave on 2/8. Breaks the owner's proposal and takes two note keys.
- Restarting the A2DP stack on each switch (the v1 approach, made to work). The library's own
  notes say restart after `end(true)` is not supported, and a stop/start costs seconds.
- An FFT spectrum for the visualiser. More CPU next to the SBC decoder for a picture that a
  16-bar display cannot show well; peak meters are honest and cheap.
- Keypad library with a faster loop. The display flush still blocks `loop()`.
- ESP32 core 3.0.7. arduino-audio-tools master needs `<format>`, which the 3.0.x compiler lacks.

## 3. What changed from v1

| Area | v1 | v2 |
|---|---|---|
| Screen wake | Never after "Sleep Screen" | Any key; auto dim 20 s, off 60 s |
| Menu | 5 rows, last one clipped, "Switch to SD" label in SD mode | 4 visible rows with scrollbar, labels follow state, Settings submenu |
| Previous in SD | Did nothing | 3 s rule |
| Pause in SD | Skipped a track on resume | Resumes at the same position with a fade-in |
| Volume | 10/127 linear, BT only, fixed 55 % at boot | 20 x 2 dB, all sources, capped boot level, ramps, loud warning, hold to repeat, limit setting, mute |
| Feedback | Blocking 30 / 100 ms beeps | Non-blocking ticks with a fixed meaning, clicks on/off, silent in synth |
| Source switch | One press of D, phone dropped, BT not restarted | Picker (D then 5), phone stays linked, fade and DAC mute around the switch |
| Lock | None | Hold `*` |
| Visualiser | Sine animation labelled LIVE | Real peak meters and level history |
| Battery | Not shown | Icon, low warning, charging state, clean shutdown |
| Errors | Blocking 1-2 s delays, no next step | Toasts with the next step, keys keep working, SD retried |
| Synth | Planned | Implemented, two layouts, 4 waveforms, octave 1-7 |
| Pins | Strap pins used, all in the .ino | v2 pin map from pcb-electrical, all in `config_pins.h`, v1 profile kept |
| Display | 0.96" SSD1306 | 1.3" SH1106 (either works via `display_hal.h`) |
| Keys | Keypad library in `loop()` | 1 kHz scanner task with debounce and long/hold/repeat |

## 4. CPU and latency (synth next to the A2DP stack)

Calculated, not measured:

- Synth in BT mode: the phone is paused and BT data is dropped at the port, so the SBC decoder
  has nothing to do while the synth plays. The BT link itself stays up on core 0.
- Synth render runs on core 1 at priority 3, above `loop()`. Per sample it does a phase add, a
  table look-up or a PolyBLEP (a few float multiply-adds) and the envelope. At 44.1 kHz that is a
  small share of a 240 MHz core, but the real number needs `micros()` around `synthRender()`
  (test T9).
- Latency budget (corrected in verification, see `VERIFICATION.md`): the first estimate counted the
  DMA queue as half full on average, but the audio task blocks on the write, so the queue is
  always full and adds its whole length. With 4 x 64 frames that gave about 10.5 ms typical and
  12 ms worst. The queue is now 3 x 64 frames: 3 to 4 ms debounce + 4.35 ms DMA + up to 1.45 ms
  render block + about 0.5 ms DAC filter, so about 9 ms typical and 10.5 ms worst. Debounce stays
  at 3 scans because row GPIO39 sees the ESP32 ADC glitch. Measure in T10.
- Playback uses 8 x 256 frame DMA buffers (46 ms). v1 used 32 x 2048 for BT (about 1.5 s of
  buffer in DMA alone), which made every volume change and pause lag.

## 5. Test plan for the owner

Do T1 to T8 on the existing perfboard with `FR4_BOARD_V1` set in `config_pins.h` before the PCB
arrives; the rest need the v2 board.

| Test | Steps | Pass when |
|---|---|---|
| T1 Boot | Power on with phone off | Boot screen 1.2 s, then "Pair your phone with FR4 Deck", boot chirp |
| T2 Pair and play | Pair the phone, play music | Title and artist shown; music fades in over about 0.4 s; volume step at most 10 |
| T3 Volume | Hold A from 10 | Steps every 120 ms after 0.5 s; stops at 15 with "Loud. Press A again"; release, press A twice: 16. Hold B to 0 in under 3 s. Change volume on the phone: deck number follows |
| T4 Screen | Leave it 20 s, then 60 s. Press 7. Then press A | Dims at 20 s, off at 60 s. 7 only wakes. A wakes and changes volume |
| T5 Lock | Hold `*` 1 s, press keys, hold `*` again | Double tick, lock icon, keys only show "Keys locked"; unlock with the hold |
| T6 Menu | `*`, scroll with 8 to Settings, change each setting, 4 back, `*` close | Every row visible, values change, settings survive a power cycle |
| T7 SD | D, 8 or D to SD card, 5. Play, pause, play. 6, 4 within 3 s, 4 after 10 s. Hold 6 | Resume continues the same track. 4 early = previous track, 4 late = restart. Hold seeks 5 s steps. Volume works the same as in BT |
| T8 Source round trip | BT playing, switch to SD, play, switch back to BT, press 5 | Phone is still connected; BT plays again without a reboot (v1 bug C-1) |
| T9 Synth | Hold D. Play `*` 0 # 7 8 9. A, B, C. Tap D. Hold D | Notes rise left to right and bottom to top; octave and waveform change; tap D shows the hint; hold D returns to the previous source. Measure render time with `micros()` |
| T10 Synth latency | Film key and headphone output at 240 fps, or scope a key line against the DAC output | Key-to-sound at or under 10 ms (HF-49) |
| T11 Battery | Run from battery to empty (or use a bench supply stepping down) | "Battery low" below 3.45 V, repeated every 5 min; shutdown screen and deep sleep below 3.30 V; plugging USB-C starts charging and wakes it. Compare the % shown against a meter |
| T12 Jack | Play, pull the headphones | Pauses with "Headphones out"; plugging back in does not resume |
| T13 Card | Choose SD with no card, insert one | "No SD card / Insert a card", then "SD card found" within about 3 s |
| T14 SD pause and switch | SD playing: 5, wait, 5. Then 5 (pause), D, 5 to Bluetooth | Resume is audible at the set volume (bug found in verification: resume was silent). BT plays at the set volume |
| T15 Phone volume on connect | Phone at full volume, connect | Deck stays at or below step 10 |

## 6. Open questions

1. Synth layout: keep "Rising" as the default or switch to the owner's "Phone" layout? Both are
   in Settings > Note layout. (owner)
2. Bluetooth name "FR4 Deck" (v1 was "ESP32_Audio_Deck"). (owner)
3. Volume step limits (boot 10, warning above 15) need a dBA measurement with an IEM (HF-35).
4. Battery percent curve needs a discharge measurement of the cell pcb-electrical picks.
5. Bluetooth idle current in SD and synth modes; if high, add "Bluetooth off" to the menu.
6. `BUZZER_DUTY` loudness on the CMT-8504 is a guess; tune on the board.
7. The Phone-layout mini map on the synth screen assumes the owner's proposal exactly
   (1 = C to # = B). Check it against what the owner meant.
