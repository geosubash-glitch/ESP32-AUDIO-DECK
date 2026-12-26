// FR4 Deck v2 - interaction state machine (docs/20-interaction/interaction-spec.md).
// Runs in loop() on core 1 at priority 1. Keys and audio run in their own tasks and
// talk to this file through queues.
#include <Arduino.h>
#include "app.h"
#include "config_pins.h"
#include "config_ux.h"
#include "ui_model.h"
#include "ui_draw.h"
#include "display_hal.h"
#include "keys.h"
#include "buzzer.h"
#include "audio.h"
#include "synth.h"
#include "power.h"
#include "settings.h"

static Oled oled;
static UiModel m;            // static storage: padding bytes are zero, so memcmp works
static UiModel prevDrawn;
static PowerState pw;

enum class ScreenPower : uint8_t { On, Dim, Off };
static ScreenPower scr = ScreenPower::On;
static uint32_t lastActivity = 0, lastFrame = 0;
static uint32_t toastUntil = 0, hudUntil = 0, hintUntil = 0, bootUntil = 0, pickerUntil = 0;
static uint32_t volConfirmUntil = 0, lastBattWarn = 0, lastSdRetry = 0, lastHistPush = 0;
static bool highVolOk = false;      // re-asked after every power-off (HF-33)
static uint32_t connectCapUntil = 0; // phone volume right after connect is held to the boot cap (HF-31)
static bool batt15Shown = false;     // one early notice at about 15 % (HF-44)
static bool consumed[16] = {false}; // key press already used (wake, lock, long-press)
static Screen playerView = Screen::NowPlaying;
static Source prevSource = Source::Bluetooth;
static bool shiftUsed = false;
static bool sdSilentRetry = false;
static uint8_t vol = 8;
static bool muted = false;

// ------------------------------------------------------------------ helpers
static bool isPlayerScreen() { return m.screen == Screen::NowPlaying || m.screen == Screen::Levels; }
static bool isListScreen() { return m.screen == Screen::Menu || m.screen == Screen::Settings || m.screen == Screen::SourcePicker; }

static void toast(const char* a, const char* b = "") {
  strlcpy(m.toast1, a, sizeof m.toast1);
  strlcpy(m.toast2, b, sizeof m.toast2);
  toastUntil = millis() + TOAST_MS;
}

static void applyBrightness() {
  static const uint8_t kContrast[] = {0x01, 0x50, 0xCF};   // night / mid / high (HF-17)
  oled.contrast(scr == ScreenPower::Dim ? 0x00 : kContrast[gSet.brightness]);
}

static void wake() {
  lastActivity = millis();
  if (scr == ScreenPower::Off) oled.power(true);
  if (scr != ScreenPower::On) { scr = ScreenPower::On; applyBrightness(); }
}

static void closeToPlayer();

static void screenOffNow() {
  // a list left open would swallow A, B and 5 in the pocket (HF-25), so go back to the player
  if (m.screen == Screen::Menu || m.screen == Screen::Settings || m.screen == Screen::SourcePicker) closeToPlayer();
  scr = ScreenPower::Off;
  oled.power(false);
}

static void applyVolume() {
  audioSetVolume(vol, muted);
  if (audioSource() == Source::Bluetooth && btLink() == BtLink::Connected && !muted) btSendVolume(avrcFromStep(vol));
  gSet.volume = vol;
  settingsTouch();
}

static void showHud() { hudUntil = millis() + VOLUME_HUD_MS; }

// HF-28, HF-33, HF-34
static void volumeKey(int dir, bool repeat) {
  uint32_t now = millis();
  if (muted) { muted = false; applyVolume(); showHud(); buzzerPlay(Beep::Tick); return; }
  int s = vol + dir;
  if (dir > 0) {
    if (s > gSet.volMax) { showHud(); return; }
    if (vol >= VOL_WARN_ABOVE && !highVolOk) {
      if (repeat) {                                    // a held key never passes the warning,
        char t[22];                                    // but says why it stopped
        snprintf(t, sizeof t, "to go above %d", VOL_WARN_ABOVE);
        if (now >= volConfirmUntil) toast("Loud. Press A again", t);
        showHud();
        return;
      }
      if (now < volConfirmUntil) {
        highVolOk = true;
        toastUntil = 0;
      } else {
        volConfirmUntil = now + VOL_CONFIRM_MS;
        char t[22];
        snprintf(t, sizeof t, "to go above %d", VOL_WARN_ABOVE);
        toast("Loud. Press A again", t);
        buzzerPlay(Beep::Warn);
        return;
      }
    }
  }
  if (s < 0) { showHud(); return; }
  vol = (uint8_t)s;
  applyVolume();
  showHud();
  buzzerPlay(Beep::Tick);
}

