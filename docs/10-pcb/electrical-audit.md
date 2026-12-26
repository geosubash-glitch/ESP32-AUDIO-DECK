# FR4 Deck v1: electrical audit

Author: pcb-electrical. Date 2026-12-26. Scope: the current build (photos `docs/00-brief/turntable-*.jpg`,
`05-wiring.png`), `README.md` and `esp32_complete_player_final/esp32_complete_player_final.ino`.
Each item: evidence, why it matters (with source), fix in v2. Severity: H = can stop it working or
damage something, M = audible/usability problem or works by luck, L = hygiene.

Note on sources: ti.com and lcsc.com datasheet PDFs could not be fetched from this environment
(network policy). Values below come from Espressif documentation, the KiCad 7 symbol library pin
data, distributor listings found by search, and the datasheets named. Items marked "verify" must be
checked against the PDF before fabrication.

## Summary

| # | Issue | Sev | v2 fix |
|---|---|---|---|
| A1 | Keypad row on GPIO12 (MTDI flash-voltage strap) | H | GPIO12 becomes an output with a 10k pull-down (AUDIO_EN) |
| A2 | MT3608 boost switching noise feeds the DAC (README open problem) | M | No boost at all; linear rails, separate LDO for DAC and amp |
| A3 | TP4056 has no power path: load sits on the battery while charging | M | BQ24074 charger with dynamic power-path management |
| A4 | PCM5102A line output drives IEMs directly (min load 1 kOhm) | M | TPA6132A2 headphone amp after a -6 dB attenuator |
| A5 | PCM5102A XSMT hard-wired: pops on boot and on BT/SD switch | M | XSMT on GPIO12 (AUDIO_EN), low during boot and switching |
| A6 | 5 V rail exists only because modules have their own LDOs | M | No 5 V rail; all parts run from 3.3 V |
| A7 | Ground: hand-wired, shared returns of boost, buzzer, SD and audio | M | 4-layer board, solid GND plane, audio corner partition |
| A8 | Buzzer driven straight from a GPIO, 5 V part at 3.3 V, no flyback | M | NPN driver, flyback diode, passive magnetic transducer |
| A9 | No battery voltage sensing; no charge status to firmware | M | ADC1 divider on GPIO36, CHG and PGOOD to GPIOs |
| A10 | No input ESD/over-current protection on USB-C | M | USBLC6-2SC6 on D+/D-/VBUS, PTC fuse, charger OVP |
| A11 | No reverse-polarity protection on the battery lead | M | P-MOSFET (AO3401A) in battery path |
| A12 | SD on GPIO-matrix pins, MISO on input-only GPIO34, no pull-ups | L | VSPI native pins 18/19/23/5 with 10k pull-ups |
| A13 | GPIO5 SD CS is a strap | L | Kept, with the 10k pull-up that matches the strap default |
| A14 | I2C pull-ups only on the OLED module | L | 4.7k on board |
| A15 | Two USB ports (dev-board micro-USB for flashing, TP4056 USB-C for charging) | L | One USB-C: charging and CH340C programming with auto-reset |
| A16 | Docs disagree on DAC and its supply | L | One schematic is now the source of truth |
| A17 | Hand wiring, no strain relief | L | Single PCB, keyed connectors |

## Details

