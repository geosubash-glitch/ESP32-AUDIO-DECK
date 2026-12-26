#!/bin/sh
# quick look: render front/back of a board to PNG in the scratch dir given as $2
PCB=$1; OUT=$2; mkdir -p $OUT
kicad-cli pcb export svg -o $OUT/b.svg -l B.Cu,B.Fab,B.SilkS,Edge.Cuts --page-size-mode 2 --exclude-drawing-sheet -m $PCB >/dev/null
kicad-cli pcb export svg -o $OUT/f.svg -l F.Cu,F.Fab,F.SilkS,Edge.Cuts --page-size-mode 2 --exclude-drawing-sheet $PCB >/dev/null
for s in b f; do
  echo "<html><body style='margin:0;background:#fff'><img src='$s.svg' style='width:1000px'></body></html>" > $OUT/$s.html
  google-chrome --headless --no-sandbox --disable-gpu --hide-scrollbars --screenshot=$OUT/$s.png --window-size=1000,1590 $OUT/$s.html >/dev/null 2>&1
done