// ------------------------------------------------------------------ lists
static void setRow(uint8_t i, const char* label, const char* value = "", bool marker = false) {
  strlcpy(m.rows[i].label, label, sizeof m.rows[i].label);
  strlcpy(m.rows[i].value, value, sizeof m.rows[i].value);
  m.rows[i].marker = marker;
}

static void buildList() {
  Source s = m.source;
  if (m.screen == Screen::Menu) {
    m.listTitle = "MENU";
    setRow(0, "Bluetooth", "", s == Source::Bluetooth);
    setRow(1, "SD card", "", s == Source::SdCard);
    setRow(2, "Synth", "", s == Source::Synth);
    setRow(3, btLink() == BtLink::Connected ? "Disconnect phone" : "Reconnect phone");
    setRow(4, "Screen off");
    setRow(5, "Settings", ">");
    m.rowCount = 6;
  } else if (m.screen == Screen::Settings) {
    char v[8];
    m.listTitle = "SETTINGS";
    setRow(0, "Key clicks", gSet.clicks ? "On" : "Off");
    snprintf(v, sizeof v, "%u", gSet.volMax);
    setRow(1, "Volume limit", v);
    setRow(2, "Brightness", kBrightLabels[gSet.brightness]);
    setRow(3, "Screen dim", kDimLabels[gSet.dimIdx]);
    setRow(4, "Screen off", kOffLabels[gSet.offIdx]);
    setRow(5, "Note layout", gSet.layoutPhone ? "Phone" : "Rising");
    setRow(6, "About");
    m.rowCount = 7;
  } else if (m.screen == Screen::SourcePicker) {
    m.listTitle = "SOURCE";
    setRow(0, "Bluetooth", s == Source::Bluetooth ? "now" : "", s == Source::Bluetooth);
    setRow(1, "SD card", s == Source::SdCard ? "now" : "", s == Source::SdCard);
    setRow(2, "Synth", "");
    m.rowCount = 3;
  }
  if (m.cursor >= m.rowCount) m.cursor = m.rowCount - 1;
  if (m.cursor < m.top) m.top = m.cursor;
  if (m.cursor >= m.top + ui::ROWS_VISIBLE) m.top = m.cursor - ui::ROWS_VISIBLE + 1;
}

static void openList(Screen s, uint8_t cursor) {
  if (isPlayerScreen()) playerView = m.screen;
  m.screen = s;
  m.cursor = cursor;
  m.top = 0;
  if (s == Screen::SourcePicker) pickerUntil = millis() + SOURCE_PICKER_MS;
  buildList();
}

static void closeToPlayer() { m.screen = playerView; }

// ------------------------------------------------------------------ sources
static void enterSynth() {
  if (m.source != Source::Synth) prevSource = m.source;
  synthSetOctave(gSet.octave);
  synthSetWave((Wave)gSet.wave);
  audioSelect(Source::Synth);
  m.source = Source::Synth;
  m.screen = Screen::Synth;
  buzzerSetSuppressed(true);                 // HF-23
}

static void exitSynth() {
  synthAllOff();
  buzzerSetSuppressed(false);
  audioSelect(prevSource);
  m.source = prevSource;
  m.screen = playerView;
  m.shiftHeld = false;
  if (prevSource == Source::SdCard) sdEnter();
  buzzerPlay(Beep::Mode);
}

