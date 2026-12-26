# Interaction and human factors: final plan

The decided plan for how FR4 Deck v2 is held, read, pressed and heard. It wins over the earlier
drafts where they differ. Details stay in `hf-requirements.md` (values and sources),
`interaction-spec.md` (screens, timings, messages) and `VERIFICATION.md` (what was checked and
fixed). Date: 2026-12-26.

## 1. Requirements in force

All of HF-01 to HF-53 in `hf-requirements.md` stand, with these settled or changed:

| Area | In force | Status |
|---|---|---|
| Size | Width <= 80 mm (board 76 x 120 mm); thickness target 22 mm at the grip; mass <= 200 g | Width met. Thickness depends on the 4.3 mm key and cell choice (aesthetics FINAL-PLAN open point 1) |
| Keys | 12 x 12 mm caps, 16 mm pitch, A-D column 18 mm from column 3; dot on key 5; A-D caps different by touch | Agreed. 16 mm is keypad scale and is below the FAA 19 mm push-button figure on purpose |
| Switch | Clear tactile snap, about 1.5-2.6 N | **Open**: the adopted 4.3 mm XUNPU key has no datasheet. Press a sample before ordering |
| Display | 1.3" SH1106, top centre; primary text at size 2 (14 px cap, 32 arcmin at 350 mm); labels and lists at size 1 (15.8 arcmin) | Agreed; size 1 accepted for lists (T3 checks) |
| Feedback | Tick within 50 ms of the press, screen within 85 ms; ticks only for accepted keys; clicks on/off; buzzer silent in synth | Implemented |
| Hearing | One volume path; 20 steps of 2 dB; boot and phone connect capped at step 10; warning above step 15; ramps on every start | Implemented. Step numbers stay assumptions until HF-35 calibration |
| Hearing, later | 20 h cumulative re-warning (EN 60065 / 62368-1) | Deferred to the calibration work. Required before any sale |
| Battery | Notice at 15 %, warning at 3.45 V, shutdown at 3.30 V | Implemented; percent curve needs the real cell's discharge data |
| Synth | Key to sound <= 10 ms, jitter <= 1 ms | Estimated 9 ms typical, 10.5 ms worst after the DMA change. Must be measured (T10) |

## 2. Key map

Board words (silkscreen, IBM Plex Mono): 4 PREV, 5 PLAY, 6 NEXT, A VOL+, B VOL-, C VIEW,
D SOURCE, 0 MUTE, `*` MENU with HOLD LOCK under it. No words on 1, 2, 3, 7, 8, 9, #. No note names.

| Key | Player (BT and SD) | Lists | Synth |
|---|---|---|---|
| 5 | Play / pause | Select | Note |
| 4 / 6 | Previous / next (SD: hold seeks 5 s) | 4 = back | Note |
| 2 / 8 | Show key hints | Up / down | Note |
| A / B | Volume, hold repeats | Volume | Octave up / down (D + A/B = volume) |
| C | Now playing / Levels | | Waveform |
| D | Short: source picker. Hold 1 s: synth | Picker: next row | Shift; hold 1 s alone = exit |
| 0 | Mute | | Note |
| `*` | Short: menu. Hold 1 s: lock | Close | Note (no lock in synth) |
| 1 3 7 9 # | Show key hints, no tick | Ignored | Note |

Screen off: A, B, 5 act and wake; all other keys only wake. Locked: only the `*` hold works, also
from a dark screen.

## 3. Synth layout

**Decision: "Rising" stays the default.** `*` 0 # = C C# D, 7 8 9 = D# E F, 4 5 6 = F# G G#,
1 2 3 = A A# B. One semitone per step right, three per row up.

Why: the owner said they do not know what the synth should be and left it to the team. Pitch
rising upward matches drum-pad and grid controllers (MPC, Launchpad, LinnStrument), so anyone who
has touched one finds it natural, and the low C sits at the bottom-left corner like pad 1. The
layout is the same shape everywhere, so a scale or a chord fingered in one octave is fingered the
same after A or B. The owner's original idea (1 = C, going down in phone order) is kept as
Settings > Note layout > Phone, at no cost.

Rejected: a piano layout (three columns hold only three white keys, so an octave does not fit);
volume on A/B with octave on 2/8 (breaks the owner's proposal and takes two notes).

## 4. Main flows

| Task | Keys |
|---|---|
| Pair and play | Power on, pair "FR4 Deck" on the phone, 5 |
| BT to SD | D, D, 5, then 5 to play (switching never starts sound by itself) |
| Skip | 6; 4 within 3 s = previous track, later = restart |
| Louder than 15 | A, then A again within 2 s |
| Pocket | Hold `*` to lock; A, B, 5 still work with the screen off when unlocked |
| Synth | Hold D; play; C waveform; A/B octave; hold D to return |
| No card | Insert it; found within about 3 s |

## 5. Firmware status

`firmware-proposals/fr4_v2/` implements the spec. Compiles for the v2 board and the v1 perfboard
(arduino-cli 1.1.1, esp32 core 3.3.13, no warnings from sketch files). Not run on hardware.
Verification fixed a silent-after-pause bug in SD playback, the phone overriding the boot volume
cap, dead pocket keys with a list open, a two-hold unlock, misleading SD messages and the synth
latency estimate (`VERIFICATION.md` section 3).

Deferred in code: 20 h re-warning; measured battery curve; buzzer loudness (`BUZZER_DUTY`);
Bluetooth-off option (waits for an idle current measurement); synth scale mode (HF-52).

## 6. Test plan

First on the v1 perfboard with `FR4_BOARD_V1`, then on the v2 board. Steps and pass criteria are
T1 to T15 in `ixd-report.md` section 5; the human factors tests T1 to T5 are in
`hf-requirements.md`. In order of risk:

1. T14 SD pause and source switch at the set volume (the fixed severity-4 bug).
2. T9 and T10 synth: listen for clicks with the 3 x 64 DMA queue, then film or scope key to sound.
   If over 10 ms, drop debounce to 2 scans only if the GPIO39 glitch does not show up as ghost notes.
3. T15 and T3 volume: phone at full volume on connect, phone volume sync, the held-A warning.
4. T4 and T5 screen off and lock, in a real pocket.
5. HF T5: dBA per step with an IEM on a coupler, then set the boot cap and warning step in dB SPL
   and add the 20 h re-warning.
6. HF T1 to T3: grip, eyes-free use and legibility with at least five people.
7. Sample of the 4.3 mm key: force and snap before the PCB order.

## 7. Owner decisions

| Question | Team recommendation |
|---|---|
| Synth default layout | Rising (section 3). Try both on the perfboard: Settings > Note layout |
| Bluetooth name | "FR4 Deck" (v1 was "ESP32_Audio_Deck") |
| Synth A/B printed as VOL+ / VOL- | Leave as is; the screen footer explains synth keys |

Everything else in this plan is decided by the team; the step thresholds wait for measurement,
not for a choice.
