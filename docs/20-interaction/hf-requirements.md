# Human factors requirements, FR4 Deck v2

Each requirement: value, source (see `research-notes.md`), team affected.
Teams: **PCB** (pcb-layout / pcb-electrical), **CASE** (casing), **FW** (ixd-implementation firmware),
**AES** (aesthetics). JUDGEMENT / ASSUMPTION mark values that are ours, not from a source; they need a
test on the first prototype (validation plan at the end).

Status: **agreed** = accepted by the team that builds it (see coordination/BOARD.md); **proposed** = not
yet confirmed; **open** = needs a decision or measurement.

## A. Size, grip, layout

| ID | Requirement | Value | Source | Team | Status |
|---|---|---|---|---|---|
| HF-01 | Device width | <= 80 mm (board 76 mm) | P5 female hand breadth 68.5-75 mm (ANSUR / Chaurand); phone widths as reference (JUDGEMENT) | CASE, PCB | agreed (board 76 x 120) |
| HF-02 | Device thickness | <= 22 mm at the grip | JUDGEMENT (pocketable, wrap grip) | CASE | proposed |
| HF-03 | Mass | <= 200 g with battery | JUDGEMENT, benchmarked on phones / DAPs (~140-230 g) | CASE, PCB | proposed |
| HF-04 | Edges | Plan-view corner radius >= 3 mm; hand-contact edges radius or chamfer >= 1 mm; no sharp edges | JUDGEMENT (MIL-STD-1472 asks for rounded handling edges; value not verified) | CASE | proposed |
| HF-05 | Grip zone | Sides and lower half free of seams, screws and sharp parting lines; top 20 mm (antenna corner) not a grip zone | JUDGEMENT; matches ESP32 antenna top-left | CASE | proposed |
| HF-06 | Connector edges | 3.5 mm jack top edge; USB-C bottom edge; usable while charging | JUDGEMENT (cable to ears; cables do not cross) | PCB, CASE | agreed |
| HF-07 | Power switch | Slide on right edge, recessed or guarded against pocket toggling (ASSUMPTION: knob >= 0.5 mm below case surface) | JUDGEMENT; Nielsen 5 error prevention | PCB, CASE | agreed (position) |
| HF-08 | Charge indicator | LED visible from the front; distinct charging / full | Nielsen 1 | PCB, FW | agreed |

## B. Keys

| ID | Requirement | Value | Source | Team | Status |
|---|---|---|---|---|---|
| HF-09 | Key size and pitch | Cap 12.0 x 12.0 mm; pitch 16.0 mm both axes (cols 1-3, rows 1-4); A-D column 18.0 mm from col 3; 4 mm between caps; keys >= 7 mm from side edges | Thumb targets >= 9.6 mm (Parhi et al. 2006); 19 mm full-keyboard pitch as upper reference (ISO 9241-410/-4); fit to HF-01 (JUDGEMENT). The FAA push-button table gives 19 mm horizontal / 16 mm vertical minimum spacing for general push buttons, not keypads: our 16 mm horizontal pitch is below it on purpose (phone-keypad scale, one key at a time) | PCB, CASE | agreed |
| HF-10 | Switch | 12x12 mm tact with a clear tactile snap; force in the ~1.5-2.6 N band (firmer variant); every press gives tactile feedback | MIL-STD-1472 / FAA: tactile feedback on keypads; force band ASSUMPTION (pocket presses), test. The FAA 2.8-11 N range is for push buttons other than keyboards, so it does not set our value | PCB | proposed (part from pcb-electrical) |
| HF-11 | Cap surface and height | Slightly concave or textured top; caps 1.0-1.5 mm proud of the surrounding surface (ASSUMPTION); case web between keys so each key can be felt | MIL-STD-1472 concave / rough surface; JUDGEMENT for height | CASE, AES | proposed |
| HF-12 | Touch identification | Raised dot on key 5 (0.5-0.8 mm high, ~1.5 mm dia, ASSUMPTION). A-D caps different by touch (shape or height, e.g. 0.5 mm lower or different profile) plus the 2 mm extra gap | ITU-T E.161 s3.6, ETSI ES 201 381 (dot on 5); JUDGEMENT for A-D | CASE, AES | proposed |
| HF-13 | Legends | Caps keep the 1-D legend (synth and menus use it); always-on functions (play/pause, volume, menu, source) labelled next to or on the key; high legend contrast | Nielsen 6 (heuristic P-18) | AES, CASE | proposed |

## C. Display

