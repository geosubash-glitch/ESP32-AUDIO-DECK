// FR4 Deck v2 - screen drawing. Depends only on Adafruit_GFX and ui_model.h.
// Default 5x7 font in a 6x8 cell; size 2 = 12x16, size 3 = 18x24.
#include "ui_draw.h"
#include "config_ux.h"
#include <string.h>
#include <stdio.h>

using namespace ui;

const char* const kWaveNames[] = {"SINE", "SQUARE", "SAW", "TRIANGLE"};
const char* const kNoteNames[] = {"C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"};

static int16_t textW(const char* s, uint8_t size) { return (int16_t)strlen(s) * 6 * size; }

static void text(Adafruit_GFX& g, int16_t x, int16_t y, const char* s, uint8_t size = 1, uint16_t c = 1) {
  g.setTextSize(size);
  g.setTextColor(c);
  g.setCursor(x, y);
  g.print(s);
}

static void textC(Adafruit_GFX& g, int16_t y, const char* s, uint8_t size = 1) {
  text(g, (W - textW(s, size)) / 2, y, s, size);
}

static void textR(Adafruit_GFX& g, int16_t xRight, int16_t y, const char* s, uint8_t size = 1, uint16_t c = 1) {
  text(g, xRight - textW(s, size) + 1, y, s, size, c);
}

static void fmtTime(char* out, size_t n, uint32_t ms) {
  uint32_t s = ms / 1000;
  snprintf(out, n, "%lu:%02lu", (unsigned long)(s / 60), (unsigned long)(s % 60));
}

// ---------------------------------------------------------------- status bar
static void glyphPlay(Adafruit_GFX& g, int16_t x, PlayState p) {
  if (p == PlayState::Playing) {
    g.fillTriangle(x, 1, x, 7, x + 4, 4, 1);
  } else if (p == PlayState::Paused) {
    g.fillRect(x, 1, 2, 7, 1);
    g.fillRect(x + 3, 1, 2, 7, 1);
  } else {
    g.fillRect(x, 2, 5, 5, 1);
  }
}

static void glyphLock(Adafruit_GFX& g, int16_t x) {
  g.drawRect(x + 1, 0, 5, 4, 1);  // shackle
  g.fillRect(x, 3, 7, 5, 1);      // body
  g.drawPixel(x + 3, 5, 0);       // keyhole
}

static void battery(Adafruit_GFX& g, const UiModel& m) {
  if (m.battPct < 0 && !m.charging) return;           // no sense pin (v1 board)
  const int16_t x = 111, y = 1;
  bool blinkOff = m.battLow && !m.charging && ((m.nowMs / 500) & 1);
  if (blinkOff) return;
  g.drawRect(x, y, 15, 7, 1);
  g.fillRect(x + 15, y + 2, 2, 3, 1);
  if (m.charging || m.charged) {
    // bolt
    g.drawLine(x + 8, y + 1, x + 5, y + 3, 1);
    g.drawLine(x + 5, y + 3, x + 9, y + 3, 1);
    g.drawLine(x + 9, y + 3, x + 6, y + 5, 1);
    if (m.charged) g.fillRect(x + 2, y + 2, 2, 3, 1);
    return;
  }
  int segs = m.battPct > 75 ? 4 : m.battPct > 50 ? 3 : m.battPct > 25 ? 2 : m.battPct > 5 ? 1 : 0;
  for (int i = 0; i < segs; i++) g.fillRect(x + 2 + i * 3, y + 2, 2, 3, 1);
}

