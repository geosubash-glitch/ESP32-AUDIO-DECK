# Interaction and human factors: verification

Checked on 2026-12-26 against `hf-requirements.md`, `research-notes.md`, `heuristic-evaluation.md`,
`interaction-spec.md`, `ixd-report.md`, `screens/` and the firmware in `firmware-proposals/fr4_v2/`.
Verdict: **pass with corrections.** One severity-4 bug and two severity-3 problems were found in the
firmware and fixed. Everything below says how it was checked. Severity uses Nielsen's 0 to 4 scale.

## 1. Sources

Web fetch was blocked for most hosts in this session (uxmatters.com, qmro.qmul.ac.uk and others did
not resolve), so checks were made through search results that quote or summarise the source.
"Verified" means a search result quoted the figure from the source or from its official page.

| # | Requirement and value | Source checked | Result |
|---|---|---|---|
| 1 | HF-35 / research 5: H.870 adult dose 1.6 Pa2h = 80 dBA for 40 h a week; sensitive mode 0.51 Pa2h = 75 dBA | ITU safe-listening material and WHO summary of H.870 | Verified |
| 2 | HF-33: EU default limit 85 dBA, user may go to 100 dBA after a warning, warning repeated after 20 h of listening; dose method in EN 50332-3 / IEC 62368-1 ed. 3 | Belgian FPS Health page; Oppo manual reproducing the clause; ITU 2023 presentation | Verified (normative text not read) |
| 3 | HF-09: thumb targets 9.2 mm discrete / 9.6 mm serial | Parhi, Karlson, Bederson, MobileHCI 2006 (Microsoft Research and UMD pages) | Verified |
| 4 | HF-09 / HF-10: FAA push-button table, 19 mm horizontal / 16 mm vertical spacing, 2.8-11 N, 2 mm travel | FAA General Guidance ch.6 s.4 (2013) | **Wrongly applied.** The 2.8-11 N row is for push buttons other than keyboards, and 19 mm is the horizontal minimum. Our 16 mm horizontal pitch is below it. HF-09 had cited it as a "16-19 mm figure" in support. Text corrected in `hf-requirements.md`: the pitch is a deliberate keypad-scale choice, the FAA table does not support it |
| 5 | HF-14: 1.3" SH1106 active area 29.4 x 14.7 mm, 0.23 mm pixel pitch | Pololu #3761 product page and dimension drawing (29.42 x 14.70 mm) | Verified |
| 6 | HF-14: viewing distance 350 mm (mean 36.2 cm texts, 32.2 cm web) | Bababekova et al. 2011, PubMed 21499163 abstract | Verified |
| 7 | HF-14 / HF-16: character height 16 arcmin minimum, 20-22 preferred (ISO 9241-303, ANSI/HFES 100) | Handbook chapter: "20 to 22 minutes assures legibility, 16 to 18 might be acceptable"; FHWA in-vehicle guide: 16 arcmin minimum | **Could not verify** against the standards themselves. The secondary figures agree. Arithmetic re-done: 7 px x 0.23 mm = 1.61 mm at 350 mm = 15.8 arcmin, correct |
| 8 | HF-20: feedback latency audio 20-70 ms, visual 30-85 ms, tactile 5-50 ms | Kaaresoja, Brewster, Lantz, ACM TAP 2014; Kaaresoja thesis 2016 | Verified |
| 9 | HF-49: under 10 ms latency and under 1 ms jitter (Wessel and Wright 2002) | Cited with those numbers by Jack et al.; arXiv copy of the paper states the 1 ms jitter bound | Verified (10 ms through a citing paper) |
| 10 | HF-49: 10 ms rated no different from 0 ms; 20 ms and 10 +-3 ms rated worse (Jack et al. 2018) | Music Perception 36(1) abstract | Verified |
| 11 | HF-12: tactile identifier on key 5 (ITU-T E.161 s3.6; ETSI ES 201 381 raised dot) | ITU summary, ETSI ES 201 381 text | Verified. Dot size 0.5-0.8 mm stays an assumption |
| 12 | HF-27: long-press near 500 ms on phones | Android ViewConfiguration default 500 ms; SwiftUI minimumDuration 0.5 s | Verified. Our 600 ms sits just above it, fine for a physical key |
| 13 | Research 1: 49 % one hand, 36 % cradled, 15 % two hands (Hoober 2013) | UXmatters original and Roselli summary | Verified |
| 14 | HF-01: P5 female hand breadth about 70 mm (ANSUR) | Access Board table gives 3.2-4.4 in, but for a different hand measure | **Could not verify.** HF-01 (<= 80 mm wide) does not depend on the exact figure; the 76 mm board is set by the PCB anyway |

## 2. Compile

`arduino-cli` is not on the PATH here. The copy ixd-implementation set up in the session scratchpad
(arduino-cli 1.1.1, esp32 core 3.3.13, libraries as listed in the firmware README) was used,
`--warnings all`, Huge APP partition, after all fixes below:

| Profile | Exit | Sketch warnings | Flash | Static RAM |
|---|---|---|---|---|
| FR4_BOARD_V2 | 0 | 0 | 1,281,927 B (40 %) | 49,212 B (15 %) |
| FR4_BOARD_V1 (perfboard) | 0 | 0 | 1,263,038 B (40 %) | 48,892 B (14 %) |

The screen renders were rebuilt from `ui_draw.cpp` with `screens/render/build.sh` (only
`14-no-sd.png` and the contact sheet changed). Nothing has run on hardware.

## 3. Firmware review

Read in full: `app.cpp`, `keys.cpp`, `audio.cpp`, `synth.cpp`, `ui_draw.cpp`, `buzzer.cpp`,
`power.cpp`, `settings.cpp`, `config_ux.h`, `config_pins.h`. Library behaviour was checked in the
library sources (ESP32-A2DP 1.8.12, arduino-audio-tools 1.3.0).

### Fixed

| # | Sev | Finding | Change |
|---|---|---|---|
| F1 | 4 | **SD resume was silent.** Pause fades the gain target to 0, and resume ramped "from mute to the current target", which was now 0. The same zero target was carried into the next source when switching after an SD pause. Music stayed silent until a volume key was pressed | `audio.cpp`: the user's volume is kept in its own variable (`sVolGain`); fades and pauses never change it; resume and source switches ramp to it. A volume press no longer cancels a pause fade; resume and source switch clear a pending fade |
| F2 | 3 | **Boot cap bypassed by the phone.** Phones send their own absolute volume right after connecting (ESP32-A2DP calls the volume callback on SET_ABSOLUTE_VOLUME). The deck only clamped that to step 15, so a phone at full volume put the deck at -10 dB instead of the -20 dB cap (HF-31) | `app.cpp`: for 3 s after connect, phone volume is held to step 10 and the deck tells the phone |
| F3 | 3 | **A, B, 5 dead in the pocket when a list was open.** Wake passes A/B/5 only on player screens. The menu stays open until closed, so a screen that timed out on the menu swallowed every key | `app.cpp`: turning the screen off closes any list to the player view |
| F4 | 2 | **Unlock from a dark screen took two holds.** The first press was swallowed as the wake press, so its 1 s hold did nothing | `app.cpp`: when locked, `*` passes the wake filter; one hold wakes and unlocks |
| F5 | 2 | Holding A stopped at 15 with no message (the warning only showed on a fresh press) | `app.cpp`: the held key shows "Loud. Press A again" and still never passes it |
| F6 | 2 | "Insert card, press D" was wrong: D opens the source picker, and picking SD again does not remount. The 3 s retry finds the card anyway | Toasts now "No SD card / Insert a card", "SD card removed / Insert a card", "No WAV files / Add WAVs, press 5" (5 does remount). Spec table and `14-no-sd.png` updated |
| F7 | 2 | **Synth latency estimate was optimistic.** It treated the DMA queue as half full on average. The audio task blocks on the write, so the queue is always full and adds its whole length: with 4 x 64 frames, about 10.5 ms typical, 12 ms worst, over HF-49 | `config_ux.h`: synth DMA 3 x 64 frames. New estimate 3-4 ms debounce + 4.35 ms queue + up to 1.45 ms block + about 0.5 ms DAC filter (ASSUMPTION) = about 9 ms typical, 10.5 ms worst. Underrun risk is the reason it was 4; test T9 listens for clicks, T10 measures. Debounce stays at 3 scans because row GPIO39 gets the ESP32 ADC input glitch |
| F8 | 2 | HF-44 asked for warnings near 15 % and 5 %; only the 3.45 V (about 5 %) warning existed | `app.cpp`: one "Battery 15%" notice, no beep, reset by USB power. HF-44 text updated |
| F9 | 1 | Settings > About toast was cut at 21 characters ("Firmware 2.0.0-propos") | Now "FW 2.0.0-proposal" |
| F10 | 1 | 4 and 6 ticked in Bluetooth with no phone, though nothing happened (HF-22: ticks mean accepted) | Refuse tone instead |
| F11 | 1 | FAA table misapplied in HF-09 and HF-10 (source row 4) | Text corrected |

### Checked, no change needed

- **Blocking in the audio path.** No `delay()` in the audio task, the SourcePort write or the
  synth. Waits that remain: `audioSelect()` blocks `loop()` for about 150 ms (fade, 20 ms mute,
  10 ms settle). That is the UI task and is the intended mute sequence; key events queue (32
  deep). The SD mount and folder scan run in the audio task, but only while SD is selected and not
  playing. `shutdownEmpty()` uses `delay()` on purpose before deep sleep.