| ID | Requirement | Value | Source | Team | Status |
|---|---|---|---|---|---|
| HF-14 | Panel | 1.3" 128x64 OLED (active 29.4 x 14.7 mm, SH1106) | 16 arcmin minimum (ISO 9241-303 / ANSI-HFES 100) at 350 mm (Bababekova 2011): 0.96" size-1 text = 11.7', 1.3" = 15.8' | PCB, FW | agreed (pcb-layout, pcb-electrical) |
| HF-15 | Position | Top-centre, horizontal, centred over the key grid; bottom edge >= 8 mm above key row 1; window flush or recessed <= 1 mm, no contrast-reducing tint | JUDGEMENT (thumb on row 1 must not cover it) | PCB, CASE | agreed |
| HF-16 | Text size | Primary info (track, volume, state) >= 9 px cap (20'); fw uses 16 px. 7 px only for labels and hints | ISO 9241-303 16' min / 20-22' preferred | FW | agreed |
| HF-17 | Brightness | >= 3 levels via contrast command; default mid; a night level that is the lowest readable | README "cut the glare in a dark room"; JUDGEMENT | FW | proposed |
| HF-18 | Burn-in | Status bar shifts 1-2 px every few minutes; dim / off per HF-25 | JUDGEMENT (OLED ageing) | FW | proposed |
| HF-19 | Layout | One fixed status bar (source, play state, battery, lock) on every screen; nothing drawn under the footer (P-10); max 4 menu rows visible with scroll | Nielsen 1, 8 | FW | proposed |

## D. Feedback and timing

| ID | Requirement | Value | Source | Team | Status |
|---|---|---|---|---|---|
| HF-20 | Feedback latency | Click starts <= 50 ms after the key is registered; screen change <= 85 ms; delay constant (low jitter) | Kaaresoja 2014/2016 (audio 20-70, visual 30-85 ms); constant delay better (Kaaresoja 2011) | FW | proposed |
| HF-21 | Non-blocking | Buzzer and waits non-blocking; no `delay()` in the audio loop | Heuristic P-14 | FW | proposed |
| HF-22 | Sound vocabulary | Tick 15-30 ms = key accepted; double tick = long-press threshold; 100 ms tone = mode change; low/long tone = refused. Ignored keys: no tick | Nielsen 4 (P-22); values JUDGEMENT | FW | agreed |
| HF-23 | Clicks setting | Clicks On/Off; default On; buzzer off in synth | JUDGEMENT (IEMs isolate; synth uses DAC) | FW | agreed |
| HF-24 | Buzzer drive | Buzzer via transistor, not GPIO direct; footprint allows a quieter / passive part later | JUDGEMENT | PCB | proposed |
| HF-25 | Screen timeouts | Dim 20 s, off 60 s; any key wakes; waking press swallowed EXCEPT A, B (volume) and 5 (play/pause), which act and show the change | JUDGEMENT; pocket eyes-free convention | FW | agreed |
| HF-26 | Wake always works | No state leaves the display off with no way back (P-01) | Nielsen 1, 3 | FW | agreed |
| HF-27 | Long-press | 600 ms ordinary; 1000 ms for lock, source switch, synth enter/exit; feedback at threshold | iOS default 0.5 s long-press; 1000 ms JUDGEMENT | FW | agreed |
| HF-28 | Key repeat | Volume hold: 500 ms delay, 120 ms per step; full range <= 3 s | OS key-repeat defaults (250-1000 ms); JUDGEMENT | FW | agreed (20 steps ~2.8 s) |
| HF-29 | Debounce | Key registered within 20 ms of contact settling; no double triggers | JUDGEMENT; feeds HF-20 | FW | proposed |

## E. Hearing safety

| ID | Requirement | Value | Source | Team | Status |
|---|---|---|---|---|---|
| HF-30 | One volume path | Volume applies identically in BT, SD, synth; displayed value = real output level | Heuristic P-02 | FW | agreed |
| HF-31 | Default volume | Boot / connect: last used, capped at step 10 of 20 (-20 dB) | ASSUMPTION (EU 85 dBA default principle; no dBA calibration yet) | FW | agreed |
| HF-32 | Ramp | Ramp from mute over 300-500 ms (fw: 400 ms) at boot, BT connect, source switch, resume | JUDGEMENT (no sudden loud onset; hides pops) | FW, PCB (DAC XSMT mute pin) | agreed |
| HF-33 | Upper warning | Above step 15 (-10 dB) needs confirmation (press A again within 2 s) with on-screen warning; re-ask after power-off (20 h cumulative timer TODO) | EN 60065 / 62368-1 + EN 50332: 85 dBA default, warn, 100 dBA max, re-warn per 20 h. Threshold ASSUMPTION until measured | FW | agreed |
| HF-34 | Steps | Log steps of 2 dB, 20 steps, step 1 = -38 dB, 0 = mute | JUDGEMENT (IEM sensitivity) | FW | agreed |
| HF-35 | Calibration | Measure dBA per step with a typical IEM on an ear simulator / coupler before public release; then set HF-31 / HF-33 in dB SPL | WHO-ITU H.870; EN 50332-1 | lead / integrator | open |

## F. Music player interaction

| ID | Requirement | Value | Source | Team | Status |
|---|---|---|---|---|---|
| HF-36 | Always-on keys | 5 play/pause, 6 next, 4 previous, A/B volume work on every screen and in BT and SD | Player conventions; P-07, P-08 | FW | proposed |
| HF-37 | Pause means pause | SD resume continues the same track at the same position | P-06 | FW | proposed |
| HF-38 | Previous | SD: within first 3 s go to previous track, otherwise restart current track. BT: send AVRCP previous (phone applies its own rule) | iPod / phone convention (JUDGEMENT) | FW | agreed |
| HF-39 | Menu navigation | 2/8 up-down, 5 select, 4 back; `*` opens/closes menu from anywhere; each screen shows the way back | Nielsen 3, 6 | FW | proposed |
| HF-40 | Lock | Long-press 1000 ms toggles lock; locked = keys only show "Locked" for 2 s; lock icon in status bar | iPod Hold convention; P-05 | FW | agreed |
| HF-41 | Source switch protected | BT <-> SD needs long-press 1000 ms or menu confirm; tells the consequence ("phone will disconnect") | P-04 | FW | proposed |
| HF-42 | Glanceable status | Player screen in one glance: source, play state, track, volume number, battery | Nielsen 1 | FW | proposed |
| HF-43 | BT discoverability | Not connected: show "Pair: <device name>"; distinguish not connected from radio off | P-17 | FW | proposed |
| HF-44 | Battery | Level in status bar (4 segments or %); notice at ~15% (once, no beep) and warning at 3.45 V (~5%, beep, every 5 min); clean shutdown before cutoff; charging shown | P-09; thresholds JUDGEMENT | FW, PCB (battery ADC on ADC1, charger STAT) | agreed (percent curve needs measuring) |
| HF-45 | Errors | Messages say what to do ("No card. Insert card, then press D"); never block input; detect SD insertion at runtime | P-15, P-16; Nielsen 9 | FW, PCB (SD detect) | proposed |
| HF-46 | Honest visualiser | Driven by the real audio level, or no "LIVE" label | P-12 | FW | proposed |
| HF-47 | Title scroll | ~25-40 px/s with a pause at start, or paging | P-20; speed JUDGEMENT | FW | proposed |
| HF-53 | Unplug pauses | Headphone unplug (JACK_DET) pauses playback (BT: AVRCP pause; SD: pause); plugging back in does not auto-resume; volume ramps on resume | Phone / DAP convention (JUDGEMENT): avoids music suddenly playing aloud or draining battery | FW, PCB (JACK_DET) | agreed |

## G. Synth mode

| ID | Requirement | Value | Source | Team | Status |
|---|---|---|---|---|---|
| HF-48 | Note layout | Default "Rising": `*`,`0`,`#` = C C# D; `7 8 9` = D# E F; `4 5 6` = F# G G#; `1 2 3` = A A# B (right +1 semitone, up +3). A octave up, B octave down, C waveform, D exit (hold). Setting "Phone" keeps the owner's phone-order layout | MPC / Launchpad conventions; isomorphic layouts (Maupin et al. 2011) | FW | agreed; owner to compare |
| HF-49 | Latency | Key-to-sound <= 10 ms, jitter <= 1 ms | Wessel & Wright 2002; Jack et al. 2018 | FW | proposed |
| HF-50 | Buffers | Own small I2S buffer config in synth (BT config holds ~370 ms) | Firmware config calculation | FW | proposed |
| HF-51 | Synth screen | Shows note, octave, waveform; exit needs hold | Nielsen 1, 5 | FW | proposed |
| HF-52 | Scale mode | Later: 12 keys mapped to a scale (major / minor pentatonic) | Launchpad scale mode (JUDGEMENT) | FW | later |

## Validation plan (first prototype)

| Test | Checks | How |
|---|---|---|
| T1 grip | HF-01..05, HF-09 | 5+ people incl. small and large hands, 10 min walking; reach and discomfort notes |
| T2 eyes-free | HF-12, HF-36, HF-40 | In a pocket / not looking: play/pause, volume, lock; count errors |
| T3 legibility | HF-14..16 | Read status at 350 mm in daylight and in a dark room |
| T4 latency | HF-20, HF-49 | Film key + audio out at 240 fps, or scope key line vs DAC output |
| T5 volume | HF-30..35 | Ear simulator / coupler with a typical IEM |
