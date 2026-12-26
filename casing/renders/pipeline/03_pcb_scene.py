"""Step 3: build the PCB-only studio scene and save it as a packed .blend.

blender -b --python 03_pcb_scene.py -- front|back [--no-save]

front: board on four brass standoffs with stainless screws, front up. Cameras: top_ortho, hero_34,
       macro_keys, plus a 192-frame turntable (pcb_turntable.blend).
back:  board turned over, resting on its key actuators. Cameras: bottom_ortho, macro_esp32, bottom_34.
Timeline markers bind each still camera to a frame, so rendering frames 1..N gives every still.
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import deck_lib as D

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["front"]
ORIENT = argv[0]
SAVE = "--no-save" not in argv
TURN = "--turntable" in argv

D.clean_scene()
scene = bpy.context.scene
MM = D.MM
pcb_coll = bpy.data.collections.new("PCB assembly")
scene.collection.children.link(pcb_coll)
studio_coll = bpy.data.collections.new("Studio")
scene.collection.children.link(studio_coll)

board = D.build_board(pcb_coll)
D.populate(pcb_coll)

# rig: everything in the PCB collection parented to one empty at the board centre (front face)
rig = bpy.data.objects.new("PCB rig", None)
pcb_coll.objects.link(rig)
rig.location = D.P(D.BW / 2, D.BH / 2, 0)
bpy.context.view_layer.update()
for o in pcb_coll.objects:
    if o is not rig and o.parent is None:
        mw = o.matrix_world.copy()
        o.parent = rig
        o.matrix_parent_inverse = rig.matrix_world.inverted()
        o.matrix_world = mw

holes = [(3.5, 21.5 + 16.5), (72.5, 3.5), (3.5, 70), (72.5, 70), (22, 116.5), (72.5, 116.5)]
holes = [(d["x"], d["y"]) for d in D.META["drills"] if d["d"] > 3.0] or holes
mm_ = D.M()
STANDOFF = 9.0  # mm M3 nylon hex standoffs (v1 used nylon); clears the 5 mm jack below and the 5.9 mm OLED above
down_face = "B" if ORIENT == "front" else "F"


def to_rig(o):
    o.parent = rig
    o.matrix_parent_inverse = rig.matrix_world.inverted()


for (x, y) in holes:
    zb = -D.T - STANDOFF if down_face == "B" else 0.0
    hexm = bpy.data.meshes.get("standoff") or D.cyl_mesh("standoff", 2.75 * MM, STANDOFF * MM, segs=6, bevel=0.15 * MM)
    o = D.new_obj("standoff", hexm, pcb_coll, mm_["white_nylon"])
    o.matrix_world = Matrix.Translation(D.P(x, y, zb)) @ Matrix.Rotation(math.radians(30), 4, "Z")
    to_rig(o)
    # stainless button-head screw on the face that is up
    zt = 0.04 if down_face == "B" else -D.T - 0.04
    head = bpy.data.meshes.get("screw head") or D.cyl_mesh("screw head", 2.85 * MM, 1.65 * MM, bevel=1.0 * MM, segs=48)
    o = D.new_obj("M3 button screw", head, pcb_coll, mm_["steel"])
    o.matrix_world = Matrix.Translation(D.P(x, y, zt)) @ (Matrix() if down_face == "B" else Matrix.Rotation(math.pi, 4, "X"))
    to_rig(o)
    hexs = bpy.data.meshes.get("hex socket") or D.cyl_mesh("hex socket", 1.15 * MM, 0.02 * MM, segs=6)
    o = D.new_obj("socket", hexs, pcb_coll, D.principled("hole dark", (0, 0, 0), rough=1))
    o.matrix_world = Matrix.Translation(D.P(x, y, 1.70 if down_face == "B" else -D.T - 1.72))
    to_rig(o)
if ORIENT == "front":
    rig.location = Vector((0, 0, (D.T + STANDOFF) * MM))
else:
    # turned over about the board's long axis, standing on the same standoffs
    rig.rotation_euler = (0, math.pi, 0)
    rig.location = Vector((0, 0, STANDOFF * MM))

floor, lights = D.studio(studio_coll, Vector((0, 0, 0)), key_power=12.0)
cams = []
if ORIENT == "front":
    zc = (D.T + STANDOFF) * MM
    cams.append(D.camera(studio_coll, "top_ortho", (0, 0, 0.6), (0, 0, 0), ortho=0.138))
    cams.append(D.camera(studio_coll, "hero_34", (-0.20, -0.33, 0.25), (0.0, -0.004, zc), lens=100, fstop=16))
    # macro: function labels and product block, key row 3-4 at a low angle
    tgt = rig.matrix_world @ D.P(D.BW / 2, D.BH / 2, 0).copy()
    lab = Vector(((12 - D.BW / 2) * MM, -(103 - D.BH / 2) * MM, zc))
    cams.append(D.camera(studio_coll, "macro_keys", (lab.x + 0.05, lab.y - 0.11, zc + 0.075), (lab.x + 0.012, lab.y + 0.004, zc),
                         lens=100, fstop=8, focus=(lab.x + 0.008, lab.y + 0.002, zc)))
    # macro 2: OLED and header
    ol = Vector(((38 - D.BW / 2) * MM, -(20 - D.BH / 2) * MM, zc + 0.004))
    cams.append(D.camera(studio_coll, "macro_oled", (ol.x - 0.07, ol.y - 0.10, zc + 0.08), (ol.x, ol.y, zc + 0.003),
                         lens=100, fstop=8))
else:
    zc = (STANDOFF + D.T) * MM
    cams.append(D.camera(studio_coll, "bottom_ortho", (0, 0, 0.6), (0, 0, 0), ortho=0.138))
    # board flipped about Y: KiCad x -> -X. Antenna notch (x 0..6.5, y 0..21.5) is now at the right, top.
    an = Vector(((D.BW / 2 - 3) * MM, -(11 - D.BH / 2) * MM, zc))
    cams.append(D.camera(studio_coll, "macro_esp32", (an.x + 0.07, an.y - 0.10, zc + 0.06), (an.x - 0.008, an.y, zc - 0.001),
                         lens=100, fstop=7.1))
    cams.append(D.camera(studio_coll, "bottom_34", (0.21, -0.32, 0.24), (0.0, -0.004, zc - 0.002), lens=100, fstop=16))

scene.camera = cams[0]
for i, c in enumerate(cams):
    mk = scene.timeline_markers.new(c.name, frame=i + 1)
    mk.camera = c
scene.frame_start, scene.frame_end = 1, len(cams)
D.cycles_settings(scene, samples=256, res=(2400, 1600))
# portrait for the ortho shots; the others get their aspect from the render script per camera
for c in cams:
    c["res"] = (1800, 2400) if "ortho" in c.name else (2400, 1600)

if TURN:
    # PCB turntable: 8 s at 24 fps, board turns 360 deg about its centre on a hidden turntable,
    # camera fixed at a 3/4 view
    scene.timeline_markers.clear()
    for c in cams:
        bpy.data.objects.remove(c)
    cam = D.camera(studio_coll, "turntable", (0.0, -0.40, 0.22), (0, 0, 0.012), lens=100, fstop=16)
    scene.camera = cam
    cam["res"] = (1920, 1080)
    scene.frame_start, scene.frame_end = 1, 192
    scene.render.fps = 24
    rig.rotation_euler = (0, 0, 0)
    rig.keyframe_insert("rotation_euler", index=2, frame=1)
    rig.rotation_euler = (0, 0, 2 * math.pi)
    rig.keyframe_insert("rotation_euler", index=2, frame=193)
    for fc in rig.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.cycles.samples = 256

if SAVE:
    name = {"front": "pcb_front_stills", "back": "pcb_back_stills"}[ORIENT]
    if TURN:
        name = "pcb_turntable"
    path = os.path.join(D.ROOT, "casing", "renders", "blend", name + ".blend")
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
    print("SAVED", path)
