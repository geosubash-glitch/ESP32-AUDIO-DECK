# FR4 Deck v2: interaction spec

What the v2 firmware does on every screen and for every key. The firmware in
`firmware-proposals/fr4_v2/` implements this document; where the two differ, the code is wrong.
Requirement IDs (HF-xx) point to `hf-requirements.md`, problem IDs (P-xx) to `heuristic-evaluation.md`.

Hardware this assumes (from pcb-electrical, `docs/10-pcb/electrical-design.md`): 1.3" SH1106
128 x 64 OLED, 4 x 4 diode matrix with 12 x 12 mm tact switches, passive buzzer on LEDC, PCM5102A
with a mute/enable line, battery sense on ADC1, charger status lines, headphone jack detect.
No card-detect pin on the SD slot.

## 1. Principles

1. One volume. A and B change the level of whatever is playing, in every mode, and the number
   on screen is the real output level (HF-30, P-02).
2. The four transport keys never move. 5 play/pause, 4 previous, 6 next, A/B volume act the same
   on both player screens and in both sources (HF-36, P-08).
3. Anything that changes the source or locks the keys takes two steps or a 1 s hold (HF-27, HF-41,
   P-04).
4. Nothing blocks. Errors show for 2 s on top of the screen and the keys keep working (HF-21,
   HF-45, P-15).
5. The screen can always come back. Any key wakes it (HF-26, P-01).
6. Every screen keeps the same status bar, and the footer says how to get out (HF-19, HF-39).

## 2. States

| State | What the user sees | How you get there | How you leave |
|---|---|---|---|
| Boot | Name, model, firmware version, 1.2 s | Power switch on | Automatic, to Player in the last used source (BT or SD; never synth) |
| Player / Now playing | Title, artist or track number, progress (SD), volume | Boot, closing a list, C from Levels | `*` menu, D source picker, C levels, hold D synth |
| Player / Levels | Real L/R peak meters and a 6 s level history | C from Now playing | C, `*`, D, hold D |
| Player, BT not connected | "Pair your phone with FR4 Deck", waiting dots | BT source with no phone linked | Phone connects; D or `*` |
| Player, SD empty | "No SD card / Insert a card" or "No WAV files" in the title area | SD source without a usable card | Card inserted (retried every 3 s), or switch source |
| Menu | 6 rows, 4 visible | Short `*` from a player screen | 4 or `*` back to player; 5 on a row |
| Settings | 7 rows, 4 visible | Menu > Settings | 4 back to menu, `*` to player |
| Source picker | Bluetooth / SD card / Synth, current one marked "now" | Short D from a player screen | 5 select, 4 or `*` cancel, 4 s with no key |
| Synth | Note, octave, waveform, map of the 12 note keys | Hold D 1 s from a player screen, or Menu > Synth, or picker > Synth | Hold D 1 s (back to the previous source and view) |
| Shutdown | "Battery empty / Charge with USB-C / Turning off", 3 s | Battery below 3.30 V without USB power | Deep sleep; wakes when charging starts |

Conditions that sit on top of any state (they are flags, not states):

| Flag | Effect | Set | Cleared |
|---|---|---|---|
| Dim | Contrast to 0 | 20 s with no key (setting: 10 s, 20 s, 60 s, never) | Any key |
| Screen off | Panel off, audio continues. An open list closes to the player first, so A, B and 5 work in the pocket | 60 s with no key (30 s, 60 s, 5 min, never), or Menu > Screen off | Any key; A, B and 5 also act (HF-25). When locked, `*` passes so one hold wakes and unlocks |
| Locked | Lock icon in the status bar; keys only show "Keys locked / Hold * to unlock" | Hold `*` 1 s on any screen except synth | Hold `*` 1 s |
| Muted | "MUTED" in place of the volume bar | 0 on a player screen | 0 again, or A/B |
| Toast | Box with two lines, 2 s | Errors and confirmations (table in section 7) | Time |
| Volume HUD | Large volume number and bar, 1.2 s | A, B, 0, phone volume change | Time |
| Hint bar | Footer "5 play 4/6 skip *menu", 2 s | A key with no function on a player screen | Time |
| Early battery notice | Toast "Battery 15%" once, no beep | Shown percent at or below 15 % (assumed curve) | USB power resets it |
| Low battery | Battery outline blinks, toast and beep every 5 min | Below 3.45 V | Above 3.50 V or USB power |

### State diagram

