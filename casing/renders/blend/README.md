# Blender files

Made with Blender 4.0.2 (Cycles). They open in 4.0 or later; all textures are packed inside each file.
Units are metres and everything is real size (board 76 x 120 x 1.6 mm, case 80 x 124 x 21.9 mm).

| File | What | Frames | Cameras |
|---|---|---|---|
| pcb_front_stills.blend | bare board, front up, on four nylon standoffs | 1-4, one still per frame | 1 top_ortho, 2 hero_34, 3 macro_keys, 4 macro_oled |
| pcb_back_stills.blend | bare board turned over, on the same standoffs | 1-3 | 1 bottom_ortho, 2 macro_esp32, 3 bottom_34 |
| pcb_turntable.blend | bare board turning 360 deg | 1-144 (6 s at 24 fps) | turntable |
| device_stills.blend | assembled device | 1-3 | 1 front, 2 hero_34, 3 back (device turned face down, keyed on frame 3) |
| device_turntable.blend | assembled device turning 360 deg | 1-144 (6 s at 24 fps) | turntable |
| device_exploded.blend | parts lift off the tray in build order and come back | 1-168 (7 s at 24 fps) | exploded |

In the still files, timeline markers are bound to the cameras, so Render > Render Animation over the
frame range gives every still; Render Image renders the current frame's camera. Each camera has a
custom property `res` with the resolution we used (1800 x 2400 portrait for the top-down views,
2400 x 1600 for the others, 1080 x 1080 for the videos). Set Output Properties > Resolution to it
before rendering a single still.

Render settings are saved at final quality: Cycles, 256 samples for stills and 128 for animations,
adaptive sampling (noise threshold 0.01), OpenImageDenoise on, AgX view with the Medium High
Contrast look (device files at exposure -0.4). With a GPU, set Render Properties > Device to GPU
Compute. 128 samples is plenty for stills with the denoiser; 24 to 32 is enough for the animations.

Exploded timing (device_exploded): 1-24 hold, 25-84 apart, 85-108 hold, 109-156 back together,
157-168 hold. Each layer is an empty named "layer ..." animated in Z; move its keys to change
the spacing.

The OLED screen is the material "OLED panel" (node "pixel strength" sets brightness, 4.0 by
default). The image comes from docs/20-interaction/screens/04-sd-paused.png; to show another screen
re-run the scene scripts in casing/renders/pipeline/ (see docs/40-casing/renders.md).
