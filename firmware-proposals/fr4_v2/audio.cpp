#include "audio.h"
#include "config_pins.h"
#include "config_ux.h"
#include "synth.h"
#include "AudioTools.h"
#include "BluetoothA2DPSink.h"
#include <SD.h>
#include <SPI.h>
#include <vector>
#include <algorithm>

using namespace audio_tools;

// ------------------------------------------------------------------ shared output
static I2SStream sI2S;
static SemaphoreHandle_t sI2SLock;
static volatile Source sActive = Source::Bluetooth;
static volatile bool sSwitching = false;
static QueueHandle_t sEvents;

static volatile int32_t sGain = 0;          // Q16, applied now
static volatile int32_t sGainTarget = 0;    // Q16
static volatile int32_t sGainStep = 1;      // Q16 per frame
static volatile int32_t sVolGain = 0;       // Q16, the user's volume; fades and pauses never change it
static volatile bool sFadeToPause = false;  // SD: fading out, then pause
static int32_t sStepGain[VOL_STEPS + 1];    // Q16 per volume step
static volatile uint16_t sPeakL = 0, sPeakR = 0;
static uint32_t sRate = 44100;

static void postEvent(AudioEvType t, int a = 0) {
  AudioEvent e{t, a};
  xQueueSend(sEvents, &e, 0);
}

static void audioEnable(bool on) {
#if PIN_AUDIO_EN >= 0
  digitalWrite(PIN_AUDIO_EN, on ? HIGH : LOW);
#else
  (void)on;
#endif
}

static void setRamp(int32_t target, uint32_t ms) {
  int32_t frames = (int32_t)((uint64_t)ms * sRate / 1000);
  if (frames < 1) frames = 1;
  int32_t diff = abs(target - (int32_t)sGain);
  int32_t st = diff / frames;
  sGainStep = st < 1 ? 1 : st;
  sGainTarget = target;
}

// One port per source. Only the active one reaches the I2S driver.
class SourcePort : public AudioOutput {
 public:
  explicit SourcePort(Source s) : src(s) { info.sample_rate = 44100; info.channels = 2; info.bits_per_sample = 16; }
  bool begin() override { is_active = true; return true; }
  void end() override {}
  void setAudioInfo(AudioInfo i) override {
    info = i;
    if (sActive == src && !sSwitching && i.sample_rate != (int)sRate) pendingRate = i.sample_rate;
  }
  AudioInfo audioInfo() override { return info; }
  size_t write(const uint8_t* data, size_t len) override;
  Source src;
  AudioInfo info;
  volatile int pendingRate = 0;
};

static SourcePort btPort(Source::Bluetooth), sdPort(Source::SdCard), synPort(Source::Synth);
static BluetoothA2DPSink a2dp(btPort);
static A2DPNoVolumeControl sNoVol;          // volume is applied once, in SourcePort (HF-30)

static void i2sConfigure(uint32_t rate, Source s) {
  auto cfg = sI2S.defaultConfig(TX_MODE);
  cfg.pin_bck = PIN_I2S_BCLK;
  cfg.pin_ws = PIN_I2S_LRCK;
  cfg.pin_data = PIN_I2S_DOUT;
  cfg.sample_rate = rate;
  cfg.channels = 2;
  cfg.bits_per_sample = 16;
  cfg.i2s_format = I2S_STD_FORMAT;
  cfg.use_apll = false;
  cfg.auto_clear = true;                   // silence instead of repeating the last buffer
  if (s == Source::Synth) { cfg.buffer_count = SYNTH_DMA_COUNT; cfg.buffer_size = SYNTH_DMA_FRAMES; }
  else { cfg.buffer_count = PLAYER_DMA_COUNT; cfg.buffer_size = PLAYER_DMA_FRAMES; }
  sI2S.end();
  sI2S.begin(cfg);
  sRate = rate;
}

