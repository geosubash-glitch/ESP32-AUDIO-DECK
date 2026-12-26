// FR4 Deck v2 firmware proposal. See README.md in this folder and
// docs/20-interaction/interaction-spec.md for the behaviour it implements.
// Board: ESP32 Dev Module, Partition Scheme: Huge APP (3MB No OTA/1MB SPIFFS).
#include "app.h"

void setup() { appSetup(); }
void loop() { appLoop(); }
