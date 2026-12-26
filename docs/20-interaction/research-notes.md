# Human factors research notes (hf-research)

Scope: FR4 Deck v2, a handheld ESP32 music player / Bluetooth receiver with a 4x4 keypad, 128x64 OLED,
buzzer feedback, used with in-ear monitors (IEMs). These notes collect sources and what they mean for us.
Numbered requirements built from them are in `hf-requirements.md`.

Labels used below:
- **Source**: a published standard, paper or official doc. Where only a secondary copy could be read,
  that is said (several standards are paywalled; web fetch of some hosts was blocked in this session,
  so some facts come from search-result summaries of the source).
- **JUDGEMENT**: our reasoning, not from a source. Treat as a design proposal to be tested.
- **ASSUMPTION**: a value we had to pick to move on; needs measuring.

## 1. Who holds it and how

| Finding | Source |
|---|---|
| Design range convention: 5th-percentile female to 95th-percentile male covers 90% of users. | Pheasant & Haslegrave, *Bodyspace*; summarised at CityU online anthropometry course (personal.cityu.edu.hk/meachan, ch.2). |
| Hand breadth (metacarpal): US Army ANSUR 1988 P5 female 70 mm, P95 male 89 mm; ANSUR II (2016) 75 to 91 mm. Colombian survey: 68.5 mm (P5 F) to 90.8 mm (P95 M). | ANSUR comparison table, PMC10308009 T1; Chaurand et al. 2007 via PMC9225906 tab3 (secondary reading). |
| Of 1,333 people observed using phones in public, 49% used one hand, 36% cradled (one hand holds, the other taps), 15% two hands. Grip changes often during use. | Hoober, "How do users really hold mobile devices?", UXmatters, Feb 2013 (36/15 split read from a reproduction of its chart, Roselli 2013). |
| Handheld reading distance: mean 36.2 cm for text messages (range 17.5 to 58 cm), 32.2 cm for web pages. | Bababekova, Rosenfield, Hue, Huang, *Optom Vis Sci* 2011;88(7):795-7 (PubMed 21499163). |

What it means for us:
- The 4x4 grid is ~62 x 60 mm. Held in one hand, the thumb will not comfortably cover all 16 keys
  (JUDGEMENT, from the thumb-zone pattern Hoober describes for phones). Expect the cradle grip for menus
  and synth, and one-thumb use for the always-used keys. So play/pause and volume should sit where the
  holding thumb lands: middle and right columns for a right-hand hold. The current map (5 play,
  A/B volume) already fits.
- Width under ~76-80 mm stays near the P5 female hand breadth, so the hand can wrap the sides
  (JUDGEMENT; everyday phones at 70-78 mm are the reference).
- Design viewing distance for the display: 350 mm (Bababekova et al.).
- Antenna (from pcb-layout: ESP32 antenna top-left): the hand grips sides and lower half, top edge stays
  free, which suits the antenna. Keep the grip zone away from the top 20 mm (JUDGEMENT).

## 2. Physical keys

| Finding | Source |
|---|---|
| Push buttons: surface concave or textured to stop the finger slipping; keypads should give tactile feedback on every press. | MIL-STD-1472 (D/G text) as reproduced in FAA HF-STD-001 ch.6 sec.4 (read via search summaries; host blocked). |
| FAA HF-STD-001 ch.6 table: 19 mm horizontal / 16 mm vertical minimum centre spacing for one control type, 2.8 to 11 N resistance, 2 mm displacement. Which control row it applies to could not be confirmed. | FAA HF-STD-001B ch.6 (secondary). Reference point only. |
| Keyboards: ISO 9241-4 era guidance gives key displacement 1.5 to 6.0 mm, 2.0 to 4.0 mm preferred for fast accurate keying; full-size pitch is the familiar 19 mm. Current standard ISO 9241-410:2008 (confirmed 2026), tests in ISO/TS 9241-411:2012. | ISO/DIS 9241-4.2 quoted in Marklin & Nagurka (Marquette Univ.); ISO catalogue. 9241-410 text not available to us. |
| One-handed thumb targets: no significant error-rate difference for targets >= 9.6 mm; 9.2 mm (discrete) / 9.6 mm (serial) recommended. A replication found errors flatten above ~7.7 mm. | Parhi, Karlson, Bederson, MobileHCI 2006 (touchscreen); Sergeeva replication. |
| Telephone keypads: tactile identifier (raised dot) on the "5" key so keys can be found without looking. | ITU-T E.161 (2001) section 3.6; ETSI ES 201 381 V1.1.1 (1998) fig.1. |

What it means for us (JUDGEMENT where not sourced):
- Keyboard rules (19 mm pitch, 2-4 mm travel) target ten-finger typing. Our keys are pressed one at a
  time by a thumb or finger, like a phone keypad or remote. Touch research puts the point of diminishing
  returns for thumbs near 10 mm; physical keys add edge cues on top.
