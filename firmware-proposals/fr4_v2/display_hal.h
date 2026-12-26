// FR4 Deck v2 - thin wrapper so the same UI runs on the 1.3" SH1106 (v2 PCB) and the
// 0.96" SSD1306 (v1 perfboard). Both drivers are Adafruit_GFX subclasses.
#pragma once
#include <Wire.h>
#include "config_pins.h"
#if DISPLAY_SH1106
  #include <Adafruit_SH110X.h>
  typedef Adafruit_SH1106G OledDriver;
#else
  #include <Adafruit_SSD1306.h>
  typedef Adafruit_SSD1306 OledDriver;
#endif

class Oled {
 public:
  // 400 kHz before and after each transfer (the SH110X default drops to 100 kHz after a flush)
  Oled() : d(128, 64, &Wire, -1, 400000, 400000) {}
  bool begin() {
    Wire.begin(PIN_OLED_SDA, PIN_OLED_SCL, 400000);
#if DISPLAY_SH1106
    return d.begin(OLED_ADDR, true);
#else
    return d.begin(SSD1306_SWITCHCAPVCC, OLED_ADDR);
#endif
  }
  Adafruit_GFX& gfx() { return d; }
  void show() { d.display(); }
  void power(bool on) { cmd(on ? 0xAF : 0xAE); }       // same opcodes on SSD1306 and SH1106
  void contrast(uint8_t c) { cmd(0x81); cmd(c); }
 private:
  void cmd(uint8_t c) {
#if DISPLAY_SH1106
    d.oled_command(c);
#else
    d.ssd1306_command(c);
#endif
  }
  OledDriver d;
};
