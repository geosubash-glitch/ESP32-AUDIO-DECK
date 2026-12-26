"""Shared Blender code for the FR4 Deck renders (Blender 4.0, Cycles).

Units: metres. Board front face at z = 0, back face at z = -T. X right, Y up in front view
(KiCad y is flipped: Y = -y_kicad). Board origin = top-left corner of the outline.
"""
import bpy, bmesh, json, math, os, addon_utils
from mathutils import Matrix, Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WORK = os.path.join(ROOT, "casing", "renders", "work")
KICAD3D = "/usr/share/kicad/3dmodels"
MM = 0.001
META = json.load(open(os.path.join(WORK, "board.json")))
T = META["thickness"]
BW, BH = META["width"], META["height"]


def P(x, y, z=0.0):
    """board mm (KiCad x, y down) -> Blender metres"""
    return Vector((x * MM, -y * MM, z * MM))


# --------------------------------------------------------------------------------------------
# materials

_mats = {}


def principled(name, base, rough=0.5, metal=0.0, spec=0.5, coat=0.0, alpha=1.0, emit=None, emit_str=0.0,
               trans=0.0, ior=1.45, sss=0.0, aniso=0.0):
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["IOR"].default_value = ior
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Transmission Weight"].default_value = trans
    b.inputs["Subsurface Weight"].default_value = sss
    b.inputs["Anisotropic"].default_value = aniso
    if sss:
        b.inputs["Subsurface Radius"].default_value = (1.0, 0.8, 0.6)
        b.inputs["Subsurface Scale"].default_value = 0.0015
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = emit_str
    m.diffuse_color = (*base, 1)
    _mats[name] = m
    return m


def lin(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v)


def M():
    """the shared material set (values documented in docs/40-casing/renders.md)"""
    return dict(
        tin=principled("tin plated", (0.80, 0.80, 0.78), rough=0.32, metal=1.0),
        solder=principled("solder SAC305", (0.72, 0.72, 0.73), rough=0.28, metal=1.0),
        gold=principled("ENIG gold", (0.94, 0.73, 0.40), rough=0.25, metal=1.0),
        copper=principled("copper", (0.93, 0.60, 0.47), rough=0.3, metal=1.0),
        steel=principled("stainless", (0.62, 0.61, 0.59), rough=0.3, metal=1.0),
        nickel=principled("nickel shield", (0.64, 0.63, 0.60), rough=0.40, metal=1.0),
        alu=principled("aluminium", (0.91, 0.91, 0.92), rough=0.35, metal=1.0),
        brass=principled("brass", (0.89, 0.72, 0.42), rough=0.3, metal=1.0),
        epoxy=principled("black epoxy", (0.018, 0.018, 0.019), rough=0.55),
        plastic_blk=principled("black PA plastic", (0.022, 0.022, 0.022), rough=0.45),
        pom=principled("black POM actuator", (0.03, 0.028, 0.026), rough=0.6),
        ceramic=principled("ceramic MLCC", (0.36, 0.27, 0.19), rough=0.5),
        res_body=principled("resistor body", (0.02, 0.02, 0.02), rough=0.6),
        nylon_nat=principled("PA natural", (0.70, 0.64, 0.50), rough=0.55, sss=0.4),
        polyimide=principled("polyimide FPC", (0.10, 0.035, 0.004), rough=0.25, sss=0.2)  # Kapton reads dark amber over a black board,
        glass=principled("glass edge", (0.9, 0.95, 0.93), rough=0.02, trans=1.0, ior=1.52),
        polariser=principled("OLED polariser", (0.004, 0.004, 0.005), rough=0.06, spec=0.5),
        led_lens=principled("LED lens", (0.9, 0.9, 0.85), rough=0.15, trans=0.7, ior=1.5),
        module_mask=principled("module mask black", (0.012, 0.012, 0.013), rough=0.34),
        wroom_pcb=principled("module PCB", (0.012, 0.016, 0.035), rough=0.35),
        white_nylon=principled("nylon white", (0.78, 0.76, 0.70), rough=0.5, sss=0.5),
    )


def remap_kicad_material(name, diffuse):
    """KiCad VRML material names -> physical materials"""
    n = name.upper().split(".")[0]
    mm = M()
    if n.startswith("PIN") or n in ("MET-SILVER", "MET-BRONZE"):
        return mm["tin"]
    if n == "MET-COPPER":
        return mm["solder"]  # KiCad draws castellations/pads as copper; on a built board they carry solder
    if n.startswith("MET-ALUMINUM") or n.startswith("MET-"):
        return mm["nickel"]
    if n.startswith("IC-BODY-EPOXY") or n.startswith("PLASTIC-BLACK"):
        return mm["epoxy"]
    if n.startswith("CAP-CERAMIC"):
        return mm["ceramic"]
    if n.startswith("RES-SMD") or n.startswith("RES-THT"):
        return mm["res_body"]
    if n.startswith("BOARD"):
        return mm["wroom_pcb"]
    if n.startswith("LED") or n.startswith("GLASS"):
        return mm["led_lens"]
    if n.startswith("IC-LABEL") or n.startswith("RES-THT-01") or n.startswith("PLASTIC-WHITE"):
        return principled("label " + n, tuple(diffuse[:3]), rough=0.6)
    return principled("kicad " + n, tuple(diffuse[:3]), rough=0.5)


def image_node(nt, path, colorspace="Non-Color", x=-600, y=0):
    n = nt.nodes.new("ShaderNodeTexImage")
    n.image = bpy.data.images.load(path, check_existing=True)
    n.image.colorspace_settings.name = colorspace
    n.interpolation = "Cubic"
    n.location = (x, y)
    return n


