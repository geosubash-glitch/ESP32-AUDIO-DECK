#!/usr/bin/python3
"""Step 1: pull everything the renderer needs out of the KiCad board.

Writes into casing/renders/work/:
  layer_<name>.png   8-bit masks of each layer at PX_PER_MM, cropped to the board (white = present)
  board.json         outline polygon, drills, footprints (position, rotation, side, 3D model + transform)

Run with the system python (pcbnew lives there):  /usr/bin/python3 01_export_kicad.py [board.kicad_pcb]
"""
import os, sys, re, json, subprocess, tempfile
import pcbnew
import cairosvg
from PIL import Image
import io

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
PCB = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "hardware", "kicad", "fr4-deck-placed.kicad_pcb")
WORK = os.path.join(ROOT, "casing", "renders", "work")
PX_PER_MM = float(os.environ.get("PX_PER_MM", "40"))
os.makedirs(WORK, exist_ok=True)

LAYERS = ["F.Cu", "B.Cu", "F.Mask", "B.Mask", "F.SilkS", "B.SilkS", "F.Paste", "B.Paste", "Edge.Cuts"]


def mm(v):
    return pcbnew.ToMM(v)


board = pcbnew.LoadBoard(PCB)
bb = board.GetBoardEdgesBoundingBox()
# Edge.Cuts line width makes the bbox 0.05 mm too big on each side; snap to the outline itself
X0, Y0 = round(mm(bb.GetX()) + 0.05, 3), round(mm(bb.GetY()) + 0.05, 3)
W, H = round(mm(bb.GetWidth()) - 0.1, 3), round(mm(bb.GetHeight()) - 0.1, 3)
PW, PH = int(round(W * PX_PER_MM)), int(round(H * PX_PER_MM))
print(f"board {W} x {H} mm at ({X0},{Y0}); raster {PW} x {PH}")

# ---- layer rasters: kicad-cli SVG in page coordinates (1 unit = 1 mm), re-windowed onto the board
tmp = tempfile.mkdtemp()
for L in LAYERS:
    svg = os.path.join(tmp, L + ".svg")
    subprocess.run(["kicad-cli", "pcb", "export", "svg", "-o", svg, "-l", L, "--exclude-drawing-sheet",
                    "--black-and-white", "--drill-shape-opt", "0", PCB], check=True, capture_output=True)
    s = open(svg).read()
    s = re.sub(r'width="[^"]*mm" height="[^"]*mm" viewBox="[^"]*"',
               f'width="{PW}" height="{PH}" viewBox="{X0} {Y0} {W} {H}"', s, count=1)
    png = cairosvg.svg2png(bytestring=s.encode(), output_width=PW, output_height=PH, background_color="white")
    im = Image.open(io.BytesIO(png)).convert("L")
    im = Image.eval(im, lambda v: 255 - v)  # black ink -> white = present
    im.save(os.path.join(WORK, f"layer_{L.replace('.', '_')}.png"))
    print("layer", L)

# ---- outline
polys = pcbnew.SHAPE_POLY_SET()
board.GetBoardPolygonOutlines(polys)
outline = []
for i in range(polys.OutlineCount()):
    o = polys.Outline(i)
    outline.append([(mm(o.CPoint(j).x) - X0, mm(o.CPoint(j).y) - Y0) for j in range(o.PointCount())])

# ---- drills (pads + vias)
drills = []
for fp in board.GetFootprints():
    for p in fp.Pads():
        d = p.GetDrillSize()
        if d.x > 0:
            c = p.GetPosition()
            drills.append(dict(x=mm(c.x) - X0, y=mm(c.y) - Y0, d=mm(min(d.x, d.y)), dl=mm(max(d.x, d.y)),
                               plated=p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH, ref=fp.GetReference(),
                               pad=mm(p.GetSize().x), rot=p.GetOrientationDegrees()))
for t in board.GetTracks():
    if t.GetClass() == "PCB_VIA":
        c = t.GetPosition()
        drills.append(dict(x=mm(c.x) - X0, y=mm(c.y) - Y0, d=mm(t.GetDrillValue()), dl=mm(t.GetDrillValue()),
                           plated=True, ref="via", pad=mm(t.GetWidth()), rot=0))

# ---- footprints
fps = []
for fp in board.GetFootprints():
    p = fp.GetPosition()
    models = []
    for m in fp.Models():
        if not m.m_Show:
            continue
        models.append(dict(file=m.m_Filename, offset=[m.m_Offset.x, m.m_Offset.y, m.m_Offset.z],
                           rot=[m.m_Rotation.x, m.m_Rotation.y, m.m_Rotation.z],
                           scale=[m.m_Scale.x, m.m_Scale.y, m.m_Scale.z]))
    pads = []
    for pd in fp.Pads():
        c = pd.GetPosition()
        pads.append(dict(x=mm(c.x) - X0, y=mm(c.y) - Y0, w=mm(pd.GetSize().x), h=mm(pd.GetSize().y),
                         rot=pd.GetOrientationDegrees(), smd=pd.GetAttribute() == pcbnew.PAD_ATTRIB_SMD,
                         front=pd.IsOnLayer(pcbnew.F_Cu), back=pd.IsOnLayer(pcbnew.B_Cu)))
    fps.append(dict(ref=fp.GetReference(), value=fp.GetValue(), fpid=fp.GetFPIDAsString(),
                    x=mm(p.x) - X0, y=mm(p.y) - Y0, rot=fp.GetOrientationDegrees(),
                    side="B" if fp.IsFlipped() else "F", models=models, pads=pads))

meta = dict(pcb=os.path.relpath(PCB, ROOT), width=W, height=H, origin=[X0, Y0], px_per_mm=PX_PER_MM,
            raster=[PW, PH], thickness=mm(board.GetDesignSettings().GetBoardThickness()),
            outline=outline, drills=drills, footprints=fps)
json.dump(meta, open(os.path.join(WORK, "board.json"), "w"), indent=1)
print(f"{len(fps)} footprints, {len(drills)} drills, {len(outline)} outline(s)")
