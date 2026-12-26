// FR4 Deck v2 - key matrix scanner (own FreeRTOS task, 1 kHz) and key events.
// Replaces the Keypad library: loop() is blocked ~25 ms by every OLED flush, which is too slow
// for synth notes (HF-49: key-to-sound <= 10 ms).
#pragma once
#include <Arduino.h>

enum class KeyEv : uint8_t {
  Down,      // debounced press
  Up,        // release; heldMs says how long
  Long,      // held KEY_LONG_MS (600 ms)
  Hold,      // held KEY_HOLD_MS (1000 ms)
  Repeat     // every KEY_REPEAT_RATE_MS after KEY_REPEAT_DELAY_MS
};

struct KeyEvent {
  KeyEv type;
  char key;          // legend: '0'-'9', '*', '#', 'A'-'D'
  uint8_t index;     // matrix index row*4+col
  uint16_t heldMs;
};

// Called from the scanner task on every debounced Down/Up, before the event is queued.
// Used by the synth for minimum latency. Must be short and must not block.
typedef void (*KeyFastHook)(uint8_t index, char key, bool down);

void keysBegin(KeyFastHook hook);
bool keysPoll(KeyEvent& ev);       // non-blocking, from loop()
bool keyIsDown(char key);
uint16_t keysDownMask();
