// FR4 Deck v2 - persisted settings (NVS via Preferences), saved 2 s after the last change.
#pragma once
#include <Arduino.h>
#include "ui_model.h"

struct Settings {
  uint8_t volume = 8;
  uint8_t volMax = 20;          // "Volume limit": 20 / 17 / 14
  bool clicks = true;
  uint8_t brightness = 1;       // 0 low (night), 1 mid (default, HF-17), 2 high
  uint8_t dimIdx = 1;           // 10 s, 20 s, 60 s, never
  uint8_t offIdx = 1;           // 30 s, 60 s, 5 min, never
  bool layoutPhone = false;     // synth note layout (HF-48)
  uint8_t octave = 4;
  uint8_t wave = 1;             // Wave::Square
  uint8_t lastSource = 0;       // Bluetooth or SD; never boots into synth
};

extern Settings gSet;
void settingsLoad();
void settingsTouch();           // mark dirty
void settingsService();         // call from loop
void settingsSaveNow();

uint32_t settingsDimMs();
uint32_t settingsOffMs();
extern const char* const kDimLabels[];
extern const char* const kOffLabels[];
extern const char* const kBrightLabels[];
