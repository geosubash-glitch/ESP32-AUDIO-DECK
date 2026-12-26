// FR4 Deck v2 - monophonic synth (HF-48..51). Rendered in the audio task, notes set from the
// key scanner task (last-note priority, legato when keys overlap).
#pragma once
#include <stdint.h>
#include "ui_model.h"

void synthReset();
void synthNoteOn(uint8_t semitone, uint8_t keyIndex);
void synthNoteOff(uint8_t semitone);
void synthAllOff();
void synthSetOctave(uint8_t oct);
void synthSetWave(Wave w);
int8_t synthSounding();        // semitone 0..11 or -1
int8_t synthKeyIndex();        // matrix index of the sounding key or -1
// Renders n stereo frames (int16 L,R interleaved) at SYNTH_SAMPLE_RATE.
void synthRender(int16_t* out, int n);
// Matrix index (row*4+col) -> semitone for the current layout, -1 if the key is not a note key.
int8_t synthSemitoneForKey(uint8_t index, bool phoneLayout);
