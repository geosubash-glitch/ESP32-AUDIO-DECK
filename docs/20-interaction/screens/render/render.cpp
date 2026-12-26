#include <Adafruit_GFX.h>
#include "ui_draw.h"
#include <stdio.h>
static void dump(GFXcanvas1& c, const char* path) {
  FILE* f = fopen(path, "wb"); fprintf(f, "P1\n128 64\n");
  for (int y = 0; y < 64; y++) { for (int x = 0; x < 128; x++) fputc(c.getPixel(x, y) ? '1' : '0', f); fputc('\n', f); }
  fclose(f);
}
static void row(UiModel& m, int i, const char* l, const char* v, bool mk = false) {
  strcpy(m.rows[i].label, l); strcpy(m.rows[i].value, v); m.rows[i].marker = mk;
}
int main(int argc, char** argv) {
  const char* dir = argc > 1 ? argv[1] : ".";
  char p[256];
  GFXcanvas1 c(128, 64);
  auto out = [&](const char* name, UiModel& m) { uiDraw(c, m); snprintf(p, sizeof p, "%s/%s.pbm", dir, name); dump(c, p); };
  UiModel base; base.nowMs = 1000; base.battPct = 80; base.volStep = 8;
  { UiModel m = base; m.screen = Screen::Boot; out("01-boot", m); }
  { UiModel m = base; m.screen = Screen::NowPlaying; m.bt = BtLink::Waiting; strcpy(m.title, "FR4 Deck"); out("02-bt-pairing", m); }
  { UiModel m = base; m.screen = Screen::NowPlaying; m.bt = BtLink::Connected; m.play = PlayState::Playing; strcpy(m.title, "Song title"); strcpy(m.line2, "Artist name"); out("03-bt-playing", m); }
  { UiModel m = base; m.screen = Screen::NowPlaying; m.source = Source::SdCard; m.play = PlayState::Paused; strcpy(m.title, "Long track name scrolling"); strcpy(m.line2, "Track 3 of 24"); m.posMs = 83000; m.durMs = 250000; m.nowMs = 3000; m.titleSinceMs = 0; m.volStep = 12; out("04-sd-paused", m); }
  { UiModel m = base; m.screen = Screen::Levels; m.play = PlayState::Playing; m.bt = BtLink::Connected; m.peakL = 200; m.peakR = 170; m.holdL = 220; m.holdR = 190;
    for (int i = 0; i < 64; i++) m.hist[i] = (uint8_t)(120 + 100 * sin(i * 0.4) * cos(i * 0.13)); out("05-levels", m); }
  { UiModel m = base; m.screen = Screen::Menu; m.listTitle = "MENU"; row(m,0,"Bluetooth","",true); row(m,1,"SD card",""); row(m,2,"Synth",""); row(m,3,"Disconnect phone",""); row(m,4,"Screen off",""); row(m,5,"Settings",">"); m.rowCount = 6; m.cursor = 1; m.top = 0; out("06-menu", m); }
  { UiModel m = base; m.screen = Screen::Settings; m.listTitle = "SETTINGS"; row(m,0,"Key clicks","On"); row(m,1,"Volume limit","20"); row(m,2,"Brightness","Mid"); row(m,3,"Screen dim","20s"); row(m,4,"Screen off","60s"); row(m,5,"Note layout","Rising"); row(m,6,"About",""); m.rowCount = 7; m.cursor = 4; m.top = 2; out("07-settings", m); }
  { UiModel m = base; m.screen = Screen::SourcePicker; m.listTitle = "SOURCE"; row(m,0,"Bluetooth","now",true); row(m,1,"SD card",""); row(m,2,"Synth",""); m.rowCount = 3; m.cursor = 1; out("08-source-picker", m); }
  { UiModel m = base; m.screen = Screen::Synth; m.source = Source::Synth; m.synthNote = 1; m.synthKeyIndex = 13; m.octave = 4; m.wave = Wave::Square; out("09-synth", m); }
  { UiModel m = base; m.screen = Screen::Synth; m.source = Source::Synth; m.shiftHeld = true; m.wave = Wave::Saw; m.volStep = 9; out("10-synth-shift", m); }
  { UiModel m = base; m.screen = Screen::NowPlaying; m.bt = BtLink::Connected; m.play = PlayState::Playing; strcpy(m.title, "Song title"); strcpy(m.line2, "Artist name"); m.volHud = true; m.volStep = 9; out("11-volume-hud", m); }
  { UiModel m = base; m.screen = Screen::NowPlaying; m.bt = BtLink::Connected; m.play = PlayState::Playing; strcpy(m.title, "Song title"); m.volStep = 15; m.toastOn = true; strcpy(m.toast1, "Loud. Press A again"); strcpy(m.toast2, "to go above 15"); out("12-volume-warning", m); }
  { UiModel m = base; m.screen = Screen::NowPlaying; m.bt = BtLink::Connected; m.play = PlayState::Playing; strcpy(m.title, "Song title"); m.locked = true; m.toastOn = true; strcpy(m.toast1, "Keys locked"); strcpy(m.toast2, "Hold * to unlock"); out("13-locked", m); }
  { UiModel m = base; m.screen = Screen::NowPlaying; m.source = Source::SdCard; m.play = PlayState::Stopped; m.toastOn = true; strcpy(m.toast1, "No SD card"); strcpy(m.toast2, "Insert card, press D"); out("14-no-sd", m); }
  { UiModel m = base; m.screen = Screen::NowPlaying; m.bt = BtLink::Connected; m.play = PlayState::Paused; strcpy(m.title, "Song title"); m.battPct = 4; m.battLow = true; m.nowMs = 0; m.toastOn = true; strcpy(m.toast1, "Battery low"); strcpy(m.toast2, "Charge soon"); out("15-battery-low", m); }
  { UiModel m = base; m.screen = Screen::NowPlaying; m.bt = BtLink::Connected; m.play = PlayState::Playing; strcpy(m.title, "Song title"); strcpy(m.line2, "Artist name"); m.charging = true; m.hintBar = true; out("16-charging-hints", m); }
  { UiModel m = base; m.screen = Screen::Shutdown; out("17-shutdown", m); }
  return 0;
}
