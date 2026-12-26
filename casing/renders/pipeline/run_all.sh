#!/bin/sh
# full render queue: device stills, the three videos, then the PCB stills
cd "$(dirname "$0")"
SPP=${SPP:-128}
blender -b ../blend/device_stills.blend --python 04_render.py -- ../device --samples $SPP 2>&1 | grep -E "FRAME|DENOISE|TIMES"
./06_video.sh device_exploded "1,25-84,85,109-156,157" 168 24 84
./06_video.sh device_turntable "1-144" 144 24 1
./06_video.sh pcb_turntable "1-144" 144 24 1
blender -b ../blend/pcb_front_stills.blend --python 04_render.py -- ../pcb --samples $SPP 2>&1 | grep -E "FRAME|DENOISE|TIMES"
blender -b ../blend/pcb_back_stills.blend --python 04_render.py -- ../pcb --samples $SPP 2>&1 | grep -E "FRAME|DENOISE|TIMES"