def board_surface_material(side):
    name = f"PCB {side} surface"
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    base = image_node(nt, os.path.join(WORK, f"{side}_base.png"), "sRGB", y=300)
    rough = image_node(nt, os.path.join(WORK, f"{side}_rough.png"), y=0)
    metal = image_node(nt, os.path.join(WORK, f"{side}_metal.png"), y=-300)
    nrm = image_node(nt, os.path.join(WORK, f"{side}_normal.png"), y=-600)
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.location = (-250, -600)
    nt.links.new(base.outputs[0], b.inputs["Base Color"])
    nt.links.new(rough.outputs[0], b.inputs["Roughness"])
    nt.links.new(metal.outputs[0], b.inputs["Metallic"])
    nt.links.new(nrm.outputs[0], nm.inputs["Color"])
    nt.links.new(nm.outputs[0], b.inputs["Normal"])
    b.inputs["IOR"].default_value = 1.55  # epoxy acrylate mask
    b.inputs["Coat Weight"].default_value = 0.0
    _mats[name] = m
    return m


def fr4_edge_material():
    """Routed FR4 edge: woven glass plies (7628 ~0.18 mm each) in a tan-green epoxy, black mask skin at
    both faces. Procedural, in object Z."""
    if "FR4 edge" in _mats:
        return _mats["FR4 edge"]
    m = bpy.data.materials.new("FR4 edge")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    # plies: sine of z
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 2 * math.pi / 0.00018
    nt.links.new(sep.outputs["Z"], mul.inputs[0])
    sin = nt.nodes.new("ShaderNodeMath"); sin.operation = "SINE"
    nt.links.new(mul.outputs[0], sin.inputs[0])
    # fibre noise stretched along the edge
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (4000, 4000, 30000)
    nt.links.new(tc.outputs["Object"], mp.inputs[0])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Detail"].default_value = 6
    nt.links.new(mp.outputs[0], nz.inputs[0])
    add = nt.nodes.new("ShaderNodeMath"); add.operation = "MULTIPLY_ADD"
    add.inputs[1].default_value = 0.35
    nt.links.new(sin.outputs[0], add.inputs[0]); nt.links.new(nz.outputs[0], add.inputs[2])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.15
    ramp.color_ramp.elements[0].color = (*lin("#8a8559"), 1)
    ramp.color_ramp.elements[1].position = 0.9
    ramp.color_ramp.elements[1].color = (*lin("#b4ae80"), 1)
    nt.links.new(add.outputs[0], ramp.inputs[0])
    # mask skin within 30 um of each face (board spans z -T..0 mm)
    skin = nt.nodes.new("ShaderNodeMath"); skin.operation = "PINGPONG"
    off = nt.nodes.new("ShaderNodeMath"); off.operation = "ADD"; off.inputs[1].default_value = T * MM / 2
    nt.links.new(sep.outputs["Z"], off.inputs[0])
    ab = nt.nodes.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"
    nt.links.new(off.outputs[0], ab.inputs[0])
    gt = nt.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = T * MM / 2 - 0.00004
    nt.links.new(ab.outputs[0], gt.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
    mix.inputs["B"].default_value = (*lin("#18191a"), 1)
    nt.links.new(gt.outputs[0], mix.inputs["Factor"])
    nt.links.new(ramp.outputs[0], mix.inputs["A"])
    nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.62
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Distance"].default_value = 0.00002
    nt.links.new(nz.outputs[0], bump.inputs["Height"]); nt.links.new(bump.outputs[0], b.inputs["Normal"])
    b.inputs["Subsurface Weight"].default_value = 0.2
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.9, 0.5)
    b.inputs["Subsurface Scale"].default_value = 0.0005
    _mats["FR4 edge"] = m
    return m


# --------------------------------------------------------------------------------------------
# helpers

def link(obj, coll):
    coll.objects.link(obj)
    return obj


def new_obj(name, mesh, coll, mat=None):
    o = bpy.data.objects.new(name, mesh)
    if mat is not None and not mesh.materials:
        mesh.materials.append(mat)
    coll.objects.link(o)
    return o


def box_mesh(name, sx, sy, sz, bevel=0.0, segs=2):
    """box in metres, from (−sx/2,−sy/2,0) to (sx/2,sy/2,sz)"""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * sx, v.co.y * sy, (v.co.z + 0.5) * sz))
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=bevel, segments=segs, affect="EDGES",
                        profile=0.5)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.use_auto_smooth = True
    me.auto_smooth_angle = math.radians(35)
    return me


def cyl_mesh(name, r, h, segs=48, bevel=0.0, r_top=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r if r_top is None else r_top, depth=h)
    for v in bm.verts:
        v.co.z += h / 2
    if bevel > 0:
        top = [e for e in bm.edges if all(abs(v.co.z - h) < 1e-9 for v in e.verts)]
        bmesh.ops.bevel(bm, geom=top, offset=bevel, segments=3, affect="EDGES", profile=0.5)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.use_auto_smooth = True
    me.auto_smooth_angle = math.radians(35)
    return me


def place(o, loc, rz=0.0, flip=False):
    m = Matrix.Translation(loc) @ Matrix.Rotation(math.radians(rz), 4, "Z")
    if flip:
        m = m @ Matrix.Rotation(math.pi, 4, "X")
    o.matrix_world = m
    return o


# --------------------------------------------------------------------------------------------
# board mesh

