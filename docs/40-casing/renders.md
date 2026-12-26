# Renders: PCB and assembled device

Blender 4.0.2, Cycles on CPU (4 cores shared with the other work on this machine). Everything is
rebuilt from the KiCad board and the casing CAD by scripts in `casing/renders/pipeline/`; nothing
is hand-placed in a scene. Packed .blend files for rendering elsewhere are in `casing/renders/blend/`
(README there).

## Outputs

| Folder | Content |
|---|---|
| casing/renders/pcb/ | top_ortho, hero_34, macro_keys, macro_oled, bottom_ortho, macro_esp32, bottom_34 (PNG, 16 bit) |
| casing/renders/device/ | front, hero_34, back |
| casing/renders/video/ | empty: the owner renders the animations from the .blend files (see below) |
| casing/renders/blend/ | the six scenes, packed, final settings |

The owner renders the final images and videos himself from the .blend files, on a faster machine.
On this shared 4-core CPU a 2400 px still took 7 to 20 minutes and a 1080 px video frame 20 to 30 s,
so the video renders here were stopped after the exploded view was two-thirds done. The stills in
pcb/ and device/ are our own renders and are kept as references. The PCB stills in pcb/ predate
two fixes that are in the .blend files (RF-can text was mirrored, the OLED flex was a bright peach);
device/back.png predates the case rev B and the exposure fix.

## Pipeline

| Step | Script | Run with | What it does |
|---|---|---|---|
| 1 | 01_export_kicad.py | /usr/bin/python3 (pcbnew) | kicad-cli SVG of F/B Cu, Mask, SilkS, Paste and Edge.Cuts in page coordinates, re-windowed onto the board and rasterised with cairosvg at 40 px/mm (3040 x 4800). Writes board.json: outline, every drill (pads and vias), every footprint with side, rotation, pads and 3D model path |
| 2 | 02_textures.py | /usr/bin/python3 | builds base colour, roughness, metallic, height and normal maps for each face from the layer masks |
| 3 | 03_pcb_scene.py | blender -b --python ... -- front / back / front --turntable | board mesh, parts, studio, cameras; saves a packed .blend |
| 4 | 04_render.py | blender -b file.blend --python ... -- OUTDIR [--frames] [--samples] | renders, denoises, writes PNG through the scene's colour management |
| 5 | 05_assembly_scene.py | blender -b --python ... -- stills / turntable / exploded | imports casing/cad/out/fr4-deck-v2-assembly.glb, swaps in our PCB, sets shaders and animation |
| 6 | 06_video.sh | sh | renders the unique frames of an animation, fills hold frames, encodes MP4 with ffmpeg |

Full re-run after a new board or case:

```
cd casing/renders/pipeline
/usr/bin/python3 01_export_kicad.py          # default board: hardware/kicad/fr4-deck.kicad_pcb
/usr/bin/python3 02_textures.py
for o in front back "front --turntable"; do blender -b --python 03_pcb_scene.py -- $o; done
for m in stills turntable exploded; do blender -b --python 05_assembly_scene.py -- $m; done
./run_all.sh                                 # all stills and the three videos (hours on this CPU)
```

Steps 1 to 5 take about 2 minutes together. Rendering is the slow part (times below).

### Denoising

The Debian build of Blender 4.0 has no OpenImageDenoise compiled in (`_cycles.with_openimagedenoise`
is False). Instead each frame is rendered noisy with the denoising albedo and normal passes, written
to EXR by a compositor File Output node, denoised by Intel OIDN 2.4 through the `pyoidn` package in a
separate Python process (importing it inside Blender crashed with a TBB clash: `free(): invalid
pointer`), and written back through Blender with `Image.save_render` so the AgX view transform is
applied. The .blend files have Blender's own OIDN switched on, so an official Blender build gives the
same result without any of this.

## Board model