static void selectSource(Source s, bool quiet = false) {
  if (s == Source::Synth) { enterSynth(); return; }
  if (s == m.source) { closeToPlayer(); return; }
  audioSelect(s);
  m.source = s;
  gSet.lastSource = (uint8_t)s;
  settingsTouch();
  m.screen = playerView;
  if (s == Source::SdCard) {
    sdSilentRetry = false;
    sdEnter();
    if (!quiet) toast("SD card", "Reading card...");
  } else if (!quiet) {
    toast("Bluetooth", btLink() == BtLink::Connected ? "Phone connected" : "Waiting for phone");
  }
  if (!quiet) buzzerPlay(Beep::Mode);
}

static void playPause() {
  if (m.source == Source::Bluetooth) {
    if (btLink() == BtLink::Connected) btPlayPause();
    else { toast("No phone connected", "Pair: " BT_DEVICE_NAME); buzzerPlay(Beep::Refuse); return; }
  } else if (m.source == Source::SdCard) {
    if (sdStatus() != SdStatus::Ready) { sdEnter(); return; }
    sdPlayPause();
  }
  buzzerPlay(Beep::Tick);
}

static void pauseForUnplug() {
  if (m.source == Source::Bluetooth && btPlay() == PlayState::Playing) btPause();
  else if (m.source == Source::SdCard) sdPause();
  else if (m.source == Source::Synth) synthAllOff();
}

// ------------------------------------------------------------------ keys
static void menuActivate() {
  if (m.screen == Screen::Menu) {
    switch (m.cursor) {
      case 0: selectSource(Source::Bluetooth); break;
      case 1: selectSource(Source::SdCard); break;
      case 2: selectSource(Source::Synth); break;
      case 3:
        if (btLink() == BtLink::Connected) { btDisconnect(); toast("Phone disconnected"); }
        else { btReconnect(); toast("Reconnecting...", "to the last phone"); }
        break;
      case 4: closeToPlayer(); screenOffNow(); break;
      case 5: openList(Screen::Settings, 0); break;
    }
  } else if (m.screen == Screen::Settings) {
    switch (m.cursor) {
      case 0: gSet.clicks = !gSet.clicks; buzzerSetEnabled(gSet.clicks); break;
      case 1:
        gSet.volMax = gSet.volMax == 20 ? 17 : gSet.volMax == 17 ? 14 : 20;
        if (vol > gSet.volMax) { vol = gSet.volMax; applyVolume(); }
        break;
      case 2: gSet.brightness = (gSet.brightness + 1) % 3; applyBrightness(); break;
      case 3: gSet.dimIdx = (gSet.dimIdx + 1) % 4; break;
      case 4: gSet.offIdx = (gSet.offIdx + 1) % 4; break;
      case 5: gSet.layoutPhone = !gSet.layoutPhone; break;
      case 6: {
        char b[22];
        if (pw.mv > 0) snprintf(b, sizeof b, "Battery %d.%02d V", pw.mv / 1000, (pw.mv % 1000) / 10);
        else snprintf(b, sizeof b, "BT: %s", BT_DEVICE_NAME);
        toast("FW " FW_VERSION, b);
        break;
      }
    }
    settingsTouch();
    buildList();
  } else if (m.screen == Screen::SourcePicker) {
    selectSource((Source)m.cursor);
  }
}

static void listKey(const KeyEvent& e) {
  bool step = e.type == KeyEv::Down || e.type == KeyEv::Repeat;
  if (e.type == KeyEv::Down) pickerUntil = millis() + SOURCE_PICKER_MS;
  switch (e.key) {
    case '2':
      if (step && m.cursor > 0) { m.cursor--; buildList(); buzzerPlay(Beep::Tick); }
      break;
    case '8':
      if (step && m.cursor + 1 < m.rowCount) { m.cursor++; buildList(); buzzerPlay(Beep::Tick); }
      break;
    case 'D':
      if (m.screen == Screen::SourcePicker && e.type == KeyEv::Down) {
        m.cursor = (m.cursor + 1) % m.rowCount; buildList(); buzzerPlay(Beep::Tick);
      }
      break;
    case '5':
      if (e.type == KeyEv::Down) { buzzerPlay(Beep::Tick); menuActivate(); }
      break;
    case '4':
      if (e.type == KeyEv::Down) {
        buzzerPlay(Beep::Tick);
        if (m.screen == Screen::Settings) openList(Screen::Menu, 5);
        else closeToPlayer();
      }
      break;
    case 'A': case 'B':
      if (step) volumeKey(e.key == 'A' ? 1 : -1, e.type == KeyEv::Repeat);
      break;
    case '*':
      if (e.type == KeyEv::Down) buzzerPlay(Beep::Tick);
      if (e.type == KeyEv::Up && e.heldMs < KEY_HOLD_MS) closeToPlayer();
      break;
    default: break;   // ignored keys: no tick (HF-22)
  }
}

