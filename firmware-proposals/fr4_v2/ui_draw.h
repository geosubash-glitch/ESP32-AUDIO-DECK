#pragma once
#include <Adafruit_GFX.h>
#include "ui_model.h"

// Screen grid (128 x 64), used by every screen:
//   status bar  y 0..8  (separator line at y 10)
//   content     y 12..53
//   footer      y 56..63 (separator line at y 54), only on list / synth screens and the hint bar
namespace ui {
constexpr int16_t W = 128, H = 64;
constexpr int16_t STATUS_LINE_Y = 10;
constexpr int16_t CONTENT_Y = 12;
constexpr int16_t FOOTER_LINE_Y = 54;
constexpr int16_t FOOTER_Y = 56;
constexpr int16_t ROW_Y0 = 13, ROW_H = 10, ROWS_VISIBLE = 4;
}

void uiDraw(Adafruit_GFX& g, const UiModel& m);
