// FR4 Deck v2 - non-blocking buzzer (HF-21, HF-22). Patterns run on an esp_timer,
// so a click never stalls audio or the UI.
#pragma once
#include <Arduino.h>

enum class Beep : uint8_t {
  Tick,      // key accepted (18 ms)
  Double,    // long-press threshold reached
  Mode,      // mode / source change (100 ms)
  Refuse,    // not allowed / error (low, long)
  Warn,      // battery low, loud volume
  Boot
};

void buzzerBegin();
void buzzerPlay(Beep b);          // replaces any pattern already playing
void buzzerSetEnabled(bool on);   // "Key clicks" setting. Off = silent except Warn (battery, loud volume)
void buzzerSetSuppressed(bool s); // true in synth mode (HF-23)