### A1 Keypad row on GPIO12 (MTDI) - H
Evidence: `byte rowPins[ROWS] = {13, 12, 14, 27};` (.ino line 84). ESP32 strapping pins are GPIO0, 2, 5,
12 (MTDI) and 15 (MTDO); MTDI selects the VDD_SDIO (flash) voltage at reset: low (default, internal
pull-down) = 3.3 V, high = 1.8 V (ESP32 datasheet, section "Strapping Pins",
https://www.espressif.com/sites/default/files/documentation/esp32_datasheet_en.pdf). The WROOM-32E flash
is 3.3 V, so a high level on GPIO12 at reset makes the flash run at 1.8 V and the module fails to boot.
The Keypad library enables pull-ups on the row pins only after boot, so the build works today, but any
key module with on-board pull-ups, a pressed key with the column pin pulled high, or leakage can stop
boot. Espressif also notes the eFuse option to fix VDD_SDIO at 3.3 V.
Fix: GPIO12 is an output (AUDIO_EN) with a 10k pull-down (R16) so it is guaranteed low at reset.
Optional belt-and-braces: burn the flash-voltage eFuse to 3.3 V (`espefuse.py set_flash_voltage 3.3V`,
irreversible, ESP-IDF espefuse docs). Every other strap in v2 is held at its default (table in
electrical-design.md section 4).

### A2 Boost converter noise into audio - M
Evidence: README "Power (Portable Mod): TP4056 + MT3608 boost (tuned to 5V)" and roadmap "Li-Po battery
without audio interference"; photo turntable-03 shows the MT3608 module wired next to the SD module.
The MT3608 is a 1.2 MHz boost regulator (MT3608 datasheet, Aerosemi; e.g.
https://www.olimex.com/Products/Breadboarding/BB-PWR-3608/resources/MT3608.pdf). At light load such
converters skip pulses, which moves ripple into the audio band; the DAC module's own LDO rejects
little at MHz, and the ripple also rides on shared ground wires (A7).
Fix: no switching regulator in v2. Battery (3.0-4.2 V) or charger output (4.4 V) feeds three LDOs:
AP2112K-3.3 for digital, LP5907-3.3 for the DAC, LP5907-3.3 for the headphone amp. LP5907 output noise
is specified as 6.5 uVrms (LP5907 datasheet https://www.ti.com/lit/ds/symlink/lp5907.pdf, verify).
Trade-off: the 3.3 V rail drops out below ~3.4 V battery; the last ~10% of Li-ion capacity is not usable
at full regulation (see electrical-design.md, Risks).

### A3 TP4056 without power path - M
Evidence: README, photo turntable-03 (TP4056 USB-C module), toggle switch in series with the load.
The TP4056 is a linear CC/CV charger with a single BAT pin; a load connected to BAT while charging
draws part of the charge current, so the charger cannot see the termination current (C/10) and keeps
charging, and the charge timer/termination logic is defeated (TP4056 datasheet, NanJing Top Power;
the general issue is described in Microchip AN1149 "Designing A Li-Ion Battery Charger and Load Sharing
System", https://ww1.microchip.com/downloads/en/AppNotes/01149c.pdf). Whether the blue module includes
DW01A+FS8205A protection cannot be confirmed from the photo.
Fix: BQ24074 (TI) charger with dynamic power-path management: OUT is regulated to 4.4 V from USB and
supplies the system while BAT charges independently; with no USB, an internal FET connects BAT to OUT.
Input OVP 10.5 V, safety timer, thermal regulation, NTC input (BQ2407x datasheet SLUS810,
https://www.ti.com/lit/ds/symlink/bq24074.pdf, device comparison table). Battery over-discharge and
short protection stays with the pack's own protection PCB (v2 requires a protected pack), plus the
firmware cut-off at 3.30 V.

### A4 Headphones on a line output - M
Evidence: README "drive high-sensitivity gear like my IEMs"; the purple PCM5102A module goes straight to
its jack. PCM5102A outputs 2.1 Vrms line level designed for loads of 1 kOhm or more (PCM5102A datasheet
SLAS859, https://www.ti.com/lit/ds/symlink/pcm5102a.pdf, "line output", verify). 16-32 Ohm IEMs are far
below that, so distortion rises and the level at full scale is far above safe listening for sensitive
IEMs.
Fix: TPA6132A2 DirectPath headphone amplifier (ground-referenced outputs, no output caps) fed through a
1k/1k divider (-6 dB, 2 kOhm load on the DAC, RC with 2.2 nF ~145 kHz). Amp gain set to the lowest
step, -6 dB (G0 = G1 = low; TPA6132A2 datasheet SLOS597 electrical characteristics). Full scale at the
jack is then about 0.53 Vrms (2.1 x 0.5 x 0.5), 17 mW into 16 Ohm. Volume stays digital (firmware),
capped per hf-research HF items.

### A5 DAC soft-mute not used - M
Evidence: README "Tie SCK to GND if using PCM5102A"; the firmware calls `i2s.end()` and `i2s.begin()`
when switching BT/SD (.ino ~lines 450-500) with the DAC unmuted. PCM5102A XSMT is the soft-mute input
(low = mute with ramp) (datasheet pin functions).
Fix: XSMT and the amp EN on GPIO12 (AUDIO_EN), held low by R16 at boot. Firmware sequence: start I2S
clocks, wait 10 ms, AUDIO_EN high; before stopping I2S, low, wait 20 ms. FLT, DEMP, FMT, SCK tied to GND
(normal-latency filter, de-emphasis off, I2S format, PLL from BCK).

### A6 5 V rail not needed - M
Evidence: README "VIN / GND 5V" for the DAC module; .ino header "SD Card Module VCC 5V"; "5 V active
buzzer"; MT3608 tuned to 5 V. The 5 V only feeds module LDOs (DAC module, SD module with LDO and 74xx
level shifter) and the ESP32 dev board's LDO.
Fix: every v2 part runs from 3.3 V: ESP32 (3.0-3.6 V), PCM5102A AVDD/CPVDD 3.3 V and DVDD 1.8-3.3 V,
microSD is a 2.7-3.6 V device (SD Physical Layer Simplified Spec, https://www.sdcard.org/downloads/pls/),
SH1106 module (3.3 V input with on-module regulator, ASSUMPTION per typical module), TPA6132A2 VDD
2.3-5.5 V. Removing 3.7 -> 5 -> 3.3 V conversion removes the boost loss and its noise.

### A7 Ground strategy - M
Evidence: two stacked perfboards, stranded jumpers (photos). The boost converter's pulsed input current,
the buzzer, SD card write bursts and the ESP32 RF bursts all return through the same thin wires that the
DAC's analog ground uses.
Fix: 4-layer board, layer 2 one continuous GND plane, no split (a split plane forces return currents
around the gap; TI "PCM51xx layout" guidance and TI SLOA089 recommend one ground with partitioned
placement). Placement partition: DAC + amp + jack in one corner, digital and USB away from it; I2S series
resistors at the source. Full rules sent to pcb-layout (docs/10-pcb/layout-rules.md).

### A8 Buzzer from a GPIO - M
Evidence: `#define BUZZER_PIN 4`, `digitalWrite(BUZZER_PIN, HIGH)` with a "5 V active buzzer" wired
GPIO to GND (README section 5). ESP32 GPIO drive is set by drive strength, default ~20 mA, absolute
maximum per pin 40 mA (ESP32 datasheet, DC characteristics). A 5 V buzzer at 3.3 V is under-driven
(quiet, unreliable start), and a magnetic buzzer coil has no flyback path.
Fix: NPN (MMBT3904) low-side driver from GPIO2 via 1k, BAT54WS flyback diode, 10 Ohm series resistor to
set level, passive magnetic transducer CMT-8504-100-SMT (externally driven, 5 V rated, 150 mA, 4 kHz;
DigiKey listing) driven with LEDC PWM. GPIO2 is a strap that must be low or floating for download mode;
R17 keeps it low.

### A9 No battery or charge status - M
Evidence: no ADC read in the .ino; no charger status wiring. The device dies without warning.
Fix: VBAT through 470k/470k (ratio 0.5) with 100 nF to GPIO36 (ADC1_CH0). ADC1 because ADC2 cannot be
used while Wi-Fi/Bluetooth radio is active (ESP-IDF ADC docs,
https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/adc_oneshot.html).
CHG_N (via BAT54WS so the LED cannot back-feed a dead 3V3 rail) to GPIO33, PGOOD_N to GPIO16.

### A10 USB input protection - M
Evidence: TP4056 module USB-C straight to the charger; no TVS, no fuse visible.
Fix: USBLC6-2SC6 on D+/D- with its VBUS rail clamp (ST datasheet https://www.st.com/resource/en/datasheet/usblc6-2.pdf),
1.1 A hold PTC in VBUS, charger input OVP (BQ24074 10.5 V) and 28 V input tolerance (verify
abs max in SLUS810). CC1/CC2 each 5.1 k to GND (Rd) so USB-C sources enable VBUS (USB Type-C
Specification Release 2.x, section 4.5.1.3).

### A11 Battery reverse polarity - M
Evidence: battery on hand-soldered leads; JST-PH pack wiring is not standardised between vendors.
Fix: AO3401A P-MOSFET in the + lead, gate to GND through 10k: correct polarity turns it on (body diode
then channel, so charging current can flow back), reversed polarity leaves it off and the body diode
blocks. Silkscreen "+" at J4 pin 1.

### A12 SD bus - L
Evidence: `SPI.begin(SD_SCK=18, SD_MISO=34, SD_MOSI=32, SD_CS=5)`. GPIO34-39 are input-only with no
internal pull-up/down (ESP-IDF GPIO docs, https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/gpio.html).
Fine for MISO direction, but non-native pins route through the GPIO matrix (lower max SPI clock), and the
SD spec expects pull-ups on CMD/DAT lines.
Fix: VSPI native pins (SCK 18, MISO 19, MOSI 23, CS 5), 10k pull-ups on CS, MOSI (CMD), MISO (DAT0), DAT1,
DAT2; 33 Ohm series on SCK at the ESP32. The v1 reason for moving MISO/MOSI (keypad on 19/23) is gone
because the keypad moved.

### A13 GPIO5 CS strap - L
GPIO5 is a strap (SDIO slave timing, default pull-up). A CS line with a pull-up matches the default, so it
is safe; kept with R23.

### A14 I2C pull-ups - L
Pull-ups existed only on the OLED module. v2 adds 4.7k on SDA/SCL (UM10204 rise-time limits at 400 kHz,
https://www.nxp.com/docs/en/user-guide/UM10204.pdf). With a module that also has 4.7k the parallel 2.35k
still sinks under 1.5 mA at 3.3 V, inside the 3 mA I2C limit.

### A15 Programming - L
The dev board's USB-UART disappears with the custom PCB. v2: CH340C (internal oscillator) at 3.3 V on
UART0, with the two-transistor DTR/RTS circuit to EN and GPIO0 (same scheme as Espressif DevKitC), so
Arduino "Upload" works over the same USB-C that charges.

### A16 Documentation conflicts - L
.ino header lists a UDA1334A at 3.3 V; README and photos show a PCM5102A module on 5 V. v2 uses the
PCM5102A IC and the KiCad schematic is the reference.

### A17 Wiring and mechanics - L
Stranded jumpers between two boards with no strain relief. v2 replaces everything with one 4-layer PCB;
the only cable is the battery on a keyed JST-PH.

## Items checked and found fine
- GPIO4 is not a strap; GPIO0/2/15 are unused by v1 firmware (dev board handles them).
- Keypad scanning vs straps: only A1 matters (GPIO12). GPIO13/14/27 rows are not straps.
- A2DP on the new MCU: ESP32 (classic) is required. ESP32-S3 and ESP32-C3 support Bluetooth LE only
  (no BR/EDR), and A2DP is a BR/EDR profile (ESP32-S3 datasheet "Bluetooth LE 5",
  https://www.espressif.com/sites/default/files/documentation/esp32-s3_datasheet_en.pdf; ESP32-C3
  datasheet likewise). v2 keeps ESP32-WROOM-32E.