static void playerKey(const KeyEvent& e) {
  bool sd = m.source == Source::SdCard;
  switch (e.key) {
    case 'A': case 'B':
      if (e.type == KeyEv::Down || e.type == KeyEv::Repeat) volumeKey(e.key == 'A' ? 1 : -1, e.type == KeyEv::Repeat);
      break;
    case '5':
      if (e.type == KeyEv::Down) playPause();
      break;
    case '4': case '6': {
      int dir = e.key == '6' ? 1 : -1;
      if (e.type == KeyEv::Down) buzzerPlay(sd || btLink() == BtLink::Connected ? Beep::Tick : Beep::Refuse);
      else if (e.type == KeyEv::Up && e.heldMs < KEY_LONG_MS) {
        if (sd) { if (dir > 0) sdNext(); else sdPrev(); }
        else if (btLink() == BtLink::Connected) { if (dir > 0) btNext(); else btPrev(); }
      } else if (sd && (e.type == KeyEv::Long || (e.type == KeyEv::Repeat && e.heldMs >= KEY_LONG_MS))) {
        if (e.type == KeyEv::Long) buzzerPlay(Beep::Double);
        sdSeek(dir * SEEK_STEP_MS);
      }
      break;
    }
    case 'C':
      if (e.type == KeyEv::Down) {
        m.screen = m.screen == Screen::Levels ? Screen::NowPlaying : Screen::Levels;
        playerView = m.screen;
        buzzerPlay(Beep::Tick);
      }
      break;
    case '0':
      if (e.type == KeyEv::Down) { muted = !muted; applyVolume(); showHud(); buzzerPlay(Beep::Tick); }
      break;
    case '*':
      if (e.type == KeyEv::Down) buzzerPlay(Beep::Tick);
      else if (e.type == KeyEv::Up && e.heldMs < KEY_HOLD_MS) openList(Screen::Menu, 0);
      break;
    case 'D':
      if (e.type == KeyEv::Down) buzzerPlay(Beep::Tick);
      else if (e.type == KeyEv::Up && e.heldMs < KEY_HOLD_MS) openList(Screen::SourcePicker, (uint8_t)m.source);
      else if (e.type == KeyEv::Hold) { consumed[e.index] = true; buzzerPlay(Beep::Double); enterSynth(); }
      break;
    default:
      if (e.type == KeyEv::Down) hintUntil = millis() + TOAST_MS;   // teach the map, no tick
      break;
  }
}

static void synthKey(const KeyEvent& e) {
  // note keys are handled in keyFastHook() for latency; here only the A-D column
  switch (e.key) {
    case 'A': case 'B': {
      int dir = e.key == 'A' ? 1 : -1;
      if (m.shiftHeld) {
        if (e.type == KeyEv::Down || e.type == KeyEv::Repeat) { shiftUsed = true; volumeKey(dir, e.type == KeyEv::Repeat); }
      } else if (e.type == KeyEv::Down) {
        int o = gSet.octave + dir;
        if (o >= SYNTH_OCT_MIN && o <= SYNTH_OCT_MAX) { gSet.octave = o; synthSetOctave(o); settingsTouch(); }
      }
      break;
    }
    case 'C':
      if (e.type == KeyEv::Down && !m.shiftHeld) {
        gSet.wave = (gSet.wave + 1) % (uint8_t)Wave::Count;
        synthSetWave((Wave)gSet.wave);
        settingsTouch();
      }
      break;
    case 'D':
      if (e.type == KeyEv::Down) { m.shiftHeld = true; shiftUsed = false; }
      else if (e.type == KeyEv::Hold && !shiftUsed) { consumed[e.index] = true; exitSynth(); }
      else if (e.type == KeyEv::Up) {
        m.shiftHeld = false;
        if (!shiftUsed && e.heldMs < KEY_HOLD_MS) toast("Hold D to exit", "D + A/B: volume");
      }
      break;
    default: break;
  }
}