- Chosen with pcb-layout: 12 x 12 mm caps at 16 mm pitch (4 mm gaps), A-D column 2 mm further out
  (18 mm) so the function column can be found by touch.
- 12x12 tact switches travel only ~0.25-0.5 mm, much less than keyboard guidance; this is normal on
  remotes and handheld instruments and the snap carries the feedback. Force: pick the firmer option of
  the switch family (~1.5-2.6 N) to resist pocket presses (ASSUMPTION; test).
- Raised dot on "5" (E.161) doubles as the play/pause anchor. Different cap shape and height for A-D.

## 3. Display

| Finding | Source |
|---|---|
| Character height: minimum 16 arcmin; 20 to 22 arcmin preferred; 16 to 18 may be acceptable depending on contrast. | ISO 9241-303:2011 / ANSI/HFES 100-2007, as quoted by UXmatters (2009) and a Taylor & Francis handbook chapter (primary texts paywalled). |
| 1.3" 128x64 OLED: active area 29.4 x 14.7 mm, controller SH1106. | Pololu #3760/3761; DisplayModule DM-OLED13-637 datasheet. |
| 0.96" 128x64 SSD1306: active area ~21.7 x 11.2 mm (Waveshare 0.96" OLED A). The often quoted 21.74 x 10.86 mm was not verified. | Waveshare product page. |

Our calculation at 350 mm. 16 arcmin = 1.63 mm; 20 arcmin = 2.04 mm.

| Panel | mm/px | 7-px cap (font size 1) | 14-px cap (size 2) | px needed for 16' / 20' |
|---|---|---|---|---|
| 0.96" | 0.170 | 1.19 mm = 11.7' (below minimum) | 2.38 mm = 23' | 9.6 / 12.0 |
| 1.3" | 0.230 | 1.61 mm = 15.8' (borderline) | 3.22 mm = 32' | 7.1 / 8.9 |

On the current 0.96" panel all small text (status bar, menu, VOL label) is below the minimum. Move to
1.3" (accepted by pcb-layout, pending pcb-electrical) and keep anything read during use >= 9 px tall.

Other points (JUDGEMENT unless noted): OLED is emissive with very high contrast and a wide viewing angle,
so the problem is brightness in the dark (README: "cut the glare in a dark room"). The controller's
contrast command (0x81, 0-255) can dim it. Static content on OLEDs ages unevenly (burn-in): dim, shift
and switch off when idle.

## 4. Feedback and latency

| Finding | Source |
|---|---|
| ~0.1 s is the limit for a response to feel instantaneous. | Card, Moran & Newell 1983; Nielsen, *Usability Engineering* 1993. |
| Button feedback latency acceptable: visual 30-85 ms, audio 20-70 ms, tactile 5-50 ms. | Kaaresoja, PhD thesis, Univ. of Glasgow 2016, building on Kaaresoja, Brewster, Lantz, *ACM TAP* 11(2) 2014. |
| Keypads with constant 18 ms feedback delay and low variation were faster and had fewer errors than ones with variable delay. | Kaaresoja et al., INTERACT 2011. |

What it means for us:
- Click must start within ~20-50 ms of the press, screen change within ~85 ms, and both must be
  consistent. Today the buzzer uses blocking `delay(30)` / `delay(100)` inside the audio loop, which
  delays screen updates and can starve SD playback (heuristic evaluation P-14).
- With IEMs in, a case buzzer is muffled (JUDGEMENT; IEMs isolate). The switch snap is the primary
  feedback, the buzzer secondary and switchable. A quiet click mixed into the audio stream is a later option.

## 5. Hearing safety

| Finding | Source |
|---|---|
| WHO-ITU safe listening: adult weekly allowance 1.6 Pa2h (= 80 dBA for 40 h/week); sensitive mode 0.51 Pa2h (= 75 dBA for 40 h). Devices should estimate dose and warn. | WHO-ITU H.870 (2022, in force). Numbers from our reading of H.870; search confirmed the standard, not the figures. Verify before quoting externally. |
| EU personal music players (EN 60065 / EN 60950-1 amendment, measured per EN 50332, in force Jan 2013): default limit 85 dBA; user may go up to 100 dBA max after acknowledging a warning; warning repeated after each 20 h of listening. Now carried in EN/IEC 62368-1 with a dose-based option (EN 50332-3). | Belgian FPS Health, "Noise standard personal music players"; CENELEC presentation; Oppo A11w manual reproducing the clause. |

What it means for us: our 0-127 volume cannot be converted to dBA without the IEM's sensitivity and an
ear-simulator measurement, and IEMs reach high levels at low drive (ASSUMPTION). So the safety has to be
procedural: low default, ramp from mute, confirm above a threshold, log steps. A product sold in the EU
would need the EN 50332 measurement.

## 6. Music player conventions (JUDGEMENT, benchmarked on common products)

