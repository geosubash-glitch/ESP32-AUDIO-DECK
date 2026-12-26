# FR4 Deck v2 firmware (proposal)

Arduino sketch for the v2 board. It implements `docs/20-interaction/interaction-spec.md` and the
pin map in `docs/10-pcb/electrical-design.md`. It has been compiled but not run on hardware yet.

## Build

- Arduino IDE 2 or arduino-cli, board **ESP32 Dev Module**, Partition Scheme
  **Huge APP (3MB No OTA/1MB SPIFFS)**.
- ESP32 Arduino core **3.3.x** (tested 3.3.13). Core 3.0.7 does not work with the current
  arduino-audio-tools: it includes `<format>`, which the older GCC in 3.0.x does not have.
- Libraries (versions used for the compile below):

| Library | Version | Where |
|---|---|---|
| ESP32-A2DP | 1.8.12 (commit 280ecb2) | github.com/pschatzmann/ESP32-A2DP |
| arduino-audio-tools | 1.3.0 (commit 6930e32) | github.com/pschatzmann/arduino-audio-tools |
| Adafruit GFX Library | 2.0.1 | Library Manager |
| Adafruit BusIO | 1.17.4 | Library Manager |
| Adafruit SH110X | 2.1.15 | Library Manager (v2 board, 1.3" SH1106) |
| Adafruit SSD1306 | 2.5.18 | Library Manager (only for the v1 perfboard profile) |

The Keypad library is no longer used (see "Keys" below).

### Board profile

`config_pins.h` holds every GPIO. `FR4_BOARD_V2` (default) is the custom PCB. Uncomment
`#define FR4_BOARD_V1 1` to run the same firmware on the existing perfboard build (old pins,
0.96" SSD1306, active buzzer, no battery sense, no jack detect, no mute line). That is the first
test to do: it checks all the interaction changes before the PCB exists.

## Compile result

Compiled on 2026-12-26 with arduino-cli 1.1.1, core esp32:esp32 3.3.13, the libraries above,
`--warnings all`:

| Profile | Result | Flash | RAM (static) |
|---|---|---|---|
| FR4_BOARD_V2 | compiles, no warnings from sketch files | 1,281,927 B (40 % of 3 MB) | 49,212 B (15 %) |
| FR4_BOARD_V1 | compiles, no warnings from sketch files | 1,263,038 B (40 %) | 48,892 B (14 %) |

Re-run after the verification fixes (same toolchain, same day).

For comparison the v1 sketch compiles to 1,271,626 B / 46,316 B with the same toolchain.

How it was built in a sandbox with restricted network access (only needed if you repeat it
offline; the IDE does all of this for you): the Arduino package index host was blocked, so the
ESP32 core was installed from a local copy of Espressif's `package_esp32_index.json` (fetched
from the GitHub raw mirror), trimmed to the esp32 tools; libraries were cloned from GitHub; the
`ctags` tool (also from the blocked host) was replaced with an empty script through
`--build-property runtime.tools.ctags.path=...`. That only turns off automatic prototype
generation for the `.ino`, which this sketch does not need because all code is in `.cpp` files.

Not verified: anything at run time. Timing, audio quality, Bluetooth behaviour, heap use with
BT + SD + synth all active, and the synth latency figures are calculations until tested.

## Files

| File | What it does |
|---|---|
| `fr4_v2.ino` | Calls `appSetup()` / `appLoop()` |
| `config_pins.h` | All GPIOs, both board profiles |
| `config_ux.h` | Every timing, threshold and step, each tagged with its HF requirement |
| `app.cpp` | State machine: screens, keys per state, toasts, timers, battery and jack handling |
| `keys.cpp` | 1 kHz matrix scanner task, debounce, Down / Up / Long / Hold / Repeat events, fast hook for synth notes |
| `audio.cpp` | I2S output, one volume and level meter for all sources, A2DP sink, SD WAV player task |
| `synth.cpp` | Monophonic oscillator, 4 waveforms, envelope, both note layouts |
| `buzzer.cpp` | Non-blocking click patterns on an esp_timer (LEDC tone on the passive buzzer) |
| `power.cpp` | Battery voltage and percent, charger status, jack detect, deep sleep |
| `settings.cpp` | Settings in NVS, written 2 s after the last change |
| `ui_model.h`, `ui_draw.cpp` | Screen data and drawing. Plain Adafruit GFX, also compiles on a PC (used to render `docs/20-interaction/screens/`) |
| `display_hal.h` | SH1106 / SSD1306 switch |

## How it is put together

Tasks (all on core 1; the Bluetooth controller and host stay on core 0):

| Task | Priority | Job |
|---|---|---|
| keys | 4 | Scans the matrix every 1 ms, queues key events. Calls the synth directly on note press/release |
| audio | 3 | SD: reads WAV data and writes it to the output. Synth: renders 64-frame blocks. Idle otherwise |
| A2DP (library) | library default | Decodes BT audio and writes it to the output |
| loop | 1 | UI: handles key and audio events, draws the screen at up to 20 fps |

Audio path: every source writes into its own `SourcePort`. Only the active source passes; the
port measures the peak (for the Levels screen, before volume), applies the volume with a ramp,
and writes to the one `I2SStream`. The A2DP library's own volume scaling is replaced with
`A2DPNoVolumeControl`, so the volume is applied once, the same way in BT, SD and synth.
Source switches fade out over 80 ms, pull AUDIO_EN (DAC soft mute and headphone amp enable) low,
reconfigure I2S (small DMA buffers for synth, larger for playback), wait 10 ms, unmute, and fade in.

Bluetooth is started once and never stopped. v1 stopped A2DP when switching to SD and never
started it again.

### Keys

The Keypad library was dropped. It is polled from `loop()`, and every OLED flush (about 25 ms at
400 kHz I2C) delays it, which is too slow for synth notes. The scanner drives one column LOW at a
time (others high-Z, as the diode matrix needs), waits 10 us, reads the four rows and accepts a
change after 3 equal scans. pcb-electrical's row capacitance estimate (~30 pF, 10k pull-up) gives
a settle time near 1.5 us.

### SD playback

The player parses the WAV header itself (RIFF chunks, `fmt `, `data`) instead of using the
audio-tools WAV decoder, so it knows the exact data position for pause, seek, elapsed time and
"previous restarts the track". Supported: 16-bit PCM, mono or stereo, 8 to 48 kHz. Files are read
from the root and one folder level, sorted by name, up to 255. No card-detect pin exists, so while
SD is the source and no card is found, the mount is retried every 3 s.

### Synth

Phase-accumulator oscillator in float (the ESP32 has a single-precision FPU), PolyBLEP on saw and
square to cut aliasing, 3 ms attack and 60 ms release, last-note priority with legato. 44.1 kHz,
64-frame blocks, I2S DMA 3 x 64 frames. Estimated key-to-sound: 3 to 4 ms debounce + 4.35 ms DMA
queue (always full, because the audio task blocks on the write) + up to 1.45 ms render + about
0.5 ms DAC filter: about 9 ms typical and 10.5 ms worst case. Not measured.
While the synth plays, the phone is paused and BT audio is dropped, so the SBC decoder is idle.
CPU use was not measured; it needs a test with a scope or `micros()` around `synthRender()`.

## Open items in the code

- Battery percentage uses a generic Li-ion curve (`power.cpp`), marked ASSUMPTION. Replace with a
  measured curve of the chosen cell.
- Volume steps are not calibrated in dB SPL (HF-35). The boot cap (step 10) and warning (above 15)
  are assumptions until measured with an IEM on a coupler.
- The 20-hour cumulative listening re-warning (HF-33) is not implemented; the warning is asked
  again after every power-off.
- Buzzer duty (loudness) `BUZZER_DUTY` is a guess; tune by ear on the real part.
- Bluetooth stays on in SD and synth modes. Its idle current has not been measured.