```mermaid
stateDiagram-v2
    [*] --> Boot
    Boot --> NowPlaying: 1.2 s
    NowPlaying --> Levels: C
    Levels --> NowPlaying: C
    NowPlaying --> Menu: short *
    Levels --> Menu: short *
    Menu --> Settings: 5 on Settings
    Settings --> Menu: 4
    Menu --> NowPlaying: 4 or *
    Settings --> NowPlaying: *
    NowPlaying --> SourcePicker: short D
    Levels --> SourcePicker: short D
    SourcePicker --> NowPlaying: 5 on BT/SD, 4, *, 4 s idle
    SourcePicker --> Synth: 5 on Synth
    Menu --> Synth: 5 on Synth
    NowPlaying --> Synth: hold D 1 s
    Levels --> Synth: hold D 1 s
    Synth --> NowPlaying: hold D 1 s
    NowPlaying --> Shutdown: battery < 3.30 V
    Synth --> Shutdown: battery < 3.30 V
    Shutdown --> [*]: deep sleep
```

(Exits from Synth and closing a list return to whichever player view was open before, Now playing
or Levels. The diagram shows Now playing only to keep it readable.)

## 3. Key map

Key words printed on the board under the keys (agreed with aesthetics and pcb-layout):
4 PREV, 5 PLAY, 6 NEXT, A VOL+, B VOL-, C VIEW, D SOURCE, 0 MUTE, `*` MENU with "HOLD LOCK"
under it. 1, 2, 3, 7, 8, 9 and # carry only their legend. Note names are not printed because
there are two synth layouts.

Press types: **tap** acts on press. **short** acts on release if released before the hold time.
**long** = 600 ms (seek). **hold** = 1000 ms (lock, synth). **repeat** = after 500 ms, every 120 ms.

### Global (every state except where the state table says otherwise)

| Key | Action |
|---|---|
| A / B | Volume up / down, tap + repeat. In synth only with D held. |
| `*` hold 1 s | Lock / unlock. Not in synth (`*` is a note there). |
| Any key while the screen is off | Wakes the screen. A, B, 5 also act; all others are swallowed. |
| Any key while locked | Shows "Keys locked / Hold * to unlock". Only the `*` hold does anything. |

### Player (Now playing and Levels, BT and SD)

| Key | Bluetooth | SD card |
|---|---|---|
| 5 tap | Play / pause (AVRCP) | Play / pause. Pause keeps the position; resume fades in over 400 ms (HF-37, P-06) |
| 4 short | Previous (AVRCP; the phone applies its own restart rule) | In the first 3 s: previous track. Later: restart this track (HF-38, P-07) |
| 6 short | Next (AVRCP) | Next track |
| 4 / 6 long + repeat | Nothing | Seek back / forward 5 s per step |
| A / B tap, repeat | Volume, 20 steps of 2 dB. Going above 15 needs a second A press within 2 s (HF-33) | Same |
| 0 tap | Mute / unmute | Same |
| C tap | Now playing / Levels | Same |
| `*` short | Menu | Menu |
| `*` hold | Lock | Lock |
| D short | Source picker | Source picker |
| D hold | Synth | Synth |
| 1 2 3 7 8 9 # | No function: footer shows the key hints for 2 s, no click (HF-22) | Same |

### Lists (Menu, Settings, Source picker)

| Key | Action |
|---|---|
| 2 / 8 tap, repeat | Cursor up / down (stops at the ends, no wrap) |
| 5 tap | Select / change the value on this row |
| 4 tap | Back: Settings to Menu, Menu or Picker to the player |
| `*` short | Close to the player |
| D tap | Picker only: next row (so D, D, 5 picks SD from BT without moving the thumb far) |
| A / B | Volume |
| Others | Ignored, no click |

Menu rows: Bluetooth, SD card, Synth (current source has a square marker), Disconnect phone or
Reconnect phone (label follows the link state, P-11), Screen off, Settings.

Settings rows (5 cycles the value): Key clicks On/Off; Volume limit 20/17/14; Brightness
Night/Mid/High (default Mid, HF-17); Screen dim 10s/20s/60s/Never; Screen off
30s/60s/5min/Never; Note layout Rising/Phone; About (firmware version and battery voltage).

### Synth

Note keys play on press and stop on release, monophonic, last key wins; overlapping presses
glide without a new attack (legato).

Default layout "Rising" (HF-48): pitch goes up the grid like MPC pads and Launchpad, one semitone
per column to the right, three per row upward.

| | col 1 | col 2 | col 3 | col 4 |
|---|---|---|---|---|
| row 1 | 1 = A | 2 = A# | 3 = B | A = octave + (D held: volume +) |
| row 2 | 4 = F# | 5 = G | 6 = G# | B = octave - (D held: volume -) |
| row 3 | 7 = D# | 8 = E | 9 = F | C = next waveform |
| row 4 | `*` = C | 0 = C# | # = D | D = shift; hold 1 s alone = exit |

Setting "Note layout: Phone" gives the owner's original proposal (1 = C, 2 = C#, ... # = B, pitch
going down the grid). The owner should try both; see the open questions in `ixd-report.md`.

