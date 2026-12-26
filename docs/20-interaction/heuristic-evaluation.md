# Heuristic evaluation of the current firmware (v1)

Evaluated: `esp32_complete_player_final/esp32_complete_player_final.ino` (read line by line) plus the key
map (`docs/00-brief/07-control.png`) and flow (`08-flow.png`). Method: Nielsen's 10 usability heuristics,
one evaluator (hf-research), code review only, not tested on hardware. Items marked "verify" need a
bench test.

Severity (Nielsen): 0 not a problem, 1 cosmetic, 2 minor, 3 major (fix before release), 4 catastrophe.

## Current behaviour, in short

Boot splash 1.5 s, then BT sink "ESP32_Audio_Deck" at volume 70/127 (55%). Screens: Player, Visualiser
(key 1 toggles), Menu (`*` toggles). Global keys: A/B volume +-10, 1, `*`, D (BT <-> SD). Player screen
only: 5 play/pause, 4 previous (BT only), 6 next. Menu: 2/8 move, 5 select, 4 back. Six keys unused
(3, 7, 9, 0, #, C).

## Problems

| # | Heuristic | Problem (with code evidence) | Sev |
|---|---|---|---|
| P-01 | 1 Visibility of status | "Sleep Screen" sends `SSD1306_DISPLAYOFF`; no code ever sends DISPLAYON. Device looks dead while audio plays; only a power cycle restores it. | 4 |
| P-02 | 5 Error prevention / safety | Volume A/B changes `currentVolume` but in SD mode it is never applied to the audio path (only `a2dp_sink.set_volume` in BT). Screen shows a volume that is not the real one; user cannot turn SD playback down. With IEMs. | 4 |
| P-03 | 5 Error prevention / safety | Boot volume fixed at 55% with no ramp; no upper warning; linear 10/127 steps (coarse at the quiet end where IEMs live). | 3 |
| P-04 | 3 User control | D (one press, any screen) switches BT <-> SD immediately; going to SD calls `a2dp_sink.end()`, dropping the phone connection. Easy to hit by accident, expensive to undo (re-pair/reconnect). No confirmation. | 3 |
| P-05 | 3 User control | No hold/lock. In a pocket any key acts (D drops BT, `*` opens menu, 5 toggles play). | 3 |
| P-06 | 4 Consistency | SD mode: 5 to resume calls `playNextWAV()`, so "pause then play" skips to the next track instead of resuming. | 3 |
| P-07 | 4 Consistency | Key 4 "previous" does nothing in SD mode (code checks `MODE_BLUETOOTH`). | 2 |
| P-08 | 4 Consistency | Transport keys (5, 4, 6) only work on the Player screen; on the Visualiser they do nothing (and give no click). Users expect play/pause everywhere. | 2 |
| P-09 | 1 Visibility | No battery indicator or low-battery warning on a battery device. | 3 |
| P-10 | 1 Visibility / 8 Aesthetic | Last menu item ("Exit Menu", y = 14 + 4x9 = 50) is drawn under the footer line at y = 55: clipped. | 2 |
| P-11 | 2 Match with real world | Menu item "Switch to SD" keeps that label in SD mode, where it switches to BT. | 2 |
| P-12 | 1 Visibility | Visualiser is a sine animation, not audio-driven, but is labelled "LIVE". Misleads. | 2 |
| P-13 | 1 Visibility | README says the screen auto-sleeps; firmware has no timeout. Display always on: glare in the dark, OLED burn-in on the static status bar. | 2 |
| P-14 | 1 Visibility / performance | Feedback is blocking: `click()` = `delay(30)`, `longBeep()` = `delay(100)`, menu select does both (130 ms). In SD mode the audio copy runs in the same loop; SD I2S buffers (16 x 1024 B) hold ~93 ms, so a 100-130 ms beep can underrun (audible dropout). Verify on hardware. | 3 |
| P-15 | 1 Visibility | Error states block input: "No SD card!" holds 2 s (`delay(2000)`), "Bad WAV" 1 s per file. | 2 |
| P-16 | 9 Error recovery | "No SD card!" / "No valid WAV files" give no next step. SD presence is checked only at boot, so inserting a card later never works. | 2 |
| P-17 | 1 Visibility / 2 Match | Status "BT:OFF" means "not connected" (radio is on and discoverable). Device name not shown, so a new user does not know what to pick on the phone. | 2 |
| P-18 | 6 Recognition over recall | 1 = Visualiser, `*` = Menu, D = source are arbitrary and must be remembered; only "A/B" is hinted on screen. Keycaps show 1-D, not functions. | 2 |
| P-19 | 7 Flexibility / efficiency | No hold-to-repeat on volume (up to 13 presses end to end); no seek, shuffle, repeat, or track list; SD plays only in directory order via Next. | 2 |
| P-20 | 8 Aesthetic / minimalist | "Track:" label uses a line; the 14-px title scrolls 1 px per 100 ms (10 px/s): a 30-character title takes ~50 s to pass. "=== MENU ===" decoration. | 1 |
| P-21 | 1 Visibility (legibility) | All size-1 text (status bar, menu, VOL) is ~12 arcmin at 350 mm on the 0.96" panel, below the 16 arcmin minimum (see research-notes section 3). | 3 |
| P-22 | 4 Consistency (feedback) | Feedback sounds are not systematic: long beep for screen toggles and mode switch, click for volume, both for menu select, nothing for ignored keys. | 1 |
| P-23 | 10 Help | No on-device help; the full control list goes to Serial only. | 1 |
| P-24 | 7 Flexibility | Paused state shows "STOP"; play state in BT mirrors the phone, but there is no indication while paused vs stopped vs buffering. | 1 |

## Count by severity

| Severity | Count |
|---|---|
| 4 | 2 (P-01, P-02) |
| 3 | 7 (P-03, P-04, P-05, P-06, P-09, P-14, P-21) |
| 2 | 10 |
| 1 | 5 |

## What to fix first (feeds hf-requirements.md)

1. Volume path in SD mode, safe default and ramp (P-02, P-03) -> HF-30..HF-35.
2. Screen sleep that wakes (P-01, P-13) -> HF-25..HF-27.
3. Lock and protected source switch (P-04, P-05) -> HF-40, HF-41.
4. Non-blocking feedback (P-14) -> HF-20..HF-22.
5. Battery status (P-09) -> HF-44.
6. Legibility (P-21) -> HF-12..HF-14.
7. Consistent transport keys in every screen and mode (P-06, P-07, P-08) -> HF-38, HF-39.