size_t SourcePort::write(const uint8_t* data, size_t len) {
  if (sActive != src || sSwitching) return len;          // gated: drop
  if (pendingRate) {                                     // sample rate change from this source
    xSemaphoreTake(sI2SLock, portMAX_DELAY);
    i2sConfigure(pendingRate, src);
    pendingRate = 0;
    xSemaphoreGive(sI2SLock);
  }
  const int ch = info.channels == 1 ? 1 : 2;
  const int16_t* in = (const int16_t*)data;
  size_t frames = len / (2 * ch);
  int16_t buf[2 * 128];
  uint16_t pl = sPeakL, pr = sPeakR;
  size_t done = 0;
  xSemaphoreTake(sI2SLock, portMAX_DELAY);
  while (done < frames) {
    size_t n = std::min((size_t)128, frames - done);
    for (size_t i = 0; i < n; i++) {
      int32_t l = in[(done + i) * ch];
      int32_t r = ch == 2 ? in[(done + i) * 2 + 1] : l;
      uint16_t al = (uint16_t)abs(l), ar = (uint16_t)abs(r);
      if (al > pl) pl = al;
      if (ar > pr) pr = ar;
      int32_t g = sGain, t = sGainTarget;
      if (g != t) { g = g < t ? std::min(g + (int32_t)sGainStep, t) : std::max(g - (int32_t)sGainStep, t); sGain = g; }
      buf[2 * i] = (int16_t)((l * g) >> 16);
      buf[2 * i + 1] = (int16_t)((r * g) >> 16);
    }
    sI2S.write((const uint8_t*)buf, n * 4);
    done += n;
  }
  xSemaphoreGive(sI2SLock);
  sPeakL = pl; sPeakR = pr;
  return len;
}

void audioTakePeaks(uint8_t& l, uint8_t& r) {
  uint16_t a = sPeakL, b = sPeakR;
  sPeakL = 0; sPeakR = 0;
  l = a >> 7; r = b >> 7;
}

void audioSetVolume(uint8_t step, bool muted) {
  if (step > VOL_STEPS) step = VOL_STEPS;
  sVolGain = muted ? 0 : sStepGain[step];
  if (!sFadeToPause) setRamp(sVolGain, 60);   // a volume press must not cancel a pause fade
}

void audioRampFromMute() {
  sGain = 0;
  setRamp(sVolGain, VOL_RAMP_MS);
}

void audioMuteHard() { sGain = 0; sGainTarget = 0; audioEnable(false); }

uint8_t avrcFromStep(uint8_t s) { return (uint8_t)((s * 127 + VOL_STEPS / 2) / VOL_STEPS); }
uint8_t stepFromAvrc(int v) { if (v < 0) v = 0; if (v > 127) v = 127; return (uint8_t)((v * VOL_STEPS + 63) / 127); }

// ------------------------------------------------------------------ Bluetooth
static portMUX_TYPE sMetaMux = portMUX_INITIALIZER_UNLOCKED;
static char sBtTitle[64] = "", sBtArtist[40] = "";
static volatile BtLink sBtLink = BtLink::Waiting;
static volatile PlayState sBtPlay = PlayState::Stopped;
static volatile int sLastSentAvrc = -1;

static void onMeta(uint8_t id, const uint8_t* text) {
  portENTER_CRITICAL(&sMetaMux);
  if (id == ESP_AVRC_MD_ATTR_TITLE) strlcpy(sBtTitle, (const char*)text, sizeof sBtTitle);
  else if (id == ESP_AVRC_MD_ATTR_ARTIST) strlcpy(sBtArtist, (const char*)text, sizeof sBtArtist);
  portEXIT_CRITICAL(&sMetaMux);
  postEvent(AudioEvType::BtMetaChanged);
}