def build_board(coll, min_drill=0.5):
    cu = bpy.data.curves.new("pcb outline", "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    cu.extrude = T / 2 * MM
    cu.bevel_depth = 0.00003
    cu.bevel_resolution = 1
    for poly in META["outline"]:
        sp = cu.splines.new("POLY")
        sp.points.add(len(poly) - 1)
        for i, (x, y) in enumerate(poly):
            sp.points[i].co = (x * MM, -y * MM, 0, 1)
        sp.use_cyclic_u = True
    holes = [d for d in META["drills"] if d["d"] >= min_drill]
    for d in holes:
        r = d["d"] / 2
        n = 64 if r > 1 else 32
        sp = cu.splines.new("POLY")
        sp.points.add(n - 1)
        for i in range(n):
            a = 2 * math.pi * i / n
            sp.points[i].co = ((d["x"] + r * math.cos(a)) * MM, -(d["y"] + r * math.sin(a)) * MM, 0, 1)
        sp.use_cyclic_u = True
    tmp = bpy.data.objects.new("tmp", cu)
    coll.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    me.name = "PCB"
    for v in me.vertices:
        v.co.z -= T / 2 * MM
    me.materials.append(board_surface_material("F"))
    me.materials.append(board_surface_material("B"))
    me.materials.append(fr4_edge_material())
    me.materials.append(M()["gold"])
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    uv = me.uv_layers.new(name="UVMap")
    outline = META["outline"][0]
    segs = [(outline[i], outline[(i + 1) % len(outline)]) for i in range(len(outline))]

    def dist_outline(x, y):
        best = 1e9
        for (ax, ay), (bx, by) in segs:
            dx, dy = bx - ax, by - ay
            t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
            best = min(best, math.hypot(ax + t * dx - x, ay + t * dy - y))
        return best

    for p in me.polygons:
        nz = p.normal.z
        c = p.center
        if nz > 0.5:
            p.material_index = 0
        elif nz < -0.5:
            p.material_index = 1
        else:
            x, y = c.x / MM, -c.y / MM
            if dist_outline(x, y) < 0.1:
                p.material_index = 2
            else:
                h = min(holes, key=lambda d: (d["x"] - x) ** 2 + (d["y"] - y) ** 2)
                p.material_index = 3 if h["plated"] else 2
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.x / MM / BW, 1 + co.y / MM / BH)
        p.use_smooth = abs(nz) < 0.5  # flat faces stay flat: long fan triangles would smear normals
    me.use_auto_smooth = True
    me.auto_smooth_angle = math.radians(40)
    return new_obj("PCB", me, coll)


# --------------------------------------------------------------------------------------------
# KiCad VRML models

_model_cache = {}
SUBST = {
    "ESP32-WROOM-32D.wrl": "RF_Module.3dshapes/ESP32-WROOM-32.wrl",
    "VQFN-16-1EP_3x3mm_P0.5mm_EP1.6x1.6mm.wrl": "Package_DFN_QFN.3dshapes/WQFN-16-1EP_3x3mm_P0.5mm_EP1.6x1.6mm.wrl",
}
CUSTOM = ("SW_PUSH-12mm", "MagneticBuzzer_CUI_CMT-8504", "Jack_3.5mm_CUI_SJ-3524", "microSD_HC_Hirose_DM3AT",
          "USB_C_Receptacle_HRO_TYPE-C-31-M-12", "JST_PH_S2B-PH-SM4-TB", "PinHeader_1x04")


def kicad_model_mesh(path):
    """import a KiCad .wrl once, return one joined mesh in metres, KiCad axes (Z up)"""
    base = path.split("/")[-1]
    if base in SUBST:
        rel = SUBST[base]
    else:
        rel = path.split("}/")[-1]
    full = os.path.join(KICAD3D, rel)
    if full in _model_cache:
        return _model_cache[full]
    if not os.path.exists(full):
        print("MISSING model", full)
        _model_cache[full] = None
        return None
    addon_utils.enable("io_scene_x3d")
    before = set(bpy.data.objects)
    mats_before = set(bpy.data.materials)
    bpy.ops.import_scene.x3d(filepath=full)
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    conv = Matrix.Scale(2.54 * MM, 4) @ Euler((math.pi / 2, 0, math.pi)).to_matrix().to_4x4().inverted()
    bm = bmesh.new()
    mats = []
    for o in meshes:
        me = o.data.copy()
        me.transform(conv @ o.matrix_world)
        idx_map = []
        for ms in me.materials:
            nm = remap_kicad_material(ms.name, ms.diffuse_color) if ms else M()["epoxy"]
            if nm not in mats:
                mats.append(nm)
            idx_map.append(mats.index(nm))
        for p in me.polygons:
            p.material_index = idx_map[p.material_index] if idx_map else 0
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    for o in new:
        bpy.data.objects.remove(o)
    out = bpy.data.meshes.new("mdl " + base)
    bm.to_mesh(out)
    bm.free()
    for m_ in mats:
        out.materials.append(m_)
    for p in out.polygons:
        p.use_smooth = True
    out.use_auto_smooth = True
    out.auto_smooth_angle = math.radians(30)
    # remove the importer's own materials
    keep = set(_mats.values())
    for ms in list(bpy.data.materials):
        if ms not in mats_before and ms not in keep and ms.users == 0:
            bpy.data.materials.remove(ms)
    _model_cache[full] = out
    return out


FLIP_AXIS = "X"  # KiCad 7 3D viewer: Ry(pi) @ Rz(pi) == Rx(pi) for flipped footprints (checked: antenna lands on the notch)


def fp_matrix(fp, z_top=0.0):
    side_b = fp["side"] == "B"
    m = Matrix.Translation(P(fp["x"], fp["y"], -T if side_b else z_top))
    m = m @ Matrix.Rotation(math.radians(fp["rot"]), 4, "Z")
    if side_b:
        m = m @ Matrix.Rotation(math.pi, 4, FLIP_AXIS)
    return m


def model_matrix(md):
    o = md["offset"]
    r = md["rot"]
    s = md["scale"]
    return (Matrix.Translation(Vector(o) * MM) @ Matrix.Rotation(math.radians(-r[2]), 4, "Z")
            @ Matrix.Rotation(math.radians(-r[1]), 4, "Y") @ Matrix.Rotation(math.radians(-r[0]), 4, "X")
            @ Matrix.Diagonal((*s, 1)))


# --------------------------------------------------------------------------------------------
# custom parts (no KiCad model in this library install, or the module itself)

def pads_bbox(fp):
    xs = [p["x"] for p in fp["pads"]]
    ys = [p["y"] for p in fp["pads"]]
    return min(xs), min(ys), max(xs), max(ys)


