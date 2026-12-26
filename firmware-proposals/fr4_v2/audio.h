// FR4 Deck v2 - audio: one output path for all sources (HF-30).
//
//   A2DP sink     -> btPort  -.
//   SD WAV reader -> sdPort  --+-> active-source gate -> level meter -> volume/ramp -> I2S -> PCM5102A
//   synth         -> synPort -'

//
// The Bluetooth stack stays up in every mode (no a2dp end()/start() cycles; v1 never restarted
// A2DP after SD mode). Inactive sources are gated: their data is dropped.
#pragma once
#include <Arduino.h>
#include "ui_model.h"

enum class SdStatus : uint8_t { Unknown, NoCard, NoFiles, Ready };

enum class AudioEvType : uint8_t {
  BtLinkChanged,      // a = BtLink
  BtPlayChanged,      // a = PlayState
  BtMetaChanged,
  BtRemoteVolume,     // a = 0..127 from the phone
  BtStartedInactive,  // phone started streaming while another source is active
  SdMounted,          // a = SdStatus
  SdTrackChanged,
  SdEnded,            // last track finished, list rewound and paused
  SdError,            // a = 1 card removed / read error, 2 no playable WAV
};
struct AudioEvent { AudioEvType type; int a; };

void audioBegin(const char* btName);
bool audioPollEvent(AudioEvent& e);

// sources
void audioSelect(Source s);           // fade out, AUDIO_EN low, reconfigure I2S, AUDIO_EN high
Source audioSource();

// volume (applies to every source)
void audioSetVolume(uint8_t step, bool muted);   // step 0..VOL_STEPS, smooth change
void audioRampFromMute();                         // 0 -> current target over VOL_RAMP_MS (HF-32)
void audioMuteHard();                             // AUDIO_EN low (before sleep)
uint8_t avrcFromStep(uint8_t step);
uint8_t stepFromAvrc(int v);

// level meter, 0..255 peak since last call, measured BEFORE volume
void audioTakePeaks(uint8_t& l, uint8_t& r);

// Bluetooth
BtLink btLink();
PlayState btPlay();
void btCopyMeta(char* title, size_t tn, char* artist, size_t an);
void btPlayPause();
void btPause();
void btNext();
void btPrev();
void btDisconnect();
void btReconnect();
void btSendVolume(uint8_t avrc);

// SD card (commands run in the audio task)
void sdEnter();                       // mount if needed; result as SdMounted event
void sdPlayPause();
void sdPause();
void sdNext();
void sdPrev();                        // HF-38: <= 3 s in -> previous, else restart
void sdSeek(int32_t deltaMs);
struct SdInfo { PlayState play; int index; int count; uint32_t posMs; uint32_t durMs; char title[64]; };
void sdGetInfo(SdInfo& out);
SdStatus sdStatus();