static void onAudioState(esp_a2d_audio_state_t st, void*) {
  PlayState p = st == ESP_A2D_AUDIO_STATE_STARTED ? PlayState::Playing : PlayState::Paused;
  sBtPlay = p;
  postEvent(AudioEvType::BtPlayChanged, (int)p);
  if (p == PlayState::Playing && sActive != Source::Bluetooth) postEvent(AudioEvType::BtStartedInactive);
}

static void onConnection(esp_a2d_connection_state_t st, void*) {
  BtLink l = st == ESP_A2D_CONNECTION_STATE_CONNECTED ? BtLink::Connected : BtLink::Waiting;
  if (l != sBtLink) {
    sBtLink = l;
    if (l != BtLink::Connected) {
      sBtPlay = PlayState::Stopped;
      portENTER_CRITICAL(&sMetaMux);
      sBtTitle[0] = sBtArtist[0] = 0;
      portEXIT_CRITICAL(&sMetaMux);
    }
    postEvent(AudioEvType::BtLinkChanged, (int)l);
  }
}

static void onRemoteVolume(int v) {
  if (v == sLastSentAvrc) return;          // echo of our own change
  postEvent(AudioEvType::BtRemoteVolume, v);
}

BtLink btLink() { return sBtLink; }
PlayState btPlay() { return sBtPlay; }
void btCopyMeta(char* t, size_t tn, char* a, size_t an) {
  portENTER_CRITICAL(&sMetaMux);
  strlcpy(t, sBtTitle, tn);
  strlcpy(a, sBtArtist, an);
  portEXIT_CRITICAL(&sMetaMux);
}
void btPlayPause() { if (sBtPlay == PlayState::Playing) a2dp.pause(); else a2dp.play(); }
void btPause() { if (sBtPlay == PlayState::Playing) a2dp.pause(); }
void btNext() { a2dp.next(); }
void btPrev() { a2dp.previous(); }
void btDisconnect() { a2dp.disconnect(); }
void btReconnect() { a2dp.reconnect(); }
void btSendVolume(uint8_t v) { sLastSentAvrc = v; a2dp.set_volume(v); }

// ------------------------------------------------------------------ SD card
enum class SdCmd : uint8_t { Enter, PlayPause, Pause, Next, Prev, Seek };
struct SdMsg { SdCmd cmd; int32_t arg; };
static QueueHandle_t sSdQueue;

static std::vector<String> sTracks;
static volatile SdStatus sSdStatus = SdStatus::Unknown;
static File sFile;
static volatile int sIndex = -1;
static volatile uint32_t sDataPos = 0, sDataLen = 0, sByteRate = 1;
static uint32_t sDataStart = 0;
static uint16_t sBlockAlign = 4;
static volatile PlayState sSdPlay = PlayState::Stopped;
static portMUX_TYPE sSdMux = portMUX_INITIALIZER_UNLOCKED;
static char sSdTitle[64] = "";

static bool isWav(const String& path) {
  String l = path; l.toLowerCase();
  int slash = l.lastIndexOf('/');
  return l.endsWith(".wav") && l.charAt(slash + 1) != '.';   // skip macOS "._" files
}

static void scanDir(const char* path, int depth) {
  File d = SD.open(path);
  if (!d || !d.isDirectory()) return;
  for (File f = d.openNextFile(); f && sTracks.size() < 255; f = d.openNextFile()) {
    String full = String(path);
    if (!full.endsWith("/")) full += "/";
    full += f.name();
    if (f.isDirectory()) { if (depth < 1 && f.name()[0] != '.') scanDir(full.c_str(), depth + 1); }
    else if (isWav(full)) sTracks.push_back(full);
    f.close();
  }
  d.close();
}

static SdStatus mountAndScan() {
  SD.end();
  SPI.begin(PIN_SD_SCK, PIN_SD_MISO, PIN_SD_MOSI, PIN_SD_CS);
  if (!SD.begin(PIN_SD_CS, SPI, 20000000)) return SdStatus::NoCard;
  sTracks.clear();
  scanDir("/", 0);
  std::sort(sTracks.begin(), sTracks.end(), [](const String& a, const String& b) { return a.compareTo(b) < 0; });
  return sTracks.empty() ? SdStatus::NoFiles : SdStatus::Ready;
}

