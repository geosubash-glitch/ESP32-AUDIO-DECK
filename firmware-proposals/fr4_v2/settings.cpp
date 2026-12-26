#include "settings.h"
#include "config_ux.h"
#include <Preferences.h>

Settings gSet;
static Preferences sPrefs;
static bool sDirty = false;
static uint32_t sDirtyAt = 0;

const char* const kDimLabels[] = {"10s", "20s", "60s", "Never"};
const char* const kOffLabels[] = {"30s", "60s", "5min", "Never"};
const char* const kBrightLabels[] = {"Night", "Mid", "High"};
static const uint32_t kDimMs[] = {10000, 20000, 60000, 0};
static const uint32_t kOffMs[] = {30000, 60000, 300000, 0};

void settingsLoad() {
  sPrefs.begin("fr4", true);
  if (sPrefs.getBytesLength("s") == sizeof(Settings)) sPrefs.getBytes("s", &gSet, sizeof(Settings));
  sPrefs.end();
  if (gSet.volMax != 20 && gSet.volMax != 17 && gSet.volMax != 14) gSet.volMax = 20;
  if (gSet.volume > gSet.volMax) gSet.volume = gSet.volMax;
  if (gSet.brightness > 2) gSet.brightness = 1;
  if (gSet.dimIdx > 3) gSet.dimIdx = 1;
  if (gSet.offIdx > 3) gSet.offIdx = 1;
  if (gSet.octave < SYNTH_OCT_MIN || gSet.octave > SYNTH_OCT_MAX) gSet.octave = SYNTH_OCT_DEFAULT;
  if (gSet.wave >= (uint8_t)Wave::Count) gSet.wave = 1;
  if (gSet.lastSource > 1) gSet.lastSource = 0;
}

void settingsSaveNow() {
  sPrefs.begin("fr4", false);
  sPrefs.putBytes("s", &gSet, sizeof(Settings));
  sPrefs.end();
  sDirty = false;
}

void settingsTouch() { sDirty = true; sDirtyAt = millis(); }

void settingsService() {
  if (sDirty && millis() - sDirtyAt > 2000) settingsSaveNow();
}

uint32_t settingsDimMs() { return kDimMs[gSet.dimIdx]; }
uint32_t settingsOffMs() { return kOffMs[gSet.offIdx]; }