def solder_fillet(coll, x, y, z, down, r=0.9, h=0.7, name="fillet"):
    me = _shared("fillet", lambda: cone_fillet_mesh())
    o = new_obj(name, me, coll)
    m = Matrix.Translation(P(x, y, z)) @ Matrix.Diagonal((r, r, h if not down else -h, 1))
    o.matrix_world = m
    return o


_shared_meshes = {}


def _shared(key, fn):
    if key not in _shared_meshes:
        _shared_meshes[key] = fn()
    return _shared_meshes[key]


def cone_fillet_mesh():
    """unit solder fillet: concave cone r=1 mm at base, height 1 mm, around a 0.35 mm pin"""
    bm = bmesh.new()
    rings = 8
    segs = 32
    verts = []
    for i in range(rings + 1):
        t = i / rings
        r = 0.32 + (1 - 0.32) * (1 - t) ** 2.2
        z = t
        ring = [bm.verts.new((r * math.cos(2 * math.pi * k / segs) * MM, r * math.sin(2 * math.pi * k / segs) * MM, z * MM))
                for k in range(segs)]
        verts.append(ring)
    for i in range(rings):
        for k in range(segs):
            bm.faces.new((verts[i][k], verts[i][(k + 1) % segs], verts[i + 1][(k + 1) % segs], verts[i + 1][k]))
    me = bpy.data.meshes.new("solder fillet")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(M()["solder"])
    return me


def tact_switch_mesh():
    """12 x 12 x 4.3 mm THT tact key (XUNPU TS-1010DGD-BR04326, LCSC C720424, adopted on BOARD.md; no
    datasheet, so the button shape follows the casing CAD: 4 x 4 mm square, 0.8 mm above the cover).
    Body 12 x 12 x 3.2 black PA, 0.3 mm stainless cover with side tabs and four dimples."""
    mm_ = M()
    parts = []
    body = box_mesh("sw body", 12 * MM, 12 * MM, 3.2 * MM, bevel=0.25 * MM)
    parts.append((body, mm_["plastic_blk"], Matrix()))
    cover = box_mesh("sw cover", 12.1 * MM, 12.1 * MM, 0.3 * MM, bevel=0.12 * MM)
    parts.append((cover, mm_["steel"], Matrix.Translation((0, 0, 3.2 * MM))))
    for sx in (-1, 1):
        tab = box_mesh("sw tab", 0.3 * MM, 3.0 * MM, 2.4 * MM, bevel=0.05 * MM)
        parts.append((tab, mm_["steel"], Matrix.Translation((sx * 6.15 * MM, 0, 1.0 * MM))))
    for sx in (-1, 1):
        for sy in (-1, 1):
            dim = cyl_mesh("sw dimple", 0.6 * MM, 0.06 * MM, segs=24, r_top=0.35 * MM)
            parts.append((dim, mm_["steel"], Matrix.Translation((sx * 4.2 * MM, sy * 4.2 * MM, 3.5 * MM))))
    act = box_mesh("sw button", 4.0 * MM, 4.0 * MM, 0.85 * MM, bevel=0.25 * MM)
    parts.append((act, mm_["pom"], Matrix.Translation((0, 0, 3.45 * MM))))
    # four J-legs: flat 0.7 x 0.3 strips coming out of the body sides and down through the board
    for sx in (-1, 1):
        for sy in (-1, 1):
            leg = box_mesh("sw leg", 0.7 * MM, 0.3 * MM, (T + 1.0 + 1.0) * MM)  # leads trimmed to ~1 mm
            parts.append((leg, mm_["tin"], Matrix.Translation((sx * 6.25 * MM, sy * 2.5 * MM, -(T + 1.0) * MM))))
            foot = box_mesh("sw foot", 0.7 * MM, 0.8 * MM, 0.3 * MM)
            parts.append((foot, mm_["tin"], Matrix.Translation((sx * 6.1 * MM, sy * 2.5 * MM, 0.5 * MM))))
    return join_parts("tact 12x12x4.3", parts)


def join_parts(name, parts):
    bm = bmesh.new()
    mats = []
    for me, mat, mtx in parts:
        me2 = me.copy()
        me2.transform(mtx)
        if mat not in mats:
            mats.append(mat)
        for p in me2.polygons:
            p.material_index = mats.index(mat)
        bm.from_mesh(me2)
        bpy.data.meshes.remove(me2)
        if me.users == 0:
            bpy.data.meshes.remove(me)
    out = bpy.data.meshes.new(name)
    bm.to_mesh(out)
    bm.free()
    for m_ in mats:
        out.materials.append(m_)
    out.use_auto_smooth = True
    out.auto_smooth_angle = math.radians(35)
    for p in out.polygons:
        p.use_smooth = True
    return out


def stadium_mesh(name, w, h, length, segs=16):
    """USB-C shell profile (w x h, ends fully round) extruded along +Y by length"""
    r = h / 2
    pts = []
    for i in range(segs + 1):
        a = -math.pi / 2 + math.pi * i / segs
        pts.append((w / 2 - r + r * math.cos(a), r * math.sin(a)))
    for i in range(segs + 1):
        a = math.pi / 2 + math.pi * i / segs
        pts.append((-w / 2 + r + r * math.cos(a), r * math.sin(a)))
    bm = bmesh.new()
    a_ = [bm.verts.new((x, 0, z)) for x, z in pts]
    b_ = [bm.verts.new((x, length, z)) for x, z in pts]
    n = len(pts)
    for i in range(n):
        bm.faces.new((a_[i], a_[(i + 1) % n], b_[(i + 1) % n], b_[i]))
    bm.faces.new(list(reversed(a_)))
    bm.faces.new(b_)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.use_auto_smooth = True
    me.auto_smooth_angle = math.radians(35)
    return me


def text_mesh(text, size_mm, coll, font=None, extrude=0.0):
    cu = bpy.data.curves.new("txt", "FONT")
    cu.body = text
    cu.size = size_mm * MM
    cu.extrude = extrude
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    if font:
        cu.font = font
    tmp = bpy.data.objects.new("tmp", cu)
    coll.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp)
    return me