Octave range 1 to 7 (default 4, the note under `*` is C4 = 261.6 Hz). Waveforms cycle Sine,
Square, Saw, Triangle. A short D tap alone shows "Hold D to exit / D + A/B: volume". The buzzer
is silent in synth (HF-23). Octave and waveform are remembered.

## 4. Timing and sound

| Item | Value | Req |
|---|---|---|
| Key scan | 1 kHz in its own task, change accepted after 3 equal scans (about 3 ms) | HF-29 |
| Long / hold | 600 ms / 1000 ms; a double tick sounds at the moment the threshold is reached | HF-27 |
| Repeat | 500 ms delay, 120 ms rate (0 to 20 steps in about 2.8 s) | HF-28 |
| Click | 18 ms tick at 4 kHz on press, before the action | HF-20, HF-22 |
| Double tick | Two 18 ms ticks, 40 ms apart: long-press accepted | HF-22 |
| Mode tone | 100 ms: source change, leaving synth | HF-22 |
| Refuse tone | 160 ms at half pitch: not possible (no phone, no card) | HF-22 |
| Warning | Two 80 ms tones: battery low, loud volume (sounds even with clicks off) | HF-22 |
| Volume ramp | 400 ms from silence at boot, phone connect, phone resume, SD resume, source switch | HF-32 |
| Fade out | 80 ms before pause (SD) and before a source switch | HF-32 |
| Volume boot cap | Last used, at most step 10 (-20 dB) at boot and on phone connect. For 3 s after a phone connects, the level the phone sends is also held to step 10 | HF-31 |
| Loud warning | Above step 15 (-10 dB): second A press within 2 s; asked again after every power-off. Holding A stops at 15 and shows the warning; it never passes it | HF-33 |
| Screen | Dim 20 s, off 60 s; redraw at most 20 fps and only when something changed | HF-25 |
| Burn-in | Status bar moves 1 px every 3 minutes | HF-18 |
| Title scroll | 30 px/s after a 1.5 s pause, 36 px gap between copies | HF-47 |
| Synth latency | Debounce 3 to 4 ms + DMA queue 3 x 64 frames (4.35 ms, always full while the writer blocks) + up to one render block 1.45 ms + DAC filter about 0.5 ms (ASSUMPTION): about 9 ms typical, 10.5 ms worst. Not measured (T10) | HF-49 |

## 5. Screen layouts

All text uses the Adafruit GFX built-in 5 x 7 font in a 6 x 8 cell, which is monospace and
matches the owner's decision to use monospace for all device text. Size 2 is 12 x 16 px,
size 3 is 18 x 24 px. White on black, no icons beyond the glyphs drawn below. Rendered from the
firmware's own drawing code (`ui_draw.cpp`, compiled on a PC against Adafruit GFX):
`screens/00-all-screens.png` and one PNG per screen, 4 x scale.

### Grid (every screen)

| Zone | Rows (y) | Content |
|---|---|---|
| Status bar | 0 to 8, line at y 10 | Source tag inverted at x 0 (BT / SD / SYN, width 6n+3), play glyph at tag+4, state text, lock glyph at x 101 to 107, battery at x 111 to 127 |
| Content | 12 to 53 | Screen specific |
| Footer | 56 to 63, line at y 54 | Only on lists, synth, pairing and the hint bar |

The 1 px burn-in shift applies to the status bar tag and text only.

Battery glyph: outline 15 x 7 at (111,1), tip 2 x 3 at (126,3), four 2 x 3 segments (above 75,
50, 25, 5 %). Charging: lightning stroke inside. Full on USB: stroke plus one segment. Low:
outline blinks at 1 Hz. Nothing is drawn on the v1 perfboard build, which has no sense pin.

### Now playing (`03-bt-playing.png`, `04-sd-paused.png`)

| Element | Position | Notes |
|---|---|---|
| Status | tag, play glyph (triangle / two bars / square), SD elapsed time "1:23" | |
| Title | size 2 at (0,13), 16 px tall | Left aligned. Scrolls if wider than 128 px |
| Line 2 | size 1 at (0,31) | BT artist, or "Track 3 of 24" |
| Progress | 1 px line at y 43, 3 px bar from y 42 | SD only |
| Volume bar | 20 segments 4 x 8 px at x = 5i, y 49 to 56; empty steps are a 1 px base line at y 56 | |
| Volume number | size 2, right aligned to x 127, y 47 | Primary info at 16 px (HF-16) |

### Pairing (`02-bt-pairing.png`)

"Pair your phone with" centred at y 14, device name size 2 centred at y 25, "Waiting" with
animated dots at y 44, footer "D source      * menu". The status text says "NO PHONE" so the
user can tell "not connected" from "radio off" (the radio is never off in v2, P-17).

### Levels (`05-levels.png`)

