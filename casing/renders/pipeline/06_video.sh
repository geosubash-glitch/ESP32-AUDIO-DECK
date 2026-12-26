#!/bin/sh
# render an animation .blend to MP4 (H.264, yuv420p, CRF 18) + poster frame
# usage: 06_video.sh <name> <frames-to-render> <total-frames> [spp] [poster-frame]
#   frames-to-render: e.g. "1-144" or "1,25-84,85,109-156,157" (hold frames are identical,
#   so only the first of each hold is rendered and copied forward)
set -e
cd "$(dirname "$0")"
NAME=$1; FR=$2; TOTAL=$3; SPP=${4:-24}; POSTER=${5:-1}
TMP=../work/frames/$NAME; OUT=../video
mkdir -p $TMP $OUT
# skip frames already rendered (resume after an interruption)
LIST=$(python3 - "$FR" "$TMP" <<'PY'
import sys, os
fr, tmp = sys.argv[1], sys.argv[2]
want = []
for p in fr.split(","):
    a, _, b = p.partition("-"); want += list(range(int(a), int(b or a) + 1))
todo = [f for f in want if not os.path.exists(f"{tmp}/f_{f:04d}.png")]
print(",".join(map(str, todo)))
PY
)
if [ -n "$LIST" ]; then
  blender -b ../blend/$NAME.blend --python 04_render.py -- $TMP --frames "$LIST" --samples $SPP --prefix f --png8 2>&1 | grep -E "FRAME|DENOISE|TIMES"
fi
python3 - "$TMP" "$TOTAL" <<'PY'
import sys, os, shutil
tmp, total = sys.argv[1], int(sys.argv[2])
last = None
for f in range(1, total + 1):
    p = f"{tmp}/f_{f:04d}.png"
    if os.path.exists(p): last = p
    elif last: shutil.copy(last, p)
PY
ffmpeg -y -loglevel error -framerate 24 -i $TMP/f_%04d.png -frames:v $TOTAL -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -movflags +faststart $OUT/$NAME.mp4
cp $TMP/f_$(printf %04d $POSTER).png $OUT/${NAME}_poster.png
echo "VIDEO $OUT/$NAME.mp4"