def mono_font():
    for p in ["/usr/share/fonts/truetype/ibm-plex/IBMPlexMono-Regular.ttf",
              "/usr/share/fonts/opentype/ibm-plex/IBMPlexMono-Regular.otf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"]:
        if os.path.exists(p):
            return bpy.data.fonts.load(p, check_existing=True)
    return None


# OLED -------------------------------------------------------------------------------------

def oled_screen_image(png_name="04-sd-paused.png"):
    """128 x 64 bitmap from the interaction team's screen render, drawn as real OLED pixels
    (0.21 mm lit square on a 0.23 mm pitch) at 8 texels per pixel."""
    src = os.path.join(ROOT, "docs", "20-interaction", "screens", png_name)
    out = os.path.join(WORK, "oled_" + png_name)
    from PIL import Image
    im = Image.open(src).convert("L")
    sx = im.width / 128
    sy = im.height / 64
    k = 8
    dst = Image.new("L", (128 * k, 64 * k), 0)
    px = dst.load()
    s = im.load()
    for j in range(64):
        for i in range(128):
            v = s[int(i * sx + sx / 2), int(j * sy + sy / 2)]
            if v > 100:
                for yy in range(1, k - 1):
                    for xx in range(1, k - 1):
                        px[i * k + xx, j * k + yy] = 255
    dst.save(out)
    return out


def oled_module(coll, cx, cy, z0, screen_png="04-sd-paused.png", lit=True):
    """1.3 in 128x64 SH1106 I2C module, ~35.4 x 33.5 mm, black PCB variant (ASSUMPTION: most sellers
    stock blue; black exists and suits the black board). Panel 34.5 x 23 x 1.5 mm, active area
    29.42 x 14.70 mm. FPC wraps round the lower edge of the module board."""
    mm_ = M()
    objs = []
    W_, H_ = 35.4, 33.5
    t_pcb = 1.6
    pcb = box_mesh("oled pcb", W_ * MM, H_ * MM, t_pcb * MM, bevel=0.05 * MM)
    o = new_obj("OLED module PCB", pcb, coll, module_board_material(W_, H_))
    uv_planar(pcb, W_, H_)
    place(o, P(cx, cy, z0))
    objs.append(o)
    # mounting holes: dark discs on top (drawn in the texture), header pins pass at the top edge
    # panel stack, centred 1.0 mm below module centre
    py = cy + 1.0
    lower = box_mesh("oled glass lower", 34.5 * MM, 23.0 * MM, 0.7 * MM, bevel=0.04 * MM)
    o = new_obj("OLED glass lower", lower, coll, mm_["glass"]); place(o, P(cx, py, z0 + t_pcb + 0.3)); objs.append(o)
    # black adhesive tape under the glass so the board does not show through
    tape = box_mesh("oled tape", 34.0 * MM, 22.5 * MM, 0.3 * MM)
    o = new_obj("OLED tape", tape, coll, mm_["epoxy"]); place(o, P(cx, py, z0 + t_pcb)); objs.append(o)
    upper = box_mesh("oled glass upper", 34.5 * MM, 19.6 * MM, 0.55 * MM, bevel=0.03 * MM)
    uv_planar(upper, 34.5, 19.6)
    o = new_obj("OLED panel", upper, coll, oled_panel_material(screen_png, lit, 34.5, 19.6, 0.4))
    upper.materials.append(mm_["glass"])
    for p_ in upper.polygons:  # only the top face carries the pixel image; edges and bevels are plain glass
        p_.material_index = 0 if p_.normal.z > 0.99 else 1
    place(o, P(cx, py - 1.6, z0 + t_pcb + 1.25)); objs.append(o)  # glass top at z0 + 3.4 (CAD: 5.9)
    # FPC: from the panel's lower edge, over the module edge, to the back
    fpc_w = 12.0
    yb = py + 23.0 / 2  # lower edge of glass (KiCad y grows down)
    flat = box_mesh("fpc flat", fpc_w * MM, (cy + H_ / 2 - yb) * MM, 0.1 * MM)
    o = new_obj("OLED FPC", flat, coll, mm_["polyimide"])
    place(o, P(cx, (yb + cy + H_ / 2) / 2, z0 + t_pcb + 0.3)); objs.append(o)
    bend = bpy.data.meshes.new("fpc bend")
    bm = bmesh.new()
    rr = (t_pcb + 0.5) / 2
    n = 12
    rows = []
    for i in range(n + 1):
        a = math.pi / 2 - math.pi * i / n
        yy = rr * math.cos(a)
        zz = rr * math.sin(a)
        rows.append([bm.verts.new((s * fpc_w / 2 * MM, yy * MM, zz * MM)) for s in (-1, 1)])
    for i in range(n):
        bm.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]))
    sol = bmesh.ops.solidify  # noqa
    bm.to_mesh(bend)
    bm.free()
    for p in bend.polygons:
        p.use_smooth = True
    o = new_obj("OLED FPC bend", bend, coll, mm_["polyimide"])
    o.modifiers.new("thick", "SOLIDIFY").thickness = 0.1 * MM
    place(o, P(cx, cy + H_ / 2, z0 + t_pcb / 2 + 0.05)); objs.append(o)
    return objs


def uv_planar(me, w, h):
    uv = me.uv_layers.new()
    for p in me.polygons:
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.x / MM / w + 0.5, co.y / MM / h + 0.5)