L and R bars 6 px tall at y 13 and y 21, x 8 to 127, scaled to the peak of the signal before
the volume control, with a 1 px peak-hold line that falls 4 units per frame. Below, a 64-column
history of the louder channel, 2 px per column, 30 px tall, one column every 100 ms (6.4 s).
Status text "LEVEL". When nothing plays: "no signal". The label "LIVE" from v1 is gone (P-12).

### Lists (`06-menu.png`, `07-settings.png`, `08-source-picker.png`)

Rows at y = 13 + 10 r for r = 0..3, text at x 8, value right aligned to x 121. Selected row
inverted, 124 x 10 px from y - 1. Marker square 3 x 3 at x 2. Scrollbar at x 126 to 127 from
y 12, 40 px track (dotted), thumb height 40 x 4 / rows. The last visible row ends at y 52, two
pixels above the footer line (fixes P-10). Footer "2/8 move 5 ok 4 back", picker
"D/8 next 5 ok 4 back".

### Synth (`09-synth.png`, `10-synth-shift.png`)

| Element | Position |
|---|---|
| Status | tag "SYN", waveform name |
| "NOTE" | size 1 at (0,12) |
| Note name | size 3 at (0,21), e.g. "C#4"; "--" when silent |
| "OCT 4" | size 1 at (0,45) |
| Waveform drawing | one cycle, 24 x 8 px at (40,45) |
| Key map | 3 x 4 cells of 10 x 9 px at x 95 + 11c, y 12 + 10r. Naturals: outline and letter. Sharps: filled. The key being played inverts. |
| Footer | "A/B oct C wave hold D"; while D is held "D+A/B volume   9/20" |

### Overlays (`11-volume-hud.png`, `12-volume-warning.png`, `13-locked.png`, `14-no-sd.png`)

Volume HUD: box 120 x 36 at (4,14), "VOLUME" and "of 20" at y 18, number size 2 at (10,30), bar
of 20 segments 3 x 14 px at x 40 + 4i. Toast: box 120 x 28 at (4,18), two centred lines at y 23
and y 34. Both clear the content zone behind them; the status bar stays visible so the user
still sees source, lock and battery.

## 6. Bluetooth behaviour

- The Bluetooth stack starts once at boot and is never stopped (v1 called `a2dp_sink.end()` on
  every switch to SD and never called `start()` again).
- Switching away from BT sends AVRCP pause. The phone stays linked, so switching back is instant.
  The picker does not warn "phone will disconnect" (HF-41) because it no longer does.
- If the phone starts playing while SD or synth is active, a toast says "Phone is playing /
  D: switch source". The deck does not switch by itself.
- Phone volume changes (AVRCP absolute volume) move the deck's volume step, with the same limit
  and loud warning. If the phone asks for more than step 15 before the warning was confirmed on
  the deck, the deck clamps to 15 and tells the phone.
- Auto-reconnect to the last phone at boot (ESP32-A2DP `start(name, true)`).

## 7. Messages

| Situation | Toast line 1 | Line 2 | Sound |
|---|---|---|---|
| Switch to SD | SD card | Reading card... | mode |
| Switch to BT | Bluetooth | Phone connected / Waiting for phone | mode |
| No card | No SD card | Insert a card (found by the 3 s retry) | refuse |
| Card has no WAV | No WAV files | Add WAVs, press 5 | refuse |
| Card pulled during play | SD card removed | Insert a card | refuse |
| Only unsupported files | No playable WAV | 16-bit PCM WAV only | refuse |
| Card found by the 3 s retry | SD card found | | |
| Last track ended | End of list | | |
| 5 in BT with no phone | No phone connected | Pair: FR4 Deck | refuse |
| Phone links / unlinks | Phone connected / Phone disconnected | | |
| Loud | Loud. Press A again | to go above 15 | warning |
| Phone asks for loud | Loud volume | Press A on the deck | |
| Lock / any key while locked | Keys locked | Hold * to unlock | double tick |
| Unlock | Keys unlocked | | double tick |
| Headphones unplugged | Headphones out | Paused | |
| Shown percent at or below 15 % | Battery 15% | Charge soon | |
| Battery below 3.45 V | Battery low | Charge soon | warning |
| D tap in synth | Hold D to exit | D + A/B: volume | |

## 8. Not in v2 (considered and left out)

- Track list browsing on SD. 16 keys and a 4-row list make a 200-file list slow; next/previous
  and seek cover listening. Revisit with folders.
- Shuffle and repeat modes. No key left that is not already learned for something else.
- Synth scale mode (HF-52) and a second voice. The engine has room (section 4 of `ixd-report.md`).
- Turning Bluetooth off to save power. Needs measurement of the BT idle current first.
- An on-device help page (P-23). The hint bar and the board labels cover the main keys.