static void onKey(const KeyEvent& e) {
  lastActivity = millis();
  uint8_t i = e.index;

  if (e.type == KeyEv::Down) {
    if (scr == ScreenPower::Off) {
      wake();
      // HF-25: A, B and 5 act and wake; every other key only wakes
      bool passes = !m.locked && isPlayerScreen() && (e.key == 'A' || e.key == 'B' || e.key == '5');
      // locked: let '*' through so one 1 s hold both wakes and unlocks
      if (m.locked && e.key == '*') passes = true;
      if (!passes) {
        consumed[i] = true;
        if (m.locked) toast("Keys locked", "Hold * to unlock");
        return;
      }
    } else {
      wake();
    }
  }
  if (consumed[i]) {
    if (e.type == KeyEv::Up) {
      consumed[i] = false;
      if (e.key == 'D') m.shiftHeld = false;
    }
    return;
  }

  if (m.locked) {                                            // HF-40
    if (e.key == '*' && e.type == KeyEv::Hold) {
      m.locked = false; consumed[i] = true;
      toast("Keys unlocked"); buzzerPlay(Beep::Double);
    } else if (e.type == KeyEv::Down) {
      toast("Keys locked", "Hold * to unlock");
    }
    return;
  }

  if (e.key == '*' && e.type == KeyEv::Hold && m.screen != Screen::Synth) {
    m.locked = true; consumed[i] = true;
    if (isListScreen()) closeToPlayer();
    toast("Keys locked", "Hold * to unlock");
    buzzerPlay(Beep::Double);
    return;
  }

  if (m.screen == Screen::Synth) synthKey(e);
  else if (isListScreen()) listKey(e);
  else if (isPlayerScreen()) playerKey(e);
}

// Scanner task context: synth notes go straight to the engine (HF-49).
static void keyFastHook(uint8_t index, char key, bool down) {
  (void)key;
  if (audioSource() != Source::Synth) return;
  int8_t semi = synthSemitoneForKey(index, gSet.layoutPhone);
  if (semi < 0) return;
  if (down) synthNoteOn((uint8_t)semi, index);
  else synthNoteOff((uint8_t)semi);
}

// ------------------------------------------------------------------ audio events
static void onAudio(const AudioEvent& e) {
  switch (e.type) {
    case AudioEvType::BtLinkChanged:
      if ((BtLink)e.a == BtLink::Connected) {
        connectCapUntil = millis() + 3000;                 // phones send their own level on connect
        if (m.source == Source::Bluetooth) {
          if (vol > VOL_BOOT_CAP) vol = VOL_BOOT_CAP;        // HF-31
          applyVolume();
          audioRampFromMute();
        }
        toast("Phone connected");
      } else {
        toast("Phone disconnected");
      }
      break;
    case AudioEvType::BtRemoteVolume: {
      if (m.source != Source::Bluetooth) break;
      uint8_t s = stepFromAvrc(e.a);
      bool clamped = false;
      if (s > gSet.volMax) { s = gSet.volMax; clamped = true; }
      if (millis() < connectCapUntil && s > VOL_BOOT_CAP) { s = VOL_BOOT_CAP; clamped = true; }
      if (s > VOL_WARN_ABOVE && !highVolOk) { s = VOL_WARN_ABOVE; clamped = true; toast("Loud volume", "Press A on the deck"); }
      vol = s;
      applyVolume();
      if (clamped) btSendVolume(avrcFromStep(vol));
      showHud();
      break;
    }
    case AudioEvType::BtPlayChanged:
      if (m.source == Source::Bluetooth && (PlayState)e.a == PlayState::Playing) audioRampFromMute();   // HF-32
      break;
    case AudioEvType::BtStartedInactive:
      if (m.source != Source::Synth) toast("Phone is playing", "D: switch source");
      break;
    case AudioEvType::SdMounted: {
      SdStatus st = (SdStatus)e.a;
      if (st == SdStatus::Ready) { if (sdSilentRetry) toast("SD card found"); else toastUntil = 0; }
      else if (!sdSilentRetry) {
        if (st == SdStatus::NoCard) toast("No SD card", "Insert a card");     // found by the 3 s retry
        else toast("No WAV files", "Add WAVs, press 5");
        buzzerPlay(Beep::Refuse);
      }
      sdSilentRetry = false;
      break;
    }
    case AudioEvType::SdError:
      toast(e.a == 1 ? "SD card removed" : "No playable WAV", e.a == 1 ? "Insert a card" : "16-bit PCM WAV only");
      buzzerPlay(Beep::Refuse);
      break;
    case AudioEvType::SdEnded:
      toast("End of list");
      break;
    default: break;
  }
}

