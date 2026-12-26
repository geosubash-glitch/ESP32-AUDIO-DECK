// FR4 Deck v2 - every GPIO in one place.
// Source: pcb-electrical pin map (coordination/BOARD.md, docs/10-pcb/electrical-design.md).
// Select the board profile below. FR4_BOARD_V1 lets the owner run v2 firmware on the
// existing perfboard build (old pins, SSD1306, active buzzer, no battery sense).
#pragma once

#define FR4_BOARD_V2 1        // custom PCB (default)
// #define FR4_BOARD_V1 1     // perfboard prototype from the v1 README

#if defined(FR4_BOARD_V1)
  #undef FR4_BOARD_V2
#endif

#if defined(FR4_BOARD_V2)
  // ---- I2S to PCM5102A (+ TPA6132A2 headphone amp) ----
  #define PIN_I2S_BCLK     26
  #define PIN_I2S_LRCK     25
  #define PIN_I2S_DOUT     22
  #define PIN_AUDIO_EN     12   // XSMT + amp enable. LOW = muted. Strap pin: never drive HIGH before boot (10k pull-down on board)

  // ---- OLED 1.3" SH1106, I2C 0x3C, 4.7k pull-ups on board ----
  #define DISPLAY_SH1106   1
  #define PIN_OLED_SDA     17
  #define PIN_OLED_SCL     21
  #define OLED_ADDR        0x3C

  // ---- microSD on VSPI, no card-detect pin ----
  #define PIN_SD_SCK       18
  #define PIN_SD_MISO      19
  #define PIN_SD_MOSI      23
  #define PIN_SD_CS        5

  // ---- 4x4 key matrix, diode per key (anode on row) ----
  // Columns are driven LOW one at a time (others high-Z). Rows have EXTERNAL 10k pull-ups.
  // 34/35/39 are input-only and have no internal pull-up; GPIO15 is a strap (pull-up = default, OK).
  #define KEY_COLS_PINS    {13, 14, 27, 32}
  #define KEY_ROWS_PINS    {34, 35, 39, 15}
  #define KEY_ROWS_INTERNAL_PULLUP 0

  // ---- Passive magnetic buzzer CMT-8504-100-SMT (rated 4 kHz) via 10R + NPN, LEDC tone ----
  #define PIN_BUZZER       2    // strap pin, has pull-down; LOW at boot
  #define BUZZER_PASSIVE   1
  #define BUZZER_FREQ_HZ   4000
  #define BUZZER_DUTY      256  // of 1023: loudness, pcb-electrical suggests 10-50 %. ASSUMPTION: tune by ear

  // ---- Power ----
  #define PIN_VBAT_SENSE   36   // ADC1_CH0, divider 470k/470k + 100 nF -> VBAT = 2 x Vadc
  #define VBAT_DIVIDER     2.0f
  #define PIN_CHG_N        33   // LOW = charging
  #define PIN_PGOOD_N      16   // LOW = USB power present
  #define PIN_JACK_DET     4    // HIGH = headphones inserted

#elif defined(FR4_BOARD_V1)
  #define PIN_I2S_BCLK     26
  #define PIN_I2S_LRCK     25
  #define PIN_I2S_DOUT     22
  #define PIN_AUDIO_EN     -1
  #define DISPLAY_SH1106   0    // 0.96" SSD1306
  #define PIN_OLED_SDA     17
  #define PIN_OLED_SCL     21
  #define OLED_ADDR        0x3C
  #define PIN_SD_SCK       18
  #define PIN_SD_MISO      34
  #define PIN_SD_MOSI      32
  #define PIN_SD_CS        5
  // v1 wiring: rows 13,12,14,27 / cols 33,16,23,19, no diodes, internal pull-ups on rows
  #define KEY_COLS_PINS    {33, 16, 23, 19}
  #define KEY_ROWS_PINS    {13, 12, 14, 27}
  #define KEY_ROWS_INTERNAL_PULLUP 1
  #define PIN_BUZZER       4
  #define BUZZER_PASSIVE   0    // 5 V active buzzer on a GPIO
  #define BUZZER_FREQ_HZ   0
  #define BUZZER_DUTY      0
  #define PIN_VBAT_SENSE   -1
  #define VBAT_DIVIDER     2.0f
  #define PIN_CHG_N        -1
  #define PIN_PGOOD_N      -1
  #define PIN_JACK_DET     -1
#endif

// Key legend per matrix position [row][col], identical on both boards.
#define KEY_LEGEND { {'1','2','3','A'}, {'4','5','6','B'}, {'7','8','9','C'}, {'*','0','#','D'} }