static void statusBar(Adafruit_GFX& g, const UiModel& m, const char* stateText) {
  const int16_t ox = m.ox;
  const char* tag = m.source == Source::Bluetooth ? "BT" : m.source == Source::SdCard ? "SD" : "SYN";
  int16_t tw = textW(tag, 1) + 3;
  g.fillRect(ox, 0, tw, 9, 1);
  text(g, ox + 2, 1, tag, 1, 0);
  int16_t x = ox + tw + 4;
  bool player = (m.screen == Screen::NowPlaying || m.screen == Screen::Levels);
  if (player && !(m.source == Source::Bluetooth && m.bt != BtLink::Connected)) {
    glyphPlay(g, x, m.play);
    x += 9;
  }
  if (stateText && *stateText) text(g, x, 1, stateText);
  if (m.locked) glyphLock(g, 101);
  battery(g, m);
  g.drawFastHLine(0, STATUS_LINE_Y, W, 1);
}

static void footer(Adafruit_GFX& g, const char* s) {
  g.fillRect(0, FOOTER_LINE_Y, W, H - FOOTER_LINE_Y, 0);
  g.drawFastHLine(0, FOOTER_LINE_Y, W, 1);
  text(g, 0, FOOTER_Y, s);
}

// ---------------------------------------------------------------- volume bar
static void volumeRow(Adafruit_GFX& g, const UiModel& m, int16_t y) {
  // 20 segments, 4 px + 1 px gap = 100 px; number (size 2) right-aligned.
  if (m.muted) {
    text(g, 0, y + 4, "MUTED", 1);
  } else {
    for (int i = 0; i < m.volMax; i++) {
      int16_t sx = i * 5;
      if (i < m.volStep) g.fillRect(sx, y + 2, 4, 8, 1);
      else g.drawFastHLine(sx, y + 9, 4, 1);
    }
  }
  char n[4];
  snprintf(n, sizeof n, "%u", m.volStep);
  textR(g, 127, y, n, 2);
}

// ---------------------------------------------------------------- screens
static void drawTitle(Adafruit_GFX& g, const UiModel& m, int16_t y) {
  const char* t = m.title[0] ? m.title : "No title";
  int16_t w = textW(t, 2);
  g.setTextWrap(false);
  if (w <= W) {
    text(g, 0, y, t, 2);
    return;
  }
  const int16_t gap = 36;
  int32_t el = (int32_t)(m.nowMs - m.titleSinceMs) - TITLE_SCROLL_PAUSE_MS;
  int32_t off = el > 0 ? (el * TITLE_SCROLL_PX_S / 1000) % (w + gap) : 0;
  text(g, -off, y, t, 2);
  text(g, -off + w + gap, y, t, 2);
}

static void nowPlaying(Adafruit_GFX& g, const UiModel& m) {
  char st[12] = "";
  if (m.source == Source::SdCard && m.durMs) fmtTime(st, sizeof st, m.posMs);
  if (m.source == Source::Bluetooth && m.bt != BtLink::Connected) strcpy(st, "NO PHONE");
  statusBar(g, m, st);

  if (m.source == Source::Bluetooth && m.bt != BtLink::Connected) {
    textC(g, 14, "Pair your phone with");
    textC(g, 25, m.title, 2);
    char dots[4] = "...";
    dots[(m.nowMs / 400) % 4] = 0;
    char w[24];
    snprintf(w, sizeof w, "Waiting%-3s", dots);
    textC(g, 44, w);
    footer(g, "D source      * menu");
    return;
  }

  drawTitle(g, m, 13);
  g.fillRect(0, 30, W, 10, 0);        // clean edge under a scrolling title
  char l2[22];
  strncpy(l2, m.line2, 21); l2[21] = 0;
  text(g, 0, 31, l2);
  if (m.source == Source::SdCard && m.durMs) {
    g.drawFastHLine(0, 43, W, 1);
    int16_t pw = (int16_t)((uint64_t)m.posMs * W / m.durMs);
    g.fillRect(0, 42, pw, 3, 1);
  }
  volumeRow(g, m, 47);
}

