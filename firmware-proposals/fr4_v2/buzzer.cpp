#include "buzzer.h"
#include "config_pins.h"
#include "config_ux.h"
#include <esp_timer.h>

struct Step { uint16_t hz; uint16_t ms; };   // hz 0 = silence

static const Step kTick[]   = {{BUZZER_FREQ_HZ, TICK_MS}, {0, 0}};
static const Step kDouble[] = {{BUZZER_FREQ_HZ, TICK_MS}, {0, 40}, {BUZZER_FREQ_HZ, TICK_MS}, {0, 0}};
static const Step kMode[]   = {{BUZZER_FREQ_HZ, 100}, {0, 0}};
static const Step kRefuse[] = {{BUZZER_FREQ_HZ / 2, 160}, {0, 0}};
static const Step kWarn[]   = {{BUZZER_FREQ_HZ * 3 / 4, 80}, {0, 60}, {BUZZER_FREQ_HZ * 3 / 4, 80}, {0, 0}};
static const Step kBoot[]   = {{BUZZER_FREQ_HZ * 3 / 4, 40}, {0, 30}, {BUZZER_FREQ_HZ, 60}, {0, 0}};

static esp_timer_handle_t sTimer;
static const Step* volatile sPat = nullptr;
static volatile uint8_t sIdx = 0;
static bool sEnabled = true, sSuppressed = false;

static void out(uint16_t hz) {
#if BUZZER_PASSIVE
  if (hz) { ledcWriteTone(PIN_BUZZER, hz); ledcWrite(PIN_BUZZER, BUZZER_DUTY); }
  else ledcWrite(PIN_BUZZER, 0);
#else
  digitalWrite(PIN_BUZZER, hz ? HIGH : LOW);   // active buzzer: fixed pitch
#endif
}

static void step(void*) {
  const Step* p = sPat;
  if (!p) { out(0); return; }
  const Step& s = p[sIdx];
  if (s.ms == 0) { out(0); sPat = nullptr; return; }
  out(s.hz);
  sIdx = sIdx + 1;
  esp_timer_start_once(sTimer, (uint64_t)s.ms * 1000);
}

void buzzerBegin() {
#if BUZZER_PASSIVE
  ledcAttach(PIN_BUZZER, BUZZER_FREQ_HZ, 10);
  ledcWrite(PIN_BUZZER, 0);
#else
  pinMode(PIN_BUZZER, OUTPUT);
  digitalWrite(PIN_BUZZER, LOW);
#endif
  esp_timer_create_args_t a = {};
  a.callback = step;
  a.name = "buzz";
  esp_timer_create(&a, &sTimer);
}

void buzzerPlay(Beep b) {
  if (sSuppressed) return;
  if (!sEnabled && b != Beep::Warn) return;
  const Step* p = kTick;
  switch (b) {
    case Beep::Tick: p = kTick; break;
    case Beep::Double: p = kDouble; break;
    case Beep::Mode: p = kMode; break;
    case Beep::Refuse: p = kRefuse; break;
    case Beep::Warn: p = kWarn; break;
    case Beep::Boot: p = kBoot; break;
  }
  esp_timer_stop(sTimer);
  sPat = p;
  sIdx = 0;
  step(nullptr);
}

void buzzerSetEnabled(bool on) { sEnabled = on; }
void buzzerSetSuppressed(bool s) { sSuppressed = s; if (s) { esp_timer_stop(sTimer); sPat = nullptr; out(0); } }