def module_board_material(w, h):
    """texture for the OLED module top: black mask, white silk pin names, gold header pads and M2 holes"""
    from PIL import Image, ImageDraw, ImageFont
    k = 40
    im = Image.new("RGB", (int(w * k), int(h * k)), (24, 25, 26))
    d = ImageDraw.Draw(im)
    gold = (238, 196, 120)
    for (x, y) in [(2.0, 2.0), (w - 2.0, 2.0), (2.0, h - 2.0), (w - 2.0, h - 2.0)]:
        d.ellipse([(x - 2.0) * k, (y - 2.0) * k, (x + 2.0) * k, (y + 2.0) * k], fill=gold)
        d.ellipse([(x - 1.1) * k, (y - 1.1) * k, (x + 1.1) * k, (y + 1.1) * k], fill=(10, 10, 10))
    labels = ["GND", "VCC", "SCL", "SDA"]
    try:
        fnt = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", int(0.9 * k))
    except Exception:
        fnt = None
    for i, lab in enumerate(labels):
        x = w / 2 - 3.81 + 2.54 * i
        d.ellipse([(x - 0.85) * k, (1.5 - 0.85) * k, (x + 0.85) * k, (1.5 + 0.85) * k], fill=gold)
        d.text((x * k, 3.2 * k), lab, fill=(230, 228, 220), font=fnt, anchor="mt")
    path = os.path.join(WORK, "oled_module_top.png")
    im.save(path)
    m = bpy.data.materials.new("OLED module board")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    t = image_node(nt, path, "sRGB")
    nt.links.new(t.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.36
    return m


def oled_pixel_material(path, lit):
    m = bpy.data.materials.new("OLED pixels")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    out = nt.nodes["Material Output"]
    t = image_node(nt, path, "Non-Color")
    t.interpolation = "Closest"
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.86, 0.92, 1.0, 1)  # white OLED, a little cool
    em.inputs["Strength"].default_value = 0.0
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 6.0 if lit else 0.0
    nt.links.new(t.outputs[0], mul.inputs[0])
    nt.links.new(mul.outputs[0], em.inputs["Strength"])
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse")
    dif.inputs["Color"].default_value = (0.008, 0.008, 0.009, 1)
    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(em.outputs[0], add.inputs[0]); nt.links.new(dif.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs[0])
    m["emit_node"] = mul.name
    return m


