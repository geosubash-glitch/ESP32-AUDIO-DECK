"""Step 5: assembled device scenes from casing-designer's GLB + our populated PCB.

blender -b --python 05_assembly_scene.py -- stills|turntable|exploded

stills:    frames 1-3 = front (from above), hero 3/4, back (device turned face down). The device
           turn is keyed with constant interpolation so each marker frame has its pose.
turntable: 144 frames (6 s at 24 fps), 360 deg, 1080 x 1080.
exploded:  168 frames (7 s): hold, parts separate along the build axis, hold, return, hold.
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import deck_lib as D

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["stills"]
MODE = argv[0]
MM = D.MM
GLB = os.path.join(D.ROOT, "casing", "cad", "out", "fr4-deck-v2-assembly.glb")

D.clean_scene()
scene = bpy.context.scene
dev = bpy.data.collections.new("Device")
scene.collection.children.link(dev)
studio_coll = bpy.data.collections.new("Studio")
scene.collection.children.link(studio_coll)

# ---- casing CAD
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=GLB)
imported = [o for o in bpy.data.objects if o not in before]
for o in imported:
    for c in o.users_collection:
        c.objects.unlink(o)
    dev.objects.link(o)
bpy.context.view_layer.update()


def group_of(o):
    p = o
    while p.parent is not None and p.parent.name != "fr4_deck_v2":
        p = p.parent
    return p.name


# drop the CAD's simplified PCB; ours replaces it
for o in list(imported):
    if o.type == "MESH" and group_of(o) == "pcb_assembly":
        bpy.data.objects.remove(o)
imported = [o for o in bpy.data.objects if o.name in dev.objects]

# ---- shaders for the CAD materials (colours from docs/30-aesthetics/cmf.md and the GLB names)
mm_ = D.M()


def acrylic():
    m = bpy.data.materials.new("clear cast acrylic")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (1, 1, 1, 1)
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["Roughness"].default_value = 0.0
    b.inputs["IOR"].default_value = 1.49
    return m


def mjf_tray():
    """MJF PA12, dyed/painted warm grey (RAL 7044 family), bead blasted: matte with a fine grain"""
    m = bpy.data.materials.new("tray MJF warm grey")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*D.lin("#a8a399"), 1)
    b.inputs["Roughness"].default_value = 0.78
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 9000.0  # ~0.1 mm powder grain at metre units
    nz.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    bump.inputs["Distance"].default_value = 0.00003
    nt.links.new(nz.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs[0], b.inputs["Normal"])
    return m


def resin(name, hexcol, rough=0.5):
    """SLA resin cap, sanded matte"""
    m = D.principled(name, D.lin(hexcol), rough=rough, sss=0.15)
    return m


MATS = {
    "clear_plate": acrylic(),
    "cap_offwhite": resin("cap off-white resin", "#dcd9cf", 0.55),
    "cap_graphite": resin("cap graphite resin", "#3a3936", 0.5),
    "tray_warmgrey": mjf_tray(),
    "slide_orange": D.principled("slide signal orange", D.lin("#d9541a"), rough=0.45),
    "metal": mm_["steel"],
    "brass": mm_["brass"],
    "nylon_white": mm_["white_nylon"],
    "battery_foil": D.principled("Li-ion pouch foil", (0.80, 0.80, 0.80), rough=0.32, metal=1.0),
    "ink_dark": D.principled("legend ink dark", (0.015, 0.015, 0.015), rough=0.7),
    "ink_light": D.principled("legend ink light", D.lin("#e3e0d6"), rough=0.7),
    "part_black": mm_["plastic_blk"],
    "pcb_black": mm_["module_mask"],
    "oled_glass": mm_["glass"],
}
for o in imported:
    if o.type != "MESH":
        continue
    for i, slot in enumerate(o.material_slots):
        if slot.material is None:
            continue
        key = slot.material.name.split(".")[0]
        if key in MATS:
            slot.material = MATS[key]
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.use_auto_smooth = True
    o.data.auto_smooth_angle = math.radians(35)
keep = set(D._mats.values()) | set(MATS.values())
for ms in list(bpy.data.materials):
    if ms.users == 0 and ms not in keep:
        bpy.data.materials.remove(ms)

# ---- our PCB, in the same frame (board top-left = origin, front face z = 0)
pcb = bpy.data.collections.new("PCB assembly")
dev.children.link(pcb)
D.build_board(pcb)
D.populate(pcb)

# ---- the owner's product label as a vinyl sticker on the flat back (casing brief: ~50 x 45 mm)
lab_path = os.path.join(D.ROOT, "docs", "00-brief", "label.png")
lw, lh = 50.0, 50.0 * 1418 / 1609
lm = bpy.data.meshes.new("label sticker")
x0, x1 = D.BW / 2 - lw / 2, D.BW / 2 + lw / 2
y0, y1 = D.BH / 2 - lh / 2 + 4.0, D.BH / 2 + lh / 2 + 4.0
zl = -15.4 - 0.05
v = [D.P(x0, y0, zl), D.P(x1, y0, zl), D.P(x1, y1, zl), D.P(x0, y1, zl)]
lm.from_pydata([tuple(c) for c in v], [], [(0, 3, 2, 1)])  # normal -Z, out of the back
uv = lm.uv_layers.new()
# read from the back: board +X is the viewer's left, so u runs toward -X; v up = KiCad -y
for li, (u_, v_) in zip(range(4), [(1, 1), (1, 0), (0, 0), (0, 1)]):
    pass
uvs = {0: (1, 1), 1: (0, 1), 2: (0, 0), 3: (1, 0)}
for p_ in lm.polygons:
    for li in p_.loop_indices:
        uv.data[li].uv = uvs[lm.loops[li].vertex_index]
lmat = bpy.data.materials.new("vinyl label")
lmat.use_nodes = True
nt = lmat.node_tree
bsdf = nt.nodes["Principled BSDF"]
ti = D.image_node(nt, lab_path, "sRGB")
mixc = nt.nodes.new("ShaderNodeMix"); mixc.data_type = "RGBA"
mixc.inputs["A"].default_value = (*D.lin("#ece9e0"), 1)  # off-white vinyl where the PNG is clear
nt.links.new(ti.outputs["Alpha"], mixc.inputs["Factor"])
nt.links.new(ti.outputs["Color"], mixc.inputs["B"])
nt.links.new(mixc.outputs["Result"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.42
lm.materials.append(lmat)
lab_o = bpy.data.objects.new("label sticker", lm)
dev.objects.link(lab_o)

# ---- one rig for the whole device
rig = bpy.data.objects.new("Device rig", None)
dev.objects.link(rig)
rig.location = D.P(D.BW / 2, D.BH / 2, 0)
bpy.context.view_layer.update()
roots = [o for o in dev.all_objects if o.parent is None and o is not rig]
for o in roots:
    mw = o.matrix_world.copy()
    o.parent = rig
    o.matrix_parent_inverse = rig.matrix_world.inverted()
    o.matrix_world = mw

BACK_Z = 15.4  # tray back below the board front face (check-report.txt)
TOP_Z = 8.0    # number cap top
rest_up = Vector((0, 0, BACK_Z * MM))
rig.location = rest_up

floor, lights = D.studio(studio_coll, Vector((0, 0, 0)), key_power=12.0)
mid = Vector((0, 0, (BACK_Z - 4) * MM))
cams = []

if MODE == "stills":
    cams.append(D.camera(studio_coll, "front", (0, -0.004, 0.62), (0, -0.004, 0.0), lens=100, fstop=16))
    cams.append(D.camera(studio_coll, "hero_34", (-0.22, -0.34, 0.24), (0.0, -0.004, mid.z), lens=100, fstop=16))
    cams.append(D.camera(studio_coll, "back", (0, -0.004, 0.62), (0, -0.004, 0.0), lens=100, fstop=16))
    for c in cams:
        c["res"] = (1800, 2400) if c.name in ("front", "back") else (2400, 1600)
    # pose keys: face up for 1, 2, 4; face down (turned about the long axis) for 3
    for f, down in ((1, False), (2, False), (3, True)):
        rig.rotation_euler = (0, math.pi if down else 0, 0)
        rig.location = Vector((0, 0, TOP_Z * MM)) if down else rest_up
        rig.keyframe_insert("rotation_euler", frame=f)
        rig.keyframe_insert("location", frame=f)
    for fc in rig.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "CONSTANT"
    for i, c in enumerate(cams):
        scene.timeline_markers.new(c.name, frame=i + 1).camera = c
    scene.frame_start, scene.frame_end = 1, len(cams)
    scene.camera = cams[0]
    name = "device_stills"

elif MODE == "turntable":
    cam = D.camera(studio_coll, "turntable", (0.0, -0.42, 0.20), (0, 0, mid.z + 0.002), lens=100, fstop=16)
    cam["res"] = (1080, 1080)
    cams.append(cam)
    scene.camera = cam
    scene.frame_start, scene.frame_end = 1, 144
    rig.rotation_euler = (0, 0, 0)
    rig.keyframe_insert("rotation_euler", index=2, frame=1)
    rig.rotation_euler = (0, 0, 2 * math.pi)
    rig.keyframe_insert("rotation_euler", index=2, frame=145)
    for fc in rig.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    name = "device_turntable"

elif MODE == "exploded":
    # layers along the build axis (mm). Order of assembly: tray + inserts, battery, PCB, spacers,
    # caps (they drop onto the keys), washers, plate, screws.
    # the tray stays on the table; everything else lifts off it in build order
    OFF = {"tray": 0, "insert": 0, "slide_sleeve": 0, "battery": 16, "pcb": 34, "spacer": 48, "cap": 60,
           "washer": 70, "plate": 80, "screw": 102}

    def layer(o):
        n = o.name.lower()
        if o.name in pcb.all_objects or o.parent and o.parent.name in pcb.all_objects:
            return "pcb"
        for k in ("insert", "battery", "spacer", "washer", "screw", "plate", "tray", "slide_sleeve"):
            if n.startswith(k):
                return k
        if n.startswith("cap_") or n.startswith("ink"):
            return "cap"
        return None

    # holders: one empty per layer, parented to the rig, animated in local Z
    holders = {}
    for o in list(rig.children):
        if o.type == "EMPTY":
            kids = list(o.children)
            for k in kids:
                mw = k.matrix_world.copy()
                k.parent = rig
                k.matrix_parent_inverse = rig.matrix_world.inverted()
                k.matrix_world = mw
    bpy.context.view_layer.update()
    for o in list(rig.children):
        if o.type != "MESH" and o.type != "CURVE" and o.type != "FONT":
            continue
        L = layer(o) or "pcb"
        if L not in holders:
            h = bpy.data.objects.new("layer " + L, None)
            dev.objects.link(h)
            h.parent = rig
            holders[L] = h
        mw = o.matrix_world.copy()
        o.parent = holders[L]
        o.matrix_parent_inverse = holders[L].matrix_world.inverted()
        o.matrix_world = mw
    # timing (24 fps): hold 1-24, apart 25-84, hold 85-108, together 109-156, hold 157-168
    for L, h in holders.items():
        d = OFF.get(L, 0) * MM
        for f, z in ((1, 0), (24, 0), (84, d), (108, d), (156, 0)):
            h.location = (0, 0, z)
            h.keyframe_insert("location", index=2, frame=f)
        for fc in h.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.easing = "EASE_IN_OUT"
    cam = D.camera(studio_coll, "exploded", (-0.34, -0.50, 0.30), (0, 0.0, 0.058), lens=100, fstop=22)
    cam["res"] = (1080, 1080)
    cams.append(cam)
    scene.camera = cam
    scene.frame_start, scene.frame_end = 1, 168
    name = "device_exploded"


scene.render.fps = 24
D.cycles_settings(scene, samples=256, res=tuple(cams[0]["res"]))
scene.view_settings.exposure = -0.4  # the light tray and off-white caps sit near white otherwise
if MODE != "stills":
    scene.cycles.samples = 128
path = os.path.join(D.ROOT, "casing", "renders", "blend", name + ".blend")
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
print("SAVED", path)