// ------------------------------------------------------------------ model refresh and drawing
static void refreshModel(uint32_t now) {
  m.nowMs = now;
  m.ox = (now / BURNIN_SHIFT_MS) & 1;                         // HF-18
  m.battPct = pw.pct;
  m.battLow = pw.low;
  m.charging = pw.charging;
  m.charged = pw.usb && !pw.charging;
  m.volStep = vol;
  m.volMax = gSet.volMax;
  m.muted = muted;
  m.bt = btLink();

  char title[64] = "", l2[40] = "";
  if (m.source == Source::Bluetooth) {
    if (m.bt != BtLink::Connected) strlcpy(title, BT_DEVICE_NAME, sizeof title);
    else { btCopyMeta(title, sizeof title, l2, sizeof l2); if (!title[0]) strlcpy(title, "Phone connected", sizeof title); }
    m.play = m.bt == BtLink::Connected ? btPlay() : PlayState::Stopped;
    m.durMs = 0;
  } else if (m.source == Source::SdCard) {
    SdInfo s;
    sdGetInfo(s);
    SdStatus st = sdStatus();
    if (st == SdStatus::Ready && s.index >= 0) {
      strlcpy(title, s.title, sizeof title);
      snprintf(l2, sizeof l2, "Track %d of %d", s.index + 1, s.count);
      m.posMs = s.posMs; m.durMs = s.durMs;
    } else {
      strlcpy(title, st == SdStatus::NoFiles ? "No WAV files" : "No SD card", sizeof title);
      strlcpy(l2, st == SdStatus::NoFiles ? "Copy 16-bit WAV" : "Insert a card", sizeof l2);
      m.durMs = 0;
    }
    m.play = s.play;
  }
  if (strcmp(title, m.title)) { strlcpy(m.title, title, sizeof m.title); m.titleSinceMs = now; }
  strlcpy(m.line2, l2, sizeof m.line2);

  // levels (HF-46): real pre-volume peaks from the output path
  uint8_t pl, pr;
  audioTakePeaks(pl, pr);
  m.peakL = pl; m.peakR = pr;
  m.holdL = pl > m.holdL ? pl : (m.holdL > 4 ? m.holdL - 4 : 0);
  m.holdR = pr > m.holdR ? pr : (m.holdR > 4 ? m.holdR - 4 : 0);
  if (now - lastHistPush >= 100) {
    lastHistPush = now;
    m.hist[m.histHead] = pl > pr ? pl : pr;
    m.histHead = (m.histHead + 1) & 63;
  }

  m.synthNote = synthSounding();
  m.synthKeyIndex = synthKeyIndex();
  m.octave = gSet.octave;
  m.wave = (Wave)gSet.wave;
  m.layoutPhone = gSet.layoutPhone;

  m.toastOn = now < toastUntil;
  m.volHud = now < hudUntil && !m.toastOn;
  m.hintBar = now < hintUntil && isPlayerScreen();
  if (isListScreen()) buildList();
}

static bool animating() {
  if (m.screen == Screen::Levels) return true;
  if (m.battLow) return true;
  if (m.screen == Screen::NowPlaying) {
    if (m.source == Source::Bluetooth && m.bt != BtLink::Connected) return true;
    if ((int)strlen(m.title) * 12 > ui::W) return true;
  }
  return false;
}