def oled_polariser_material():
    """thin glossy dark film, mostly transparent so the pixels show through"""
    if "OLED polariser film" in _mats:
        return _mats["OLED polariser film"]
    m = bpy.data.materials.new("OLED polariser film")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.5, 0.5, 0.5, 1)
    b.inputs["Roughness"].default_value = 0.04
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = 1.5
    mix = nt.nodes.new("ShaderNodeMixShader")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0.45, 0.45, 0.45, 1)  # a polariser passes ~45 %
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Roughness"].default_value = 0.05
    fres = nt.nodes.new("ShaderNodeFresnel"); fres.inputs["IOR"].default_value = 1.5
    nt.links.new(fres.outputs[0], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(glossy.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes["Material Output"].inputs[0])
    _mats["OLED polariser film"] = m
    return m


def esp32_label(coll, fp):
    """laser-etched text on the RF can (plain text only; no Espressif logo is drawn)"""
    font = mono_font()
    lines = ["ESP32-WROOM-32E", "", "ESP32-D0WD-V3", "N4  4MB"]
    mat = principled("laser etch", (0.30, 0.30, 0.29), rough=0.7, metal=0.6)
    objs = []
    for i, ln in enumerate(lines):
        if not ln:
            continue
        me = text_mesh(ln, 1.3 if i == 0 else 1.0, coll, font)
        me.materials.append(mat)
        o = new_obj("U1 label", me, coll)
        # module body: can top is ~3.1 mm below the board's back face. Text reads correctly when the
        # back of the board is viewed with the antenna at the left.
        local = Matrix.Translation((0, (-1.0 - 2.0 * i) * MM, 0)) @ Matrix.Rotation(math.pi, 4, "Z")
        objs.append((o, local))
    return objs


# --------------------------------------------------------------------------------------------
# populate

def populate(coll, with_oled=True, screen_png="04-sd-paused.png", lit=True):
    mm_ = M()
    made = []
    tact = None
    for fp in META["footprints"]:
        ref = fp["ref"]
        fpid = fp["fpid"]
        side_b = fp["side"] == "B"
        zsign = -1 if side_b else 1
        zface = -T if side_b else 0.0
        if any(k in fpid for k in CUSTOM):
            x0, y0, x1, y1 = pads_bbox(fp)
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            if "SW_PUSH-12mm" in fpid:
                if tact is None:
                    tact = tact_switch_mesh()
                o = new_obj(ref, tact, coll)
                place(o, P(cx, cy, 0))
                for p in fp["pads"]:
                    solder_fillet(coll, p["x"], p["y"], -T, True, r=1.05, h=0.75)
            elif "PinHeader_1x04" in fpid:
                body = box_mesh("hdr", 10.16 * MM, 2.5 * MM, 2.5 * MM, bevel=0.15 * MM)
                o = new_obj(ref, body, coll, mm_["plastic_blk"]); place(o, P(cx, cy, 0))
                for p in fp["pads"]:
                    pin = box_mesh("pin", 0.64 * MM, 0.64 * MM, (T + 1.5 + 2.5 + 1.2 + 0.8) * MM, bevel=0.1 * MM)
                    o2 = new_obj(ref + " pin", pin, coll, mm_["gold"]); place(o2, P(p["x"], p["y"], -T - 1.5))
                    solder_fillet(coll, p["x"], p["y"], -T, True, r=0.85, h=0.8)
                    solder_fillet(coll, p["x"], p["y"], 2.5 + 1.2, False, r=0.8, h=0.7)
            elif "MagneticBuzzer" in fpid:
                body = box_mesh("buzzer", 8.5 * MM, 8.5 * MM, 3.0 * MM, bevel=0.3 * MM)
                o = new_obj(ref, body, coll, mm_["epoxy"]); place(o, P(fp["x"], fp["y"], zface), flip=side_b)
                hole = cyl_mesh("buzzer hole", 1.0 * MM, 0.05 * MM)
                o2 = new_obj(ref + " port", hole, coll, principled("hole dark", (0.0, 0.0, 0.0), rough=1.0))
                place(o2, P(fp["x"], fp["y"], zface - 3.0 * zsign + 0.0), flip=side_b)
            elif "Jack_3.5mm" in fpid:
                # CUI SJ-3524-SMT: body ~ 6.0 wide x 14 long x 5 high, barrel at the board top edge
                L = 14.0
                body = box_mesh("jack", 6.0 * MM, L * MM, 5.0 * MM, bevel=0.3 * MM)
                o = new_obj(ref, body, coll, mm_["plastic_blk"])
                place(o, P(cx, 0.6 + L / 2, zface), flip=side_b)
                snout = cyl_mesh("jack snout", 2.6 * MM, 1.4 * MM, bevel=0.2 * MM)
                o2 = new_obj(ref + " snout", snout, coll, mm_["plastic_blk"])
                o2.matrix_world = Matrix.Translation(P(cx, 0.75, zface + zsign * 2.5)) @ Matrix.Rotation(math.pi / 2, 4, "X")
                bore = cyl_mesh("jack bore", 1.8 * MM, 0.3 * MM)
                o3 = new_obj(ref + " bore", bore, coll, principled("hole dark", (0, 0, 0), rough=1))
                o3.matrix_world = Matrix.Translation(P(cx, -0.66, zface + zsign * 2.5)) @ Matrix.Rotation(math.pi / 2, 4, "X")
                for p in fp["pads"]:
                    if p["smd"]:
                        tab = box_mesh("jack tab", min(p["w"], 2.0) * MM, min(p["h"], 1.6) * MM, 0.25 * MM)
                        o4 = new_obj(ref + " tab", tab, coll, mm_["tin"]); place(o4, P(p["x"], p["y"], zface), flip=side_b)
            elif "microSD" in fpid:
                body = box_mesh("sd shell", 14.0 * MM, 15.0 * MM, 1.98 * MM, bevel=0.15 * MM)
                o = new_obj(ref, body, coll, mm_["steel"]); place(o, P(7.0, cy + 0.3, zface), flip=side_b)
                slot = box_mesh("sd slot", 0.1 * MM, 11.2 * MM, 1.0 * MM)
                o2 = new_obj(ref + " slot", slot, coll, principled("hole dark", (0, 0, 0), rough=1))
                place(o2, P(-0.02, cy + 0.3, zface + zsign * 0.45), flip=side_b)
            elif "USB_C" in fpid:
                L = 7.35
                sh = stadium_mesh("usb shell", 8.94 * MM, 3.26 * MM, L * MM)
                o = new_obj(ref, sh, coll, mm_["steel"])
                o.matrix_world = Matrix.Translation(P(cx, BH + 0.6, zface + zsign * 1.63)) @ Matrix.Rotation(0, 4, "Z")
                o.modifiers.new("shell", "SOLIDIFY").thickness = 0.25 * MM
                inner = stadium_mesh("usb tongue", 6.6 * MM, 0.7 * MM, 4.0 * MM)
                o2 = new_obj(ref + " tongue", inner, coll, mm_["epoxy"])
                o2.matrix_world = Matrix.Translation(P(cx, BH - 0.2, zface + zsign * 1.63))
                for p in fp["pads"]:
                    if not p["smd"]:
                        solder_fillet(coll, p["x"], p["y"], zface, side_b, r=0.9, h=0.6)
            elif "JST_PH" in fpid:
                body = box_mesh("jst", 6.0 * MM, 4.7 * MM, 4.75 * MM, bevel=0.15 * MM)
                o = new_obj(ref, body, coll, mm_["nylon_nat"]); place(o, P(cx, 114.6, zface), flip=side_b)
                for p in fp["pads"]:
                    tab = box_mesh("jst tab", p["w"] * 0.8 * MM, p["h"] * 0.8 * MM, 0.3 * MM)
                    o2 = new_obj(ref + " tab", tab, coll, mm_["tin"]); place(o2, P(p["x"], p["y"], zface), flip=side_b)
            made.append(ref)
            continue
        for md in fp["models"]:
            me = kicad_model_mesh(md["file"])
            if me is None:
                continue
            o = new_obj(ref, me, coll)
            o.matrix_world = fp_matrix(fp) @ model_matrix(md)
            made.append(ref)
            if ref == "U1":
                for lab, local in esp32_label(coll, fp):
                    lab.matrix_world = fp_matrix(fp) @ Matrix.Translation((0, 0, 3.15 * MM)) @ Matrix.Rotation(-math.pi / 2, 4, "Z") @ local
    if with_oled:
        j3 = [f for f in META["footprints"] if f["ref"] == "J3"][0]
        oled_module(coll, 38.0, 19.75, 2.5, screen_png, lit)
    return made


# --------------------------------------------------------------------------------------------
# studio

def studio(coll, center=Vector((0, 0, 0)), floor_z=0.0, bg=0.55, key_power=40.0, scale=1.0, flag=True):
    """light-grey paper sweep, a big soft key from front-left above, an overhead scrim for the broad
    reflection across the black board, a weak fill, and a thin rim strip behind. No HDRI."""
    s = scale
    # sweep: floor 1.6 m deep curving into a 0.8 m wall
    bm = bmesh.new()
    prof = []
    for i in range(10):
        prof.append((-0.9 * s + i * 0.1 * s, 0.0))
    R = 0.35 * s
    for i in range(1, 17):
        a = math.pi / 2 * i / 16
        prof.append((0.0 + R * math.sin(a), R - R * math.cos(a)))
    prof.append((R, 1.2 * s))
    rows = []
    for (yy, zz) in prof:
        rows.append([bm.verts.new((x * s, yy + 0.35 * s, zz)) for x in (-1.2, 1.2)])
    for i in range(len(rows) - 1):
        bm.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]))
    me = bpy.data.meshes.new("sweep")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    paper = principled("paper sweep", (bg, bg, bg * 0.98), rough=0.9)
    o = new_obj("Sweep", me, coll, paper)
    o.location = (center.x, center.y, floor_z)
    lights = []

    def area(name, size, size_y, loc, power, temp=None, spread=180):
        L = bpy.data.lights.new(name, "AREA")
        L.shape = "RECTANGLE"
        L.size = size
        L.size_y = size_y
        L.energy = power
        L.spread = math.radians(spread)
        if temp:
            L.color = temp
        ob = bpy.data.objects.new(name, L)
        coll.objects.link(ob)
        ob.location = center + Vector(loc)
        d = (center - ob.location)
        ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        ob.visible_camera = False
        lights.append(ob)
        return ob

    area("Key softbox", 0.6 * s, 0.45 * s, (-0.55 * s, -0.35 * s, 0.45 * s), key_power, (1.0, 0.97, 0.93), spread=60)
    area("Top scrim", 0.5 * s, 0.35 * s, (0.30 * s, 0.10 * s, 0.60 * s), key_power * 0.3, (1.0, 1.0, 1.0))
    area("Fill", 0.8 * s, 0.8 * s, (0.65 * s, -0.35 * s, 0.20 * s), key_power * 0.15, (0.95, 0.97, 1.0))
    area("Rim strip", 0.7 * s, 0.07 * s, (0.10 * s, 0.26 * s, 0.07 * s), key_power * 0.12)
    if flag:
        fm = bpy.data.meshes.new("flag")
        fm.from_pydata([(-0.5 * s, 0, 0), (0.5 * s, 0, 0), (0.5 * s, 0, 0.45 * s), (-0.5 * s, 0, 0.45 * s)], [], [(0, 1, 2, 3)])
        fo = new_obj("Black flag", fm, coll, principled("black flag", (0.01, 0.01, 0.01), rough=0.95))
        fo.location = center + Vector((0, 0.30 * s, 0.16 * s))
        fo.visible_camera = False
    w = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.8, 0.8, 0.8, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.025
    return o, lights