- **1 kHz key task and UI.** The scanner only queues events and calls the synth's note functions,
  which take a spinlock shared with `synthReset()`. `UiModel` is touched only by `loop()`. The
  volatile gain and peak variables have lost-update races that cost at most one frame of gain
  change or one meter frame. The buzzer timer callback (esp_timer task, core 0) and
  `buzzerPlay()` (core 1) can race and play a wrong pattern once; harmless, left as is.
- **Volume cap logic.** Boot cap, warning above 15, held key never passing, the volume limit
  setting and the phone clamp agree with HF-31 to HF-34. Step gains: step 20 = 0 dB down to step 1 =
  -38 dB; no int32 overflow at full scale. The 20 h cumulative re-warning is not implemented (R1).
- **Lock escape.** Hold `*` 1 s unlocks from every state; lock cannot be set in synth (where `*` is
  a note); the power slide is the hardware escape. Settings cannot lock anything else.
- **Screen-off keys.** Dim: keys act normally. Off: A, B, 5 act on player screens; every other key
  only wakes; now also works when the screen went off on a list (F3) or while locked (F4).
- **Key map, state machine, screens and code agree** with each other after the fixes, apart from
  the latency figures, which the spec, report and README now share.

### Not fixed (required changes or accepted)

| # | Sev | Item | Decision |
|---|---|---|---|
| R1 | 2 | 20 h cumulative re-warning (EN 60065 / 62368-1) missing | Required before any sale; not needed for the prototype. Implement with the dBA calibration (HF-35): count listening time above the warning step in NVS |
| R2 | 2 | Size-1 text in lists and the status bar is 15.8 arcmin, just under 16 | Accepted. Four menu rows do not fit at size 2; the OLED's contrast is very high, and the secondary source puts 16-18 arcmin as acceptable with good contrast. T3 checks it |
| R3 | 2 | Key force and snap (HF-10) unknown for the newly adopted 4.3 mm XUNPU TS-1010DGD-BR04326 (no datasheet) | Required: press a sample before ordering the PCB batch; reject if no clear snap or under about 1.5 N |
| R4 | 2 | In synth, keys A and B (printed VOL+ / VOL-) change octave | Accepted. The synth footer says "A/B oct"; printing a second legend would clutter the plate |
| R5 | 1 | AVRCP absolute volume: a phone without it scales its own stream, so the deck and phone volumes multiply | Test with the owner's phone (T3) |
| R6 | 1 | Picking SD leaves it paused (one more press of 5) | Decided: keep. Rule "switching never starts sound by itself" matches the BT side, which pauses the phone |

## 4. Usability walkthrough

Expert walkthrough on the spec and code, with the fixes in place. Presses count deck keys only.

| Task | Presses | Notes |
|---|---|---|
| Pair a phone and play | 0-1 (5, or play on the phone) | Screen names the device and says "NO PHONE". Fades in at step 10 or lower |
| Switch BT to SD and play | 4: D, D (or 8), 5, then 5 to play | Picker opens on the current source. SD starts paused (R6). Menu route is also 4 |
| Skip a track | 1: 6 | SD within 3 s: 4 goes back a track; later it restarts |
| Change volume safely | 1 per step; past 15: A, A | Hold A stops at 15 with the warning (F5). Hold B reaches 0 in under 3 s |
| Lock in a pocket | 1 hold of `*` | Double tick and lock glyph. Unlock: one hold, also from a dark screen (F4) |
| Pocket volume / pause with screen off | 1 | A, B, 5 act even if a list was open (F3) |
| Enter synth and play a C major scale (Rising) | Hold D, then `*` # 8 9 5 1 3, A, `*` = 10 | Scale zigzags up the grid; the screen map shows note letters. Hold D to leave |
| Recover from "No SD card" | 0 | Insert the card: "SD card found" within about 3 s, then 5 to play |
| Low battery | 0 | Notice at 15 %, warning with beep at 3.45 V every 5 min, blinking outline, clean shutdown at 3.30 V |

Confusions left: the board's VOL+ / VOL- words do not hold in synth (R4); D both opens the picker
and moves in it, which is learnable but not obvious (the footer says "D/8 next").

Silkscreen words against behaviour: 4 PREV (short; long = seek back in SD), 5 PLAY, 6 NEXT,
A VOL+, B VOL-, C VIEW (Now playing / Levels), D SOURCE (short = picker, hold = synth), 0 MUTE,
`*` MENU with HOLD LOCK. All match on the player screens. Lists use 2/8/5/4, which carry no words;
the list footer names them.

## 5. Files changed

- `firmware-proposals/fr4_v2/app.cpp` (F2-F6, F8-F10), `audio.cpp` (F1), `config_ux.h` (F7),
  `README.md` (latency, compile figures). The lead's commit a3e1f6f already includes the first
  round of these edits.
- `docs/20-interaction/interaction-spec.md`, `ixd-report.md` (latency, tests T14 and T15),
  `hf-requirements.md` (HF-09, HF-10, HF-44), `screens/render/render.cpp`, `screens/14-no-sd.png`,
  `screens/00-all-screens.png`.
