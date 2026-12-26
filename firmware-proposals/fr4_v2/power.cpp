#include "power.h"
#include "config_pins.h"
#include "config_ux.h"
#include <esp_sleep.h>

static uint32_t sLastSample = 0;
static int32_t sAvg = -1;
static bool sJack = true, sJackRaw = true;
static uint32_t sJackSince = 0;

// ASSUMPTION: generic Li-ion open-circuit-ish curve at light load; replace with a measured
// discharge curve of the chosen cell (pcb-electrical) before release.
static int8_t pctFromMv(int mv) {
  static const int16_t mvT[] = {3300, 3450, 3500, 3600, 3700, 3800, 3900, 4000, 4100, 4200};
  static const int8_t pT[]   = {   0,    5,   10,   20,   35,   50,   65,   80,   90,  100};
  if (mv <= mvT[0]) return 0;
  for (int i = 1; i < 10; i++)
    if (mv <= mvT[i]) return pT[i - 1] + (pT[i] - pT[i - 1]) * (mv - mvT[i - 1]) / (mvT[i] - mvT[i - 1]);
  return 100;
}

void powerBegin() {
#if PIN_VBAT_SENSE >= 0
  analogSetPinAttenuation(PIN_VBAT_SENSE, ADC_11db);
#endif
#if PIN_CHG_N >= 0
  pinMode(PIN_CHG_N, INPUT);      // external 10k pull-up
#endif
#if PIN_PGOOD_N >= 0
  pinMode(PIN_PGOOD_N, INPUT);
#endif
#if PIN_JACK_DET >= 0
  pinMode(PIN_JACK_DET, INPUT);   // external 100k pull-up
  sJack = sJackRaw = digitalRead(PIN_JACK_DET) == HIGH;
#endif
}

bool powerUpdate(PowerState& s) {
  uint32_t now = millis();
  if (now - sLastSample < VBAT_SAMPLE_MS && sAvg >= 0) return false;
  sLastSample = now;
  PowerState old = s;
#if PIN_PGOOD_N >= 0
  s.usb = digitalRead(PIN_PGOOD_N) == LOW;
#endif
#if PIN_CHG_N >= 0
  s.charging = digitalRead(PIN_CHG_N) == LOW;
#endif
#if PIN_VBAT_SENSE >= 0
  uint32_t acc = 0;
  for (int i = 0; i < 16; i++) acc += analogReadMilliVolts(PIN_VBAT_SENSE);
  int32_t mv = (int32_t)(acc / 16 * VBAT_DIVIDER);
  sAvg = sAvg < 0 ? mv : (sAvg * 3 + mv) / 4;        // light smoothing against load steps
  s.mv = sAvg;
  s.pct = pctFromMv(sAvg);
  if (s.usb) { s.low = false; s.empty = false; }
  else {
    if (!s.low && sAvg < VBAT_WARN_MV) s.low = true;
    else if (s.low && sAvg > VBAT_WARN_MV + VBAT_HYST_MV) s.low = false;
    s.empty = sAvg < VBAT_SHUTDOWN_MV;
  }
#else
  sAvg = 0;
#endif
  return old.pct != s.pct || old.low != s.low || old.empty != s.empty || old.usb != s.usb || old.charging != s.charging;
}

bool jackChanged(bool& inserted) {
#if PIN_JACK_DET >= 0
  bool raw = digitalRead(PIN_JACK_DET) == HIGH;
  uint32_t now = millis();
  if (raw != sJackRaw) { sJackRaw = raw; sJackSince = now; }
  if (raw != sJack && now - sJackSince > 150) { sJack = raw; inserted = raw; return true; }
#else
  (void)inserted;
#endif
  return false;
}

void powerDeepSleep() {
#if PIN_CHG_N >= 0
  esp_sleep_enable_ext0_wakeup((gpio_num_t)PIN_CHG_N, 0);
#endif
  esp_deep_sleep_start();
}