static void drawIfNeeded(uint32_t now) {
  if (now < bootUntil) return;                                // boot screen stays up
  UiModel cmp = m;
  cmp.nowMs = prevDrawn.nowMs;
  bool changed = memcmp(&cmp, &prevDrawn, sizeof(UiModel)) != 0;
  if (!changed && !animating()) return;
  uiDraw(oled.gfx(), m);
  oled.show();
  memcpy(&prevDrawn, &m, sizeof(UiModel));
}

static void shutdownEmpty() {
  m.screen = Screen::Shutdown;
  wake();
  uiDraw(oled.gfx(), m);
  oled.show();
  pauseForUnplug();
  audioSetVolume(0, true);
  delay(VOL_FAST_FADE_MS + 20);
  audioMuteHard();
  settingsSaveNow();
  delay(3000);
  oled.power(false);
  powerDeepSleep();
}

// ------------------------------------------------------------------ setup / loop
void appSetup() {
  Serial.begin(115200);
  settingsLoad();
  buzzerBegin();
  buzzerSetEnabled(gSet.clicks);

  if (!oled.begin()) Serial.println("[ERR] OLED not found");
  applyBrightness();
  bootUntil = millis() + 1200;
  m.screen = Screen::Boot;
  uiDraw(oled.gfx(), m);
  oled.show();

  powerBegin();
  powerUpdate(pw);
  if (pw.empty && !pw.usb) shutdownEmpty();

  keysBegin(keyFastHook);
  audioBegin(BT_DEVICE_NAME);

  vol = gSet.volume > VOL_BOOT_CAP ? VOL_BOOT_CAP : gSet.volume;   // HF-31
  audioSetVolume(vol, false);
  audioRampFromMute();                                            // HF-32

  m.source = Source::Bluetooth;
  m.screen = Screen::NowPlaying;
  playerView = Screen::NowPlaying;
  if (gSet.lastSource == (uint8_t)Source::SdCard) selectSource(Source::SdCard, true);
  lastActivity = millis();
  buzzerPlay(Beep::Boot);
  Serial.println("[FR4] v" FW_VERSION " ready");
}

void appLoop() {
  uint32_t now = millis();

  KeyEvent ke;
  while (keysPoll(ke)) onKey(ke);
  AudioEvent ae;
  while (audioPollEvent(ae)) onAudio(ae);

  if (powerUpdate(pw)) {
    if (pw.empty && !pw.usb) shutdownEmpty();
    if (pw.low && (lastBattWarn == 0 || now - lastBattWarn > VBAT_WARN_REPEAT_MS)) {
      lastBattWarn = now;
      wake();
      toast("Battery low", "Charge soon");
      buzzerPlay(Beep::Warn);
    }
    if (!pw.low) lastBattWarn = 0;
    if (pw.usb) batt15Shown = false;
    else if (!batt15Shown && pw.pct >= 0 && pw.pct <= 15 && !pw.low) {   // early notice, no beep
      batt15Shown = true;
      toast("Battery 15%", "Charge soon");
    }
  }
  bool jackIn;
  if (jackChanged(jackIn) && !jackIn) {                          // HF-53
    pauseForUnplug();
    toast("Headphones out", "Paused");
  }

  // screen timers (HF-25); 0 = never
  uint32_t idle = now - lastActivity;
  uint32_t dimMs = settingsDimMs(), offMs = settingsOffMs();
  if (scr == ScreenPower::On && dimMs && idle > dimMs) { scr = ScreenPower::Dim; applyBrightness(); }
  if (scr != ScreenPower::Off && offMs && idle > offMs) screenOffNow();

  if (m.screen == Screen::SourcePicker && now > pickerUntil) closeToPlayer();

  // HF-45: no card-detect pin, so retry the mount every 3 s while SD is chosen and empty
  if (m.source == Source::SdCard && sdStatus() == SdStatus::NoCard && scr != ScreenPower::Off && now - lastSdRetry > 3000) {
    lastSdRetry = now;
    sdSilentRetry = true;
    sdEnter();
  }

  settingsService();

  if (now - lastFrame >= UI_FRAME_MS) {
    lastFrame = now;
    refreshModel(now);
    if (scr != ScreenPower::Off) drawIfNeeded(now);
  }
  vTaskDelay(1);
}