static uint32_t rd32(const uint8_t* p) { return p[0] | p[1] << 8 | p[2] << 16 | (uint32_t)p[3] << 24; }
static uint16_t rd16(const uint8_t* p) { return p[0] | p[1] << 8; }

// Opens track i and parses the RIFF chunks. Only 16-bit PCM, mono or stereo, 8-48 kHz.
static bool openTrack(int i) {
  if (sFile) sFile.close();
  sFile = SD.open(sTracks[i].c_str());
  if (!sFile) return false;
  uint8_t h[12];
  if (sFile.read(h, 12) != 12 || memcmp(h, "RIFF", 4) || memcmp(h + 8, "WAVE", 4)) return false;
  bool fmtOk = false;
  uint32_t rate = 0; uint16_t ch = 0;
  while (sFile.available()) {
    uint8_t c[8];
    if (sFile.read(c, 8) != 8) return false;
    uint32_t sz = rd32(c + 4);
    if (!memcmp(c, "fmt ", 4)) {
      uint8_t f[16];
      if (sz < 16 || sFile.read(f, 16) != 16) return false;
      uint16_t fmt = rd16(f), bits = rd16(f + 14);
      ch = rd16(f + 2); rate = rd32(f + 4);
      fmtOk = (fmt == 1 && bits == 16 && (ch == 1 || ch == 2) && rate >= 8000 && rate <= 48000);
      sFile.seek(sFile.position() + sz - 16 + (sz & 1));
    } else if (!memcmp(c, "data", 4)) {
      if (!fmtOk) return false;
      sDataStart = sFile.position();
      sDataLen = std::min(sz, (uint32_t)(sFile.size() - sDataStart));
      sDataPos = 0;
      sBlockAlign = 2 * ch;
      sByteRate = rate * sBlockAlign;
      AudioInfo ai(rate, ch, 16);
      sdPort.setAudioInfo(ai);
      return true;
    } else {
      sFile.seek(sFile.position() + sz + (sz & 1));
    }
  }
  return false;
}

static void setSdTitle(int i) {
  String n = sTracks[i];
  int slash = n.lastIndexOf('/');
  n = n.substring(slash + 1, n.length() - 4);
  portENTER_CRITICAL(&sSdMux);
  strlcpy(sSdTitle, n.c_str(), sizeof sSdTitle);
  portEXIT_CRITICAL(&sSdMux);
}

// Starts track i (wrapping); skips unplayable files. Returns false if none is playable.
static bool startTrack(int i, bool play) {
  int n = sTracks.size();
  for (int k = 0; k < n; k++) {
    int j = ((i + k) % n + n) % n;
    if (openTrack(j)) {
      sIndex = j;
      setSdTitle(j);
      // no ramp here: track changes while playing start at full level (gapless albums stay intact);
      // ramps are for resume, boot and source switch (HF-32)
      sSdPlay = play ? PlayState::Playing : PlayState::Paused;
      postEvent(AudioEvType::SdTrackChanged);
      return true;
    }
  }
  sSdPlay = PlayState::Stopped;
  postEvent(AudioEvType::SdError, 2);
  return false;
}

static void startFadeToPause() { sFadeToPause = true; setRamp(0, VOL_FAST_FADE_MS); }

