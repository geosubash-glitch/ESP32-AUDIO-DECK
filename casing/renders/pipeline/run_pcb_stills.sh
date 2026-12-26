#!/bin/sh
# rebuild + render all PCB stills at final size (2400 px long side, 128 spp + OIDN)
set -e
cd "$(dirname "$0")"
OUT=../pcb
SPP=${SPP:-128}
for o in front back; do blender -b --python 03_pcb_scene.py -- $o 2>&1 | grep -E "SAVED|Error|Traceback"; done
blender -b ../blend/pcb_front_stills.blend --python 04_render.py -- $OUT --samples $SPP 2>&1 | grep -E "FRAME|DENOISE|TIMES"
blender -b ../blend/pcb_back_stills.blend --python 04_render.py -- $OUT --samples $SPP 2>&1 | grep -E "FRAME|DENOISE|TIMES"