Board mesh: a 2D curve of the Edge.Cuts polygon (76 x 120 mm with the 6.5 x 21.5 mm antenna notch)
plus a 32 or 64 sided circle for every drill of 0.5 mm or more, filled, extruded to 1.6 mm, 0.03 mm
edge round. Smaller via drills are not cut; they are tented and only show as a dip in the mask
(height map). Top and bottom faces are flat shaded on purpose: the fill is a fan of long triangles
and smooth shading smeared the normals into swirls.

Face materials are chosen per polygon: top, bottom, outer edge (FR4) and hole walls (plated: ENIG
gold barrel; non-plated: FR4).

### Surface layers (02_textures.py)

Thicknesses are typical values for a JLC 4-layer 1.6 mm board, not measured.

| Layer | Height used | Colour (linear unless noted) | Roughness | Metallic |
|---|---|---|---|---|
| Laminate | 0 | - | - | - |
| Copper under mask | +35 um, edges blurred 30 um where mask flows over | - | - | - |
| Black mask on laminate | +25 um | sRGB #131415 | 0.36 | 0 |
| Black mask on copper | +12 um over the copper | sRGB #1b1b1b (slightly lighter: traces and pours show through) | 0.36 | 0 |
| Mask surface | 0.3 um at 1.2 mm scale, 0.25 um at 80 um (orange peel) | base +/- 1.5 % | +/- 0.01 | 0 |
| Tented via | mask sags 30 um into the hole | - | - | - |
| Exposed pad, ENIG | +35 um | 0.94, 0.73, 0.40 | 0.22 | 1 |
| Reflowed solder on SMD pads (where paste is printed) | dome up to +45 um | 0.72, 0.72, 0.73 | 0.30 | 1 |
| Bare FR4 in mask openings without copper (fiducial rings, NPTH) | 0 | sRGB #8c8a62 | 0.6 | 0 |
| White silkscreen | +15 um, clipped 0.1 mm back from mask openings | sRGB #e6e4dc | 0.72 | 0 |

The normal map is computed from the height map at the texture's own 25 um pixel size, so slopes are
physical; mask IOR 1.55. Pad finish is ENIG (cmf.md asks for ENIG if JLC offers it on black 4-layer;
`PAD_FINISH=HASL` in step 2 switches to tin).

FR4 edge: procedural in object Z. Sine bands at 0.18 mm (one 7628 glass ply), noise stretched along
the edge for the fibres, colour ramp sRGB #8a8559 to #b4ae80, a 40 um black skin at each face for the
mask that runs to the edge, roughness 0.62, slight subsurface.

### Parts

3D models are placed from board.json with KiCad 7's own transform: translate to (x, -y, z face),
rotate by the footprint angle, and for bottom parts Ry(180) then Rz(180), which is Rx(180). The
first try used Ry(180) alone and put the ESP32 antenna inward instead of over the notch; Rx(180)
puts it over the notch and the IC pins on their pads.

KiCad VRML models are imported with Blender's X3D importer (units 2.54 mm, Y-up conversion undone),
joined into one mesh per model and instanced. KiCad's material names are remapped to physical
materials:

| KiCad material | Ours | Values |
|---|---|---|
| PIN-*, MET-SILVER | tin plated | base 0.80, 0.80, 0.78, metallic 1, rough 0.32 |
| MET-COPPER (castellations, pads) | solder | 0.72, 0.72, 0.73, metallic 1, rough 0.28 |
| MET-ALUMINUM, other MET- (RF can, USB shells) | nickel silver | 0.64, 0.63, 0.60, metallic 1, rough 0.40 |
| IC-BODY-EPOXY-* | black epoxy | 0.018, rough 0.55 |
| CAP-CERAMIC-* | MLCC ceramic | 0.36, 0.27, 0.19, rough 0.5 |
| RES-SMD | resistor body | 0.02, rough 0.6 |
| BOARD-* (module PCB) | module mask | 0.012, 0.016, 0.035, rough 0.35 |

Not in the installed KiCad 3D library, so modelled in deck_lib.py from datasheet sizes:

| Part | Model |
|---|---|
| 16 keys, XUNPU TS-1010DGD-BR04326 12 x 12 x 4.3 | 12 x 12 x 3.2 black PA body, 0.3 mm stainless cover with side tabs and four dimples, 4 x 4 mm button 0.85 mm proud (no datasheet: button shape follows the casing CAD), four leads trimmed 1 mm below the board, solder fillets on the back |
| OLED module 1.3 in SH1106 | 35.4 x 33.5 x 1.6 black module PCB with gold M2 rings and pin names, black tape, 0.7 mm lower glass (34.5 x 23), 0.55 mm upper glass (34.5 x 19.6) whose top carries the 128 x 64 pixel matrix (0.21 mm lit squares on 0.23 mm pitch, active 29.42 x 14.70), dark amber polyimide FPC round the lower edge (first renders had it a bright peach that read as a
sticker; Kapton over a black board reads dark amber); glass top at 5.9 mm, the casing CAD's value |
| 1x4 header | 2.5 mm plastic, gold pins through the module with fillets both ends |
| CUI CMT-8504 buzzer | 8.5 x 8.5 x 3 epoxy body with sound port |
| CUI SJ-3524-SMT jack | 6 x 14 x 5 body, barrel at the top edge, tin tabs on the SMD pads |
| Hirose DM3AT microSD | 14 x 15 x 1.98 stainless shell, slot at the left edge |
| HRO TYPE-C-31-M-12 | 8.94 x 3.26 stadium shell, 7.35 deep, 0.6 mm past the bottom edge, tongue inside |
| JST S2B-PH-SM4-TB | natural PA housing 6 x 4.7 x 4.75, tin tabs |

Substitutes: ESP32-WROOM-32D uses the KiCad ESP32-WROOM-32 model (same 18 x 25.5 x 3.1 body); the
BQ24074 VQFN uses the WQFN-16 3 x 3 model. The RF can carries plain etched text
"ESP32-WROOM-32E / ESP32-D0WD-V3 / N4 4MB"; no Espressif logo or FCC marks are drawn. (The first
final set had this text mirrored; the label is now rotated 180 deg about Z instead of mirrored.)

The OLED shows docs/20-interaction/screens/04-sd-paused.png (from the firmware screen renderer),
sampled down to its 128 x 64 pixels. Pixel colour 0.85, 0.92, 1.0 (white OLED, a little cool),
emission 4.0.

## Assembled device

05_assembly_scene.py imports casing-designer's GLB (same frame as ours: board top-left at the origin,
front face z = 0), deletes its simplified pcb_assembly meshes and puts our populated board in their
place. The GLB's materials are replaced by name:

| GLB material | Shader |
|---|---|
| clear_plate | clear cast acrylic: transmission 1, IOR 1.49, roughness 0, untinted |
| tray_warmgrey | MJF PA12 dyed warm grey sRGB #7f7b73, roughness 0.78, 0.1 mm grain bump (noise in object space) |
| cap_offwhite | SLA resin sRGB #dcd9cf, roughness 0.55, slight subsurface |
| cap_graphite | SLA resin sRGB #3a3936, roughness 0.5 |
| slide_orange | sRGB #d9541a, roughness 0.45 |
| ink_dark / ink_light | legend paint fill, roughness 0.7 |
| metal / brass / nylon_white | stainless rough 0.3, brass rough 0.3, PA white with subsurface |
| battery_foil | aluminium pouch, metallic, rough 0.32 |

The owner's label (docs/00-brief/label.png, 50 x 44 mm) is applied as an off-white vinyl sticker on
the flat back of the tray, as the casing brief and cmf.md propose.

The GLB was re-imported after casing changes (M2.5 button screws, battery +5.5 mm in x, jack
opening moved to x 61.5); node and material names did not change, so no script change was needed.

Exploded order along the build axis (mm above the resting position): tray, inserts and slide sleeve
0, battery 16, PCB 34, spacers 48, caps 60, washers 70, plate 80, screws 102. The tray stays on the
table so nothing floats in the assembled frames.

## Studio

Product-table setup, no HDRI downloaded:

| Item | Size (m) | Position from the subject (m) | Power |
|---|---|---|---|
| Paper sweep | 2.4 wide, floor curving into a wall, R 0.35 | floor at z 0 | albedo 0.55 (light grey), roughness 0.9 |
| Key softbox | 0.6 x 0.45, 60 deg grid | front left, (-0.55, -0.35, 0.45) | 12 W, slightly warm |
| Top scrim | 0.5 x 0.35 | (0.30, 0.10, 0.60) | 3.6 W |
| Fill | 0.8 x 0.8 | front right, (0.65, -0.35, 0.20) | 1.8 W, slightly cool |
| Rim strip | 0.7 x 0.07 | behind, low, (0.10, 0.26, 0.07) | 1.4 W |
| Black flag | 1.0 x 0.45 card | behind and above the frame, y 0.30, z 0.16-0.61 | - |
| World | uniform grey | - | 0.025 |

Lights are hidden from the camera. The black flag is what keeps the mask black in the 3/4 views:
without it the glossy mask mirrored the lit back wall and read as mid grey.

Cameras: 100 mm lens on a 36 mm sensor for everything except the top-down board views (orthographic,
138 mm frame). f/16 for whole-object views, f/8 and f/7.1 for the macros, 7 aperture blades.

Colour: AgX, Medium High Contrast look; exposure 0 for the board scenes, -0.7 for the device (the
light tray and off-white caps otherwise sit near white). `Image.save_render`, used after the outside
denoise, applies the view transform and look but not the exposure, so 04_render.py multiplies the
pixels by 2^exposure itself. The first device stills were rendered before I noticed this and came
out about half a stop too bright; the current ones are corrected.

## Render settings and times

| Setting | Value |
|---|---|
| Sampling | adaptive, threshold 0.01; 128 spp for our stills, 24 spp for video frames, then OIDN with albedo + normal |
| Bounces | total 8, diffuse 3, glossy 4, transmission 6, transparent 6; caustics off; filter glossy 0.5; indirect clamp 8 |
| Stills | 2400 x 1600 (3/4 and macro), 1800 x 2400 (top-down) |
| Video | 1080 x 1080, 24 fps, H.264 CRF 18, yuv420p |

Measured on this machine while other agents were also using the CPU (load 4 to 9 on 4 cores),
so times vary by about 2x:

| Job | Time |
|---|---|
| Steps 1-2 | ~40 s |
| Building a scene (step 3 or 5) | 5-15 s |
| Preview, 720 x 960 at 48 spp | 45-130 s |
| Video frame, 1080 x 1080 at 24 spp | ~23 s |
| Final still, 2400 x 1600 or 1800 x 2400 at 128 spp | 6-8 min (first full set: 10 stills in 66 min) |
| Exploded video frame, 1080 x 1080 at 24 spp | ~27 s (97 frames in 44 min) |

The exploded video holds for 37 of its 168 frames; those are rendered once and copied
(06_video.sh), so 111 frames are rendered.

## What is approximated

- Layer thicknesses, mask colour and gloss are typical JLC values, not measured from a sample board.
- The mask is one shader with a normal map: no real thickness at pad edges, no mask registration
  offset, no slight transparency of black mask over copper beyond the tone change.
- Solder joints of SMD parts are a height and colour change on the pad, not meshes; THT joints are a
  single fillet shape scaled per pad.
- Parts I modelled are datasheet envelopes with the visible features (body, cover, shell, tabs), not
  the full sheet-metal detail of the real parts. The key button shape is a guess (no datasheet).
- The OLED module is the black PCB variant; most sellers stock blue. Glass edges are plain
  transmission, so the cut edge of the glass looks cleaner than real.
- No dust, fingerprints or handling marks; component positions are exact, with no placement skew.
- The silkscreen uses the KiCad stroke font because that is what is in the board file today (IBM
  Plex Mono TrueType silk was asked for). "2026" overlaps "DESIGNED BY" on the board file; the renders
  show it as it is. Reported to pcb-layout.