static void levels(Adafruit_GFX& g, const UiModel& m) {
  statusBar(g, m, "LEVEL");
  const int16_t bx = 8, bw = 119;
  text(g, 0, 13, "L");
  text(g, 0, 21, "R");
  g.fillRect(bx, 13, (int16_t)(m.peakL * bw / 255), 6, 1);
  g.fillRect(bx, 21, (int16_t)(m.peakR * bw / 255), 6, 1);
  g.drawFastVLine(bx + m.holdL * bw / 255, 12, 8, 1);
  g.drawFastVLine(bx + m.holdR * bw / 255, 20, 8, 1);
  // history, oldest on the left, 64 columns x 2 px, 30 px tall
  for (int i = 0; i < 64; i++) {
    uint8_t v = m.hist[(m.histHead + i) & 63];
    int16_t h = v * 30 / 255;
    if (h) g.fillRect(i * 2, 61 - h + 1, 2, h, 1);
  }
  g.drawFastHLine(0, 62, W, 1);
  if (m.play != PlayState::Playing) textC(g, 40, "no signal");
}

static void list(Adafruit_GFX& g, const UiModel& m, const char* foot) {
  statusBar(g, m, m.listTitle);
  for (uint8_t r = 0; r < ROWS_VISIBLE; r++) {
    uint8_t i = m.top + r;
    if (i >= m.rowCount) break;
    int16_t y = ROW_Y0 + r * ROW_H;
    bool sel = (i == m.cursor);
    uint16_t c = sel ? 0 : 1;
    if (sel) g.fillRect(0, y - 1, 124, ROW_H, 1);
    if (m.rows[i].marker) g.fillRect(2, y + 2, 3, 3, c);
    text(g, 8, y, m.rows[i].label, 1, c);
    if (m.rows[i].value[0]) textR(g, 121, y, m.rows[i].value, 1, c);
  }
  if (m.rowCount > ROWS_VISIBLE) {  // scrollbar, x 126..127
    int16_t trackH = ROW_H * ROWS_VISIBLE;
    int16_t th = trackH * ROWS_VISIBLE / m.rowCount;
    int16_t ty = ROW_Y0 - 1 + (trackH - th) * m.top / (m.rowCount - ROWS_VISIBLE);
    for (int16_t y = ROW_Y0 - 1; y < ROW_Y0 - 1 + trackH; y += 2) g.drawPixel(127, y, 1);
    g.fillRect(126, ty, 2, th, 1);
  }
  footer(g, foot);
}

static void waveIcon(Adafruit_GFX& g, int16_t x, int16_t y, Wave w) {
  // one cycle, 24 px wide, 8 px tall
  int16_t py = 0;
  for (int16_t i = 0; i < 24; i++) {
    int16_t v;  // 0..7, 0 = top
    switch (w) {
      case Wave::Sine: {
        static const uint8_t s[24] = {4,3,2,1,1,0,0,0,1,1,2,3,4,5,6,6,7,7,7,6,6,5,4,4};
        v = s[i]; break;
      }
      case Wave::Square: v = i < 12 ? 0 : 7; break;
      case Wave::Saw: v = 7 - (i * 8 / 24); break;
      default: v = i < 12 ? 7 - i * 7 / 11 : (i - 12) * 7 / 11; break;
    }
    if (i) g.drawLine(x + i - 1, y + py, x + i, y + v, 1);
    py = v;
  }
}