def camera(coll, name, loc, target, lens=100.0, fstop=8.0, focus=None, ortho=None, sensor=36.0):
    c = bpy.data.cameras.new(name)
    c.lens = lens
    c.sensor_width = sensor
    c.sensor_fit = "AUTO"
    c.clip_start = 0.005
    c.clip_end = 20
    if ortho:
        c.type = "ORTHO"
        c.ortho_scale = ortho
    else:
        c.dof.use_dof = True
        c.dof.aperture_fstop = fstop
        c.dof.focus_distance = (Vector(loc) - Vector(focus if focus is not None else target)).length
        c.dof.aperture_blades = 7
        c.dof.aperture_ratio = 1.0
    o = bpy.data.objects.new(name, c)
    coll.objects.link(o)
    o.location = loc
    d = Vector(target) - Vector(loc)
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return o


def cycles_settings(scene, samples=256, res=(2400, 3200), final=True):
    scene.render.engine = "CYCLES"
    cy = scene.cycles
    cy.device = "CPU"
    cy.samples = samples
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.01
    cy.max_bounces = 8
    cy.diffuse_bounces = 3
    cy.glossy_bounces = 4
    cy.transmission_bounces = 6
    cy.transparent_max_bounces = 6
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    cy.blur_glossy = 0.5
    cy.sample_clamp_indirect = 8.0
    try:
        cy.denoiser = "OPENIMAGEDENOISE"
    except TypeError:
        pass
    cy.use_denoising = final  # takes effect in the owner's Blender (with OIDN); our build denoises outside
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.0
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_depth = "16"
    scene.render.threads_mode = "AUTO"
    vl = scene.view_layers[0]
    vl.cycles.denoising_store_passes = True


def clean_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear()
    _model_cache.clear()
    _shared_meshes.clear()


OLED_EMIT = 4.0  # emission strength of a lit pixel (tuned so white text sits just under clipping)


def oled_panel_material(png_name, lit, w, h, dy):
    """top glass of the OLED seen from outside: dark glossy glass, black inactive border printed under
    it, the 128 x 64 pixel matrix (0.21 mm lit squares, 0.23 mm pitch) in the active area"""
    from PIL import Image
    src = os.path.join(ROOT, "docs", "20-interaction", "screens", png_name)
    k = 60  # texels per mm
    im = Image.open(src).convert("L")
    sx, sy = im.width / 128, im.height / 64
    s = im.load()
    W_, H_ = int(w * k), int(h * k)
    emis = Image.new("L", (W_, H_), 0)
    base = Image.new("L", (W_, H_), 2)
    ep, bp = emis.load(), base.load()
    aw, ah = 29.42, 14.70
    x0 = (w - aw) / 2 * k
    y0 = (h / 2 + dy - ah / 2) * k
    pitch = aw / 128 * k
    lit_sz = 0.21 / 0.23
    for j in range(64):
        for i in range(128):
            v = s[int(i * sx + sx / 2), int(j * sy + sy / 2)] > 100
            xa = x0 + i * pitch + pitch * (1 - lit_sz) / 2
            ya = y0 + j * pitch + pitch * (1 - lit_sz) / 2
            for yy in range(int(ya), int(ya + pitch * lit_sz)):
                for xx in range(int(xa), int(xa + pitch * lit_sz)):
                    if v:
                        ep[xx, yy] = 255
                    bp[xx, yy] = 5
    pe = os.path.join(WORK, "oled_emit_" + png_name)
    pb = os.path.join(WORK, "oled_base_" + png_name)
    emis.save(pe)
    base.save(pb)
    m = bpy.data.materials.new("OLED panel")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tb = image_node(nt, pb, "Non-Color", y=200)
    te = image_node(nt, pe, "Non-Color", y=-200)
    tb.interpolation = te.interpolation = "Linear"
    nt.links.new(tb.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.03
    b.inputs["IOR"].default_value = 1.52
    b.inputs["Emission Color"].default_value = (0.85, 0.92, 1.0, 1)
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.name = "pixel strength"
    mul.inputs[1].default_value = OLED_EMIT if lit else 0.0
    nt.links.new(te.outputs[0], mul.inputs[0])
    nt.links.new(mul.outputs[0], b.inputs["Emission Strength"])
    return m
