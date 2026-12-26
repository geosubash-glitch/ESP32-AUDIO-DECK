// FR4 Deck v2 - plain data the screens are drawn from. No Arduino or hardware code here,
// so ui_draw.cpp can also be compiled on a PC to render the screen PNGs in the spec.
#pragma once
#include <stdint.h>

enum class Source : uint8_t { Bluetooth = 0, SdCard = 1, Synth = 2 };
enum class Screen : uint8_t { Boot, NowPlaying, Levels, Menu, Settings, SourcePicker, Synth, Shutdown };
enum class PlayState : uint8_t { Stopped, Playing, Paused };
enum class BtLink : uint8_t { Off, Waiting, Connected };
enum class Wave : uint8_t { Sine = 0, Square, Saw, Triangle, Count };

#define UI_MAX_ROWS 10

struct MenuRow {
  char label[18];
  char value[8];     // right-aligned value, empty if none
  bool marker;       // shows a small square (current source)
};

struct UiModel {
  uint32_t nowMs = 0;
  Screen screen = Screen::Boot;
  Source source = Source::Bluetooth;
  uint8_t ox = 0;               // burn-in shift for the status bar (0..1 px)

  // status bar
  int8_t battPct = -1;          // -1 = unknown (no sense pin)
  bool battLow = false;
  bool charging = false;
  bool charged = false;
  bool locked = false;

  // player
  PlayState play = PlayState::Stopped;
  BtLink bt = BtLink::Waiting;
  char title[64] = "";
  char line2[40] = "";          // artist (BT) or "Track 3 of 24" (SD)
  uint32_t posMs = 0, durMs = 0; // SD only; durMs = 0 hides the progress line
  uint8_t volStep = 8;
  uint8_t volMax = 20;
  bool muted = false;
  uint32_t titleSinceMs = 0;    // when the title last changed (scroll pause)

  // levels (0..255, pre-volume signal peak)
  uint8_t peakL = 0, peakR = 0, holdL = 0, holdR = 0;
  uint8_t hist[64] = {0};
  uint8_t histHead = 0;

  // menu / settings / source picker
  const char* listTitle = "";
  MenuRow rows[UI_MAX_ROWS];
  uint8_t rowCount = 0, cursor = 0, top = 0;

  // synth
  int8_t synthNote = -1;        // semitone 0..11 sounding, -1 none
  int8_t synthKeyIndex = -1;    // matrix index of held note key, for the mini map
  uint8_t octave = 4;
  Wave wave = Wave::Square;
  bool layoutPhone = false;
  bool shiftHeld = false;       // D held in synth

  // overlays
  bool toastOn = false;
  char toast1[22] = "", toast2[22] = "";
  bool volHud = false;
  bool hintBar = false;         // footer shows key hints instead of info
};

extern const char* const kWaveNames[];
extern const char* const kNoteNames[];
