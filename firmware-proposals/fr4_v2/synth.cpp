#include "synth.h"
#include "config_ux.h"
#include <Arduino.h>
#include <math.h>

static portMUX_TYPE sMux = portMUX_INITIALIZER_UNLOCKED;

// note stack for last-note priority
static uint8_t sStack[12];
static uint8_t sStackKey[12];
static uint8_t sDepth = 0;

static volatile uint8_t sOct = SYNTH_OCT_DEFAULT;
static volatile Wave sWave = Wave::Square;
static volatile int8_t sTarget = -1;      // semitone requested by keys
static volatile int8_t sTargetKey = -1;

// render state (audio task only)
static float sPhase = 0.f;                 // 0..1
static float sInc = 0.f;
static float sEnv = 0.f;
static float sSine[257];
static bool sInit = false;

static const float kAttack = 1.0f / (SYNTH_ATTACK_MS * SYNTH_SAMPLE_RATE / 1000.0f);
static const float kRelease = 1.0f / (SYNTH_RELEASE_MS * SYNTH_SAMPLE_RATE / 1000.0f);

static void initTables() {
  for (int i = 0; i <= 256; i++) sSine[i] = sinf(2.0f * (float)M_PI * i / 256.0f);
  sInit = true;
}

void synthReset() {
  portENTER_CRITICAL(&sMux);
  sDepth = 0; sTarget = -1; sTargetKey = -1;
  portEXIT_CRITICAL(&sMux);
  sEnv = 0.f;
}

void synthNoteOn(uint8_t semi, uint8_t key) {
  portENTER_CRITICAL(&sMux);
  // remove if already in stack, then push on top
  uint8_t j = 0;
  for (uint8_t i = 0; i < sDepth; i++) if (sStack[i] != semi) { sStack[j] = sStack[i]; sStackKey[j] = sStackKey[i]; j++; }
  sDepth = j;
  if (sDepth < 12) { sStack[sDepth] = semi; sStackKey[sDepth] = key; sDepth++; }
  sTarget = semi; sTargetKey = key;
  portEXIT_CRITICAL(&sMux);
}

void synthNoteOff(uint8_t semi) {
  portENTER_CRITICAL(&sMux);
  uint8_t j = 0;
  for (uint8_t i = 0; i < sDepth; i++) if (sStack[i] != semi) { sStack[j] = sStack[i]; sStackKey[j] = sStackKey[i]; j++; }
  sDepth = j;
  if (sDepth) { sTarget = sStack[sDepth - 1]; sTargetKey = sStackKey[sDepth - 1]; }
  else { sTarget = -1; sTargetKey = -1; }
  portEXIT_CRITICAL(&sMux);
}

void synthAllOff() { synthReset(); }
void synthSetOctave(uint8_t o) { sOct = o; }
void synthSetWave(Wave w) { sWave = w; }
int8_t synthSounding() { return sTarget; }
int8_t synthKeyIndex() { return sTargetKey; }

int8_t synthSemitoneForKey(uint8_t index, bool phone) {
  uint8_t r = index / 4, c = index % 4;
  if (c == 3) return -1;                       // A-D column is not a note
  return phone ? (int8_t)(r * 3 + c)           // 1 2 3 = C C# D ... * 0 # = A A# B (owner proposal)
               : (int8_t)((3 - r) * 3 + c);    // * 0 # = C C# D ... 1 2 3 = A A# B (HF-48 default)
}

// PolyBLEP residual for band-limited saw / square
static inline float blep(float t, float dt) {
  if (t < dt) { t /= dt; return t + t - t * t - 1.f; }
  if (t > 1.f - dt) { t = (t - 1.f) / dt; return t * t + t + t + 1.f; }
  return 0.f;
}

void synthRender(int16_t* out, int n) {
  if (!sInit) initTables();
  int8_t target = sTarget;
  float level;
  Wave w = sWave;
  switch (w) {                                // rough loudness match, peak <= -6 dBFS
    case Wave::Sine: level = 0.50f; break;
    case Wave::Triangle: level = 0.50f; break;
    case Wave::Saw: level = 0.32f; break;
    default: level = 0.25f; break;
  }
  if (target >= 0) {
    int midi = 12 * (sOct + 1) + target;      // C4 = 60
    float f = 440.0f * powf(2.0f, (midi - 69) / 12.0f);
    sInc = f / SYNTH_SAMPLE_RATE;
  }
  for (int i = 0; i < n; i++) {
    if (target >= 0) { sEnv += kAttack; if (sEnv > 1.f) sEnv = 1.f; }
    else { sEnv -= kRelease; if (sEnv < 0.f) sEnv = 0.f; }
    float p = sPhase, dt = sInc, v;
    switch (w) {
      case Wave::Sine: { float x = p * 256.f; int k = (int)x; float fr = x - k; v = sSine[k] + (sSine[k + 1] - sSine[k]) * fr; break; }
      case Wave::Saw: v = 2.f * p - 1.f - blep(p, dt); break;
      case Wave::Triangle: v = p < 0.5f ? 4.f * p - 1.f : 3.f - 4.f * p; break;
      default: { v = p < 0.5f ? 1.f : -1.f; v += blep(p, dt); float q = p + 0.5f; if (q >= 1.f) q -= 1.f; v -= blep(q, dt); break; }
    }
    sPhase += dt; if (sPhase >= 1.f) sPhase -= 1.f;
    int16_t s = (int16_t)(v * sEnv * level * 32767.f);
    out[2 * i] = s;
    out[2 * i + 1] = s;
  }
}
