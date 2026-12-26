#!/bin/sh
# the three videos (16 spp + OIDN keeps a 1080 x 1080 frame near 20 s on a shared 4-core CPU)
cd "$(dirname "$0")"
VSPP=${VSPP:-16}
./06_video.sh device_exploded "1,25-84,85,109-156,157" 168 $VSPP 84
./06_video.sh device_turntable "1-144" 144 $VSPP 1
./06_video.sh pcb_turntable "1-144" 144 $VSPP 1