static void sdHandle(const SdMsg& m) {
  bool ready = sSdStatus == SdStatus::Ready;
  switch (m.cmd) {
    case SdCmd::Enter:
      if (!ready) {
        sSdStatus = mountAndScan();
        postEvent(AudioEvType::SdMounted, (int)sSdStatus);
        if (sSdStatus == SdStatus::Ready) startTrack(0, false);
      } else {
        postEvent(AudioEvType::SdMounted, (int)sSdStatus);
      }
      break;
    case SdCmd::PlayPause:
      if (!ready) return;
      if (sSdPlay == PlayState::Playing) startFadeToPause();
      else if (sIndex >= 0 && sFile) { sFadeToPause = false; sSdPlay = PlayState::Playing; audioRampFromMute(); postEvent(AudioEvType::SdTrackChanged); }
      else if (startTrack(0, true)) { sFadeToPause = false; audioRampFromMute(); }
      break;
    case SdCmd::Pause:
      if (sSdPlay == PlayState::Playing) startFadeToPause();
      break;
    case SdCmd::Next:
      if (ready) startTrack(sIndex + 1, sSdPlay == PlayState::Playing);
      break;
    case SdCmd::Prev:
      if (!ready) return;
      if ((uint64_t)sDataPos * 1000 / sByteRate > PREV_RESTART_MS) {   // HF-38
        sFile.seek(sDataStart); sDataPos = 0;
        postEvent(AudioEvType::SdTrackChanged);
      } else {
        startTrack(sIndex - 1, sSdPlay == PlayState::Playing);
      }
      break;
    case SdCmd::Seek: {
      if (!ready || !sFile) return;
      int64_t pos = (int64_t)sDataPos + (int64_t)m.arg * sByteRate / 1000;
      if (pos > (int64_t)sDataLen - sBlockAlign) pos = (int64_t)sDataLen - sBlockAlign;
      if (pos < 0) pos = 0;
      pos -= pos % sBlockAlign;
      sDataPos = (uint32_t)pos;
      sFile.seek(sDataStart + sDataPos);
      break;
    }
  }
}

static void sdPost(SdCmd c, int32_t a = 0) { SdMsg m{c, a}; xQueueSend(sSdQueue, &m, 0); }
void sdEnter() { sdPost(SdCmd::Enter); }
void sdPlayPause() { sdPost(SdCmd::PlayPause); }
void sdPause() { sdPost(SdCmd::Pause); }
void sdNext() { sdPost(SdCmd::Next); }
void sdPrev() { sdPost(SdCmd::Prev); }
void sdSeek(int32_t d) { sdPost(SdCmd::Seek, d); }
SdStatus sdStatus() { return sSdStatus; }

void sdGetInfo(SdInfo& o) {
  o.play = sSdPlay;
  o.index = sIndex;
  o.count = sTracks.size();
  uint32_t br = sByteRate ? sByteRate : 1;
  o.posMs = (uint64_t)sDataPos * 1000 / br;
  o.durMs = (uint64_t)sDataLen * 1000 / br;
  portENTER_CRITICAL(&sSdMux);
  strlcpy(o.title, sSdTitle, sizeof o.title);
  portEXIT_CRITICAL(&sSdMux);
}

// ------------------------------------------------------------------ audio task
static void audioTask(void*) {
  static uint8_t buf[1024];
  static int16_t syn[SYNTH_BLOCK_FRAMES * 2];
  for (;;) {
    SdMsg m;
    while (xQueueReceive(sSdQueue, &m, 0) == pdTRUE) sdHandle(m);

    if (sSwitching) { vTaskDelay(2); continue; }
    Source s = sActive;
    if (s == Source::SdCard && sSdPlay == PlayState::Playing && sFile) {
      if (sFadeToPause && sGain == 0) {
        sFadeToPause = false;
        sSdPlay = PlayState::Paused;
        postEvent(AudioEvType::SdTrackChanged);
        continue;
      }
      uint32_t want = std::min((uint32_t)sizeof buf, (uint32_t)(sDataLen - sDataPos));
      want -= want % sBlockAlign;
      if (want == 0) {                                   // end of track
        if (sIndex + 1 < (int)sTracks.size()) startTrack(sIndex + 1, true);
        else { startTrack(0, false); postEvent(AudioEvType::SdEnded); }
        continue;
      }
      int got = sFile.read(buf, want);
      if (got <= 0) {                                    // card pulled or read error
        sFile.close();
        sSdPlay = PlayState::Stopped;
        sSdStatus = SdStatus::NoCard;
        postEvent(AudioEvType::SdError, 1);
        continue;
      }
      got -= got % sBlockAlign;
      sDataPos += got;
      sdPort.write(buf, got);                            // blocks on I2S DMA = pacing
    } else if (s == Source::Synth) {
      synthRender(syn, SYNTH_BLOCK_FRAMES);
      synPort.write((const uint8_t*)syn, sizeof syn);
    } else {
      vTaskDelay(pdMS_TO_TICKS(5));
    }
  }
}

