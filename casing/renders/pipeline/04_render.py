"""Step 4: render frames of a saved .blend and denoise them.

blender -b <file.blend> --python 04_render.py -- OUTDIR [--frames 1-3|1,4] [--samples N] [--pct 100]
        [--res WxH] [--prefix name] [--keep-exr]

The Debian Blender 4.0 build has no OpenImageDenoise, so each frame is rendered noisy with
the denoising albedo/normal passes, denoised with Intel OIDN 2 through pyoidn (same denoiser
Blender ships), and then written through the scene's colour management (AgX) to PNG.
In an official Blender build, simply rendering the .blend gives the same result with
built-in OIDN.
"""
import sys, os, time
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(argv[0])
os.makedirs(OUT, exist_ok=True)


def opt(name, default=None):
    if name in argv:
        return argv[argv.index(name) + 1]
    return default


scene = bpy.context.scene
frames_s = opt("--frames", f"{scene.frame_start}-{scene.frame_end}")
frames = []
for part in frames_s.split(","):
    if "-" in part:
        a, b = part.split("-")
        frames += list(range(int(a), int(b) + 1))
    else:
        frames.append(int(part))
if opt("--samples"):
    scene.cycles.samples = int(opt("--samples"))
pct = int(opt("--pct", "100"))
prefix = opt("--prefix", "")
fixed_res = opt("--res")
scene.cycles.use_denoising = False
scene.render.use_persistent_data = True
vl = scene.view_layers[0]
vl.cycles.denoising_store_passes = True

import subprocess
HELPER = "/home/user/esp32-audio-deck/casing/renders/pipeline/oidn_npy.py" if not os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "oidn_npy.py")) else os.path.join(os.path.dirname(os.path.abspath(__file__)), "oidn_npy.py")

# compositor: write noisy colour + albedo + normal as float EXRs
scene.use_nodes = True
nt = scene.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)
rl = nt.nodes.new("CompositorNodeRLayers")
comp = nt.nodes.new("CompositorNodeComposite")
nt.links.new(rl.outputs["Image"], comp.inputs["Image"])
fo = nt.nodes.new("CompositorNodeOutputFile")
tmpdir = os.path.join(OUT, "_exr")
os.makedirs(tmpdir, exist_ok=True)
fo.base_path = tmpdir
fo.format.file_format = "OPEN_EXR"
fo.format.color_depth = "32"
fo.format.exr_codec = "ZIP"
fo.file_slots.clear()
for nm in ("color", "albedo", "normal"):
    fo.file_slots.new(nm + "_")
nt.links.new(rl.outputs["Image"], fo.inputs[0])
nt.links.new(rl.outputs["Denoising Albedo"], fo.inputs[1])
nt.links.new(rl.outputs["Denoising Normal"], fo.inputs[2])


def camera_for_frame(f):
    cam = None
    best = -1
    for m in scene.timeline_markers:
        if m.camera and m.frame <= f and m.frame > best:
            best, cam = m.frame, m.camera
    return cam or scene.camera


def load_exr(path):
    img = bpy.data.images.load(path)
    img.colorspace_settings.name = "Non-Color"
    w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)


times = []
for f in frames:
    scene.frame_set(f)
    cam = camera_for_frame(f)
    scene.camera = cam
    if fixed_res:
        rx, ry = map(int, fixed_res.split("x"))
    elif "res" in cam.keys():
        rx, ry = cam["res"]
    else:
        rx, ry = scene.render.resolution_x, scene.render.resolution_y
    scene.render.resolution_x, scene.render.resolution_y = int(rx), int(ry)
    scene.render.resolution_percentage = pct
    t0 = time.time()
    bpy.ops.render.render(write_still=False)
    dt = time.time() - t0
    tag = f"{f:04d}"
    col = load_exr(os.path.join(tmpdir, f"color_{tag}.exr"))
    alb = load_exr(os.path.join(tmpdir, f"albedo_{tag}.exr"))
    nrm = load_exr(os.path.join(tmpdir, f"normal_{tag}.exr"))
    rgb = col[..., :3].copy()
    if "--no-denoise" not in argv:
        npz = os.path.join(tmpdir, f"pass_{tag}.npz")
        np.savez(npz, color=rgb, albedo=np.clip(alb[..., :3], 0, 1), normal=np.clip(nrm[..., :3], -1, 1))
        r = subprocess.run(["/usr/bin/python3", HELPER, npz, npz + ".out.npy"], capture_output=True, text=True)
        if r.returncode == 0:
            rgb = np.load(npz + ".out.npy").astype(np.float32)
            os.remove(npz + ".out.npy")
        else:
            print("DENOISE FAILED", r.stderr[-500:])
        os.remove(npz)
    # Image.save_render applies the view transform and look but not the scene exposure: apply it here
    rgb = rgb * (2.0 ** scene.view_settings.exposure)
    h, w = rgb.shape[:2]
    out = bpy.data.images.new("den", w, h, float_buffer=True, alpha=True)
    px = np.concatenate([rgb, np.ones((h, w, 1), np.float32)], axis=2)
    out.pixels.foreach_set(px.ravel())
    name = (prefix or cam.name) if len(frames) == 1 or not prefix else f"{prefix}_{tag}"
    if prefix == "" and len(set(camera_for_frame(x).name for x in frames)) < len(frames):
        name = f"{cam.name}_{tag}"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_depth = "8" if "--png8" in argv else "16"
    path = os.path.join(OUT, name + ".png")
    out.save_render(path, scene=scene)
    bpy.data.images.remove(out)
    if "--keep-exr" not in argv:
        for nm in ("color", "albedo", "normal"):
            os.remove(os.path.join(tmpdir, f"{nm}_{tag}.exr"))
    times.append(dt)
    print(f"FRAME {f} {cam.name} {rx}x{ry}@{pct}% {scene.cycles.samples}spp render {dt:.1f}s -> {path}", flush=True)
print("RENDER TIMES", [round(t, 1) for t in times])