static void synth(Adafruit_GFX& g, const UiModel& m) {
  statusBar(g, m, kWaveNames[(int)m.wave]);
  text(g, 0, 12, "NOTE");
  char n[6];
  if (m.synthNote >= 0) snprintf(n, sizeof n, "%s%u", kNoteNames[m.synthNote], m.octave);
  else strcpy(n, "--");
  text(g, 0, 21, n, 3);
  char o[8];
  snprintf(o, sizeof o, "OCT %u", m.octave);
  text(g, 0, 45, o);
  waveIcon(g, 40, 45, m.wave);

  // mini map of the 12 note keys, 3 columns x 4 rows like the keypad (x 95..127, y 12..51)
  for (int r = 0; r < 4; r++) {
    for (int c = 0; c < 3; c++) {
      int keyIndex = r * 4 + c;   // matrix index (row * 4 + col)
      int semi;
      if (m.layoutPhone) semi = r * 3 + c;          // 1 2 3 / 4 5 6 / 7 8 9 / * 0 #  = C..B going down
      else semi = (3 - r) * 3 + c;                  // * 0 # = C C# D ... 1 2 3 = A A# B (rising)
      bool sharp = (semi == 1 || semi == 3 || semi == 6 || semi == 8 || semi == 10);
      bool held = (keyIndex == m.synthKeyIndex);
      int16_t x = 95 + c * 11, y = 12 + r * 10;
      bool filled = sharp != held;
      if (filled) g.fillRect(x, y, 10, 9, 1);
      else g.drawRect(x, y, 10, 9, 1);
      if (!sharp) {
        char l[2] = {kNoteNames[semi][0], 0};
        text(g, x + 3, y + 1, l, 1, filled ? 0 : 1);
      }
    }
  }
  if (m.shiftHeld) {
    char f[22];
    snprintf(f, sizeof f, "D+A/B volume   %2u/%u", m.volStep, m.volMax);
    footer(g, f);
  } else {
    footer(g, "A/B oct C wave hold D");
  }
}

static void boot(Adafruit_GFX& g, const UiModel& m) {
  (void)m;
  textC(g, 18, "FR4 DECK", 2);
  textC(g, 40, MODEL_NAME);
  textR(g, 127, 56, FW_VERSION);
}

static void shutdownScreen(Adafruit_GFX& g, const UiModel& m) {
  (void)m;
  textC(g, 12, "Battery empty", 1);
  textC(g, 28, "Charge with USB-C", 1);
  textC(g, 44, "Turning off", 1);
}

// ---------------------------------------------------------------- overlays
static void box(Adafruit_GFX& g, int16_t x, int16_t y, int16_t w, int16_t h) {
  g.fillRect(0, CONTENT_Y - 1, W, y + h + 1 - (CONTENT_Y - 1), 0);  // clear content above and around the box
  g.drawRect(x, y, w, h, 1);
}

static void volumeHud(Adafruit_GFX& g, const UiModel& m) {
  box(g, 4, 14, 120, 36);
  text(g, 10, 18, "VOLUME");
  if (m.muted) {
    text(g, 40, 30, "MUTED", 2);
    return;
  }
  char n[4];
  snprintf(n, sizeof n, "%u", m.volStep);
  text(g, 10, 30, n, 2);
  for (int i = 0; i < m.volMax; i++) {
    int16_t sx = 40 + i * 4;
    if (i < m.volStep) g.fillRect(sx, 30, 3, 14, 1);
    else g.drawFastHLine(sx, 43, 3, 1);
  }
  char lim[10];
  snprintf(lim, sizeof lim, "of %u", m.volMax);
  textR(g, 118, 18, lim);
}

static void toast(Adafruit_GFX& g, const UiModel& m) {
  box(g, 4, 18, 120, 28);
  textC(g, 23, m.toast1);
  textC(g, 34, m.toast2);
}

static void hintBar(Adafruit_GFX& g, const UiModel& m) {
  if (m.source == Source::Synth) return;
  footer(g, "5 play 4/6 skip *menu");
}

// ---------------------------------------------------------------- entry
void uiDraw(Adafruit_GFX& g, const UiModel& m) {
  g.fillScreen(0);
  g.setTextWrap(false);
  switch (m.screen) {
    case Screen::Boot: boot(g, m); return;
    case Screen::Shutdown: shutdownScreen(g, m); return;
    case Screen::NowPlaying: nowPlaying(g, m); break;
    case Screen::Levels: levels(g, m); break;
    case Screen::Menu:
    case Screen::Settings: list(g, m, "2/8 move 5 ok 4 back"); break;
    case Screen::SourcePicker: list(g, m, "D/8 next 5 ok 4 back"); break;
    case Screen::Synth: synth(g, m); break;
  }
  if (m.hintBar) hintBar(g, m);
  if (m.volHud) volumeHud(g, m);
  if (m.toastOn) toast(g, m);
}