Users of iPods, DAPs, phone lock screens and headphone remotes expect:
- Play/pause, next/previous and volume always available, on any screen, one press.
- Hold-to-repeat on volume; long-press next/previous to seek is common but optional.
- A hold/lock so pocket presses do nothing (iPod "Hold" slide; phone lock).
- Glanceable status: source (BT/SD), play state, volume, battery.
- Volume and play/pause working with the screen off, showing the change when used.

## 7. Synth mode

| Finding | Source |
|---|---|
| Digital instruments: aim for < 10 ms action-to-sound latency, < 1 ms jitter. | Wessel & Wright, *Computer Music Journal* 2002. |
| Percussion study: 10 ms rated the same as 0 ms; 20 ms and 10 +-3 ms jitter rated significantly worse. | Jack, Mehrabi, Stockman, McPherson, *Music Perception* 2018. |
| Isomorphic layouts (same interval = same step everywhere) keep chord/scale shapes when transposed; claimed to help learning, not rigorously proven. | Maupin, Gerhard, Park 2011, via Park & Gerhard NIME 2013; "Isomorphic keyboard" (Wikipedia). |
| Pad conventions: MPC pad 1 bottom-left, numbering rises right and upward; Launchpad and LinnStrument note modes rise in pitch left-to-right, bottom-to-top. | Akai MPC / Novation Launchpad / LinnStrument manuals (JUDGEMENT on versions; long-standing conventions). |

What it means for us:
- The owner's proposal (keys 1 to # in phone order = C to B) has pitch rising downward, against pad
  conventions. Same 12 keys mapped bottom-up keeps the idea: `*`,`0`,`#` = C C# D; `7 8 9` = D# E F;
  `4 5 6` = F# G G#; `1 2 3` = A A# B. Right = +1 semitone, up = +3: isomorphic. A-D stay octave up,
  octave down, waveform, exit. A two-row piano layout does not fit three columns (three white keys).
- Current BT-mode I2S buffers (32 x 2048 bytes) hold ~370 ms of audio at 44.1 kHz/16-bit/stereo, far
  outside 10 ms. Synth needs its own small buffer config.

## Sources

- ITU-T E.161 (02/2001), section 3.6. https://www.itu.int/ITU-T/recommendations/rec.aspx?rec=5344
- ETSI ES 201 381 V1.1.1 (1998). https://www.etsi.org/deliver/etsi_ES/201300_201399/201381/01.01.01_60/es_201381v010101p.pdf
- ISO 9241-410:2008; ISO/TS 9241-411:2012. https://www.iso.org/standard/38899.html
- ISO 9241-303:2011; ANSI/HFES 100-2007; draft BSR/HFES 100-2026 https://www.hfes.org/Portals/0/Uploads/BSR%20HFES%20100-2026%20Draft%20%28003%29.pdf
- UXmatters 2009, text treatment. https://www.uxmatters.com/mt/archives/2009/01/text-treatment-and-the-user-interface.php
- FAA HF-STD-001B. https://hf.tc.faa.gov/hfds/
- MIL-STD-1472. https://denix.osd.mil/soh/references/military-standards/mil-std-1472f-human-engineering
- Marklin & Nagurka. https://www.eng.mu.edu/nagurka/NagurkaMarklin_Measurement%20of%20Impedance%20Characteristics%20Keys.pdf
- Parhi, Karlson, Bederson 2006. https://dx.doi.org/10.1145/1152215.1152260
- Hoober 2013. https://uxmatters.com/mt/archives/2013/02/how-do-users-really-hold-mobile-devices.php
- Bababekova et al. 2011. https://pubmed.ncbi.nlm.nih.gov/21499163/
- Anthropometry: https://pmc.ncbi.nlm.nih.gov/articles/PMC10308009/table/T1 , https://pmc.ncbi.nlm.nih.gov/articles/PMC9225906/table/tab3
- Kaaresoja 2016 thesis https://theses.gla.ac.uk/7075 ; Kaaresoja, Brewster, Lantz 2014 (ACM TAP 11(2))
- Wessel & Wright 2002; Jack et al. 2018 https://qmro.qmul.ac.uk/xmlui/bitstream/handle/123456789/44614/Jack%20Action-sound%20Latency%202018%20Accepted.pdf
- WHO-ITU H.870 https://www.who.int/publications/i/item/9789241515276 , https://www.itu.int/ITU-T/recommendations/rec.aspx?rec=14953
- EU limits https://www.health.belgium.be/en/noise-standard-personal-music-players
- Pololu 1.3" OLED https://www.pololu.com/product/3761 ; Waveshare 0.96" OLED https://www.waveshare.com/
- Isomorphic keyboards https://en.wikipedia.org/wiki/Isomorphic_keyboard ; Park & Gerhard NIME 2013 https://nime.org/web_archive/2013/program/papers/day2/paper6/65/65_Paper.pdf

Limits: no user testing yet; several standards read through secondary copies; dBA mapping needs a
measurement rig. Open items in `STATUS.md`.
