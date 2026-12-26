// FR4 Deck v2 - battery, charger and headphone jack (HF-44, HF-53).
#pragma once
#include <Arduino.h>

struct PowerState {
  int16_t mv = -1;       // battery voltage, -1 = no sense pin
  int8_t pct = -1;
  bool low = false;      // below VBAT_WARN_MV (with hysteresis)
  bool empty = false;    // below VBAT_SHUTDOWN_MV
  bool usb = false;      // PGOOD_N low
  bool charging = false; // CHG_N low
  bool jackIn = true;    // true when no detect pin
};

void powerBegin();
// Samples at most every VBAT_SAMPLE_MS; returns true when something the UI shows changed.
bool powerUpdate(PowerState& s);
bool jackChanged(bool& inserted);   // debounced headphone jack edge
void powerDeepSleep();              // wakes when charging starts (CHG_N low)
