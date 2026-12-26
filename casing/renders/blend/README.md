# Blender files

Made with Blender 4.0.2 (Cycles). They open in 4.0 or later; textures are packed inside each file.
Units are metres, the board is real size (76 x 120 x 1.6 mm).

| File | What | Frames | Cameras |
|---|---|---|---|
| pcb_front_stills.blend | bare board, front up, on brass standoffs | 1-4, one still per frame | 1 top_ortho, 2 hero_34, 3 macro_keys, 4 macro_oled |
| pcb_back_stills.blend | board turned over, resting on the key actuators | 1-3 | 1 bottom_ortho, 2 macro_esp32, 3 bottom_34 |
| pcb_turntable.blend | bare board turning 360 deg | 1-192 (8 s at 24 fps) | turntable |

Timeline markers are bound to the cameras, so Render > Render Animation over the frame range gives
every still of a file; Render Image renders the current frame's camera. Each camera has a custom
property `res` with the resolution used for our stills (portrait 2400 x 3200 for the ortho views,
3200 x 2400 for the others). Set Output Properties > Resolution to it before rendering a single still.

Render settings in the files are the final ones: Cycles, 512 samples with adaptive sampling
(noise threshold 0.01), OpenImageDenoise on, AgX view with Medium High Contrast look. With a GPU,
switch Render Properties > Device to GPU Compute. 256 samples is enough with the denoiser on; 128
is fine for the turntable.

The OLED screen image is in the material "OLED panel" (node "pixel strength" sets brightness).
To show a different screen, re-run `casing/renders/pipeline/03_pcb_scene.py` with another PNG from
docs/20-interaction/screens/, see docs/40-casing/renders.md.