// ------------------------------------------------------------------ public
void audioBegin(const char* name) {
#if PIN_AUDIO_EN >= 0
  pinMode(PIN_AUDIO_EN, OUTPUT);
  digitalWrite(PIN_AUDIO_EN, LOW);
#endif
  for (int i = 0; i <= VOL_STEPS; i++)
    sStepGain[i] = i == 0 ? 0 : (int32_t)(65536.0f * powf(10.0f, -(float)VOL_DB_PER_STEP * (VOL_STEPS - i) / 20.0f));
  sI2SLock = xSemaphoreCreateMutex();
  sEvents = xQueueCreate(24, sizeof(AudioEvent));
  sSdQueue = xQueueCreate(8, sizeof(SdMsg));

  i2sConfigure(44100, Source::Bluetooth);
  delay(10);                                  // clocks running >= 10 ms before unmute (pcb-electrical)
  audioEnable(true);

  a2dp.set_volume_control(&sNoVol);
  a2dp.set_avrc_metadata_attribute_mask(ESP_AVRC_MD_ATTR_TITLE | ESP_AVRC_MD_ATTR_ARTIST);
  a2dp.set_avrc_metadata_callback(onMeta);
  a2dp.set_on_audio_state_changed(onAudioState);
  a2dp.set_on_connection_state_changed(onConnection);
  a2dp.set_avrc_rn_volumechange(onRemoteVolume);
  a2dp.start(name, true);                     // auto-reconnect to the last phone

  // Core 1 (the BT controller and host run on core 0), above loop() so UI work never starves audio.
  xTaskCreatePinnedToCore(audioTask, "audio", 6144, nullptr, 3, nullptr, 1);
}

bool audioPollEvent(AudioEvent& e) { return xQueueReceive(sEvents, &e, 0) == pdTRUE; }

Source audioSource() { return sActive; }

void audioSelect(Source s) {
  if (s == sActive) return;
  // fade out what is playing (gain only moves while data flows, so the wait is capped)
  setRamp(0, VOL_FAST_FADE_MS);
  uint32_t t0 = millis();
  while (sGain != 0 && millis() - t0 < VOL_FAST_FADE_MS + 40) delay(5);
  if (sActive == Source::Bluetooth) btPause();
  if (sActive == Source::SdCard && sSdPlay == PlayState::Playing) sSdPlay = PlayState::Paused;
  sFadeToPause = false;
  if (sActive == Source::Synth) synthAllOff();

  sSwitching = true;
  audioEnable(false);
  delay(20);                                  // pcb-electrical: mute ~20 ms before stopping I2S
  xSemaphoreTake(sI2SLock, portMAX_DELAY);
  SourcePort& p = s == Source::Bluetooth ? btPort : s == Source::SdCard ? sdPort : synPort;
  uint32_t rate = s == Source::Synth ? SYNTH_SAMPLE_RATE : p.info.sample_rate;
  i2sConfigure(rate ? rate : 44100, s);
  p.pendingRate = 0;
  sActive = s;
  xSemaphoreGive(sI2SLock);
  delay(10);
  audioEnable(true);
  sSwitching = false;
  audioRampFromMute();                        // 0 -> the user's volume (sVolGain)
  if (s == Source::Synth) synthReset();
}
