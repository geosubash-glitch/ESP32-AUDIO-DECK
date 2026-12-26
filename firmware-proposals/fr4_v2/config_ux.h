// FR4 Deck v2 - interaction constants. Each value cites the HF requirement it implements
// (docs/20-interaction/hf-requirements.md). Values marked ASSUMPTION need a hardware test.
#pragma once
#include <stdint.h>

#define FW_VERSION          "2.0.0-proposal"
#define BT_DEVICE_NAME      "FR4 Deck"     // ASSUMPTION: owner to confirm (v1 used "ESP32_Audio_Deck")
#define MODEL_NAME          "DAP-ESP32-M16" // from the owner's product label

// ---- Keys (HF-27, HF-28, HF-29) ----
#define KEY_SCAN_PERIOD_MS      1      // scanner task period
#define KEY_DEBOUNCE_SCANS      3      // equal consecutive scans to accept a change (~3 ms; covers GPIO39 glitch)
#define KEY_LONG_MS             600    // ordinary long-press (seek)
#define KEY_HOLD_MS             1000   // lock, synth exit
#define KEY_REPEAT_DELAY_MS     500    // volume / list repeat
#define KEY_REPEAT_RATE_MS      120

// ---- Volume (HF-30..34) ----
#define VOL_STEPS               20     // 2 dB per step, step 20 = 0 dB digital, step 1 = -38 dB, 0 = mute
#define VOL_DB_PER_STEP         2
#define VOL_BOOT_CAP            10     // boot / connect: last used, capped here (-20 dB). ASSUMPTION until dBA calibration (HF-35)
#define VOL_WARN_ABOVE          15     // going above needs a second A press within VOL_CONFIRM_MS. ASSUMPTION (HF-33)
#define VOL_CONFIRM_MS          2000
#define VOL_RAMP_MS             400    // ramp from mute (HF-32)
#define VOL_FAST_FADE_MS        80     // fade out before a source switch / pause

// ---- Screen (HF-17, HF-18, HF-25) ----
#define SCREEN_DIM_MS_DEFAULT   20000
#define SCREEN_OFF_MS_DEFAULT   60000
#define TOAST_MS                2000
#define VOLUME_HUD_MS           1200
#define BURNIN_SHIFT_MS         180000 // status bar moves 1 px every 3 min
#define TITLE_SCROLL_PX_S       30     // HF-47
#define TITLE_SCROLL_PAUSE_MS   1500
#define UI_FRAME_MS             50     // max 20 fps redraw (an SH1106 flush at 400 kHz is ~25 ms)

// ---- Player (HF-38) ----
#define PREV_RESTART_MS         3000
#define SEEK_STEP_MS            5000
#define SOURCE_PICKER_MS        4000   // source picker closes itself if nothing is chosen

// ---- Battery (HF-44), thresholds from pcb-electrical ----
#define VBAT_WARN_MV            3450   // "Battery low" (LDO dropout starts ~3.45 V at 150 mA)
#define VBAT_SHUTDOWN_MV        3300   // save and deep sleep
#define VBAT_HYST_MV            50
#define VBAT_SAMPLE_MS          1000
#define VBAT_WARN_REPEAT_MS     300000

// ---- Synth (HF-48..51) ----
#define SYNTH_SAMPLE_RATE       44100
#define SYNTH_BLOCK_FRAMES      64     // 1.45 ms per render block
#define SYNTH_DMA_COUNT         3      // 3 x 64 frames = 4.35 ms DMA queue (HF-49/50). Was 4: the queue stays full while the writer blocks, so it adds its whole length. Check for clicks (test T9)
#define SYNTH_DMA_FRAMES        64
#define SYNTH_ATTACK_MS         3
#define SYNTH_RELEASE_MS        60
#define SYNTH_OCT_MIN           1
#define SYNTH_OCT_MAX           7
#define SYNTH_OCT_DEFAULT       4

// ---- Player I2S buffers (BT / SD). 8 x 256 frames = 46 ms at 44.1 kHz ----
#define PLAYER_DMA_COUNT        8
#define PLAYER_DMA_FRAMES       256

// ---- Buzzer sound vocabulary (HF-22) ----
#define TICK_MS                 18
