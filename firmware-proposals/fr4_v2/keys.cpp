#include "keys.h"
#include "config_pins.h"
#include "config_ux.h"

static const uint8_t kCols[4] = KEY_COLS_PINS;
static const uint8_t kRows[4] = KEY_ROWS_PINS;
static const char kLegend[4][4] = KEY_LEGEND;

static QueueHandle_t sQueue;
static KeyFastHook sHook;
static volatile uint16_t sStable;      // debounced state, bit = row*4+col

static uint16_t scanRaw() {
  uint16_t m = 0;
  for (uint8_t c = 0; c < 4; c++) {
    pinMode(kCols[c], OUTPUT);
    digitalWrite(kCols[c], LOW);
    delayMicroseconds(10);              // settle: pcb-electrical estimates tau ~0.3 us
    for (uint8_t r = 0; r < 4; r++) {
      if (digitalRead(kRows[r]) == LOW) m |= (1u << (r * 4 + c));
    }
    pinMode(kCols[c], INPUT);           // high-Z, not driven HIGH (diode matrix)
  }
  return m;
}

static void push(KeyEv t, uint8_t i, uint16_t held) {
  KeyEvent e{t, kLegend[i / 4][i % 4], i, held};
  xQueueSend(sQueue, &e, 0);            // drop if full rather than block the scanner
}

static void scanTask(void*) {
  uint16_t last = 0;
  uint8_t sameCount = 0;
  uint32_t downAt[16] = {0};
  uint8_t fired[16] = {0};              // bit0 long, bit1 hold
  uint32_t nextRepeat[16] = {0};
  TickType_t wake = xTaskGetTickCount();
  for (;;) {
    uint16_t raw = scanRaw();
    if (raw == last) {
      if (sameCount < 255) sameCount++;
    } else {
      sameCount = 0;
      last = raw;
    }
    uint32_t now = millis();
    if (sameCount == KEY_DEBOUNCE_SCANS && raw != sStable) {
      uint16_t changed = raw ^ sStable;
      sStable = raw;
      for (uint8_t i = 0; i < 16; i++) {
        if (!(changed & (1u << i))) continue;
        bool down = raw & (1u << i);
        char k = kLegend[i / 4][i % 4];
        if (sHook) sHook(i, k, down);
        if (down) {
          downAt[i] = now;
          fired[i] = 0;
          nextRepeat[i] = now + KEY_REPEAT_DELAY_MS;
          push(KeyEv::Down, i, 0);
        } else {
          uint32_t held = now - downAt[i];
          push(KeyEv::Up, i, held > 65535 ? 65535 : (uint16_t)held);
        }
      }
    }
    // timed events for keys being held
    uint16_t s = sStable;
    for (uint8_t i = 0; s && i < 16; i++) {
      if (!(s & (1u << i))) continue;
      uint32_t held = now - downAt[i];
      if (!(fired[i] & 1) && held >= KEY_LONG_MS) { fired[i] |= 1; push(KeyEv::Long, i, held); }
      if (!(fired[i] & 2) && held >= KEY_HOLD_MS) { fired[i] |= 2; push(KeyEv::Hold, i, held); }
      if ((int32_t)(now - nextRepeat[i]) >= 0) {
        nextRepeat[i] = now + KEY_REPEAT_RATE_MS;
        push(KeyEv::Repeat, i, held);
      }
    }
    vTaskDelayUntil(&wake, pdMS_TO_TICKS(KEY_SCAN_PERIOD_MS));
  }
}

void keysBegin(KeyFastHook hook) {
  sHook = hook;
  for (uint8_t c = 0; c < 4; c++) pinMode(kCols[c], INPUT);
  for (uint8_t r = 0; r < 4; r++) pinMode(kRows[r], KEY_ROWS_INTERNAL_PULLUP ? INPUT_PULLUP : INPUT);
  sQueue = xQueueCreate(32, sizeof(KeyEvent));
  // Core 1, above loop() (priority 1) so OLED flushes cannot delay scanning.
  xTaskCreatePinnedToCore(scanTask, "keys", 3072, nullptr, 4, nullptr, 1);
}

bool keysPoll(KeyEvent& ev) { return xQueueReceive(sQueue, &ev, 0) == pdTRUE; }

bool keyIsDown(char key) {
  for (uint8_t i = 0; i < 16; i++)
    if (kLegend[i / 4][i % 4] == key) return sStable & (1u << i);
  return false;
}

uint16_t keysDownMask() { return sStable; }
