"""Technical drawing sheets for the FR4 Deck v2 casing, built from the live CAD model.

Called by deck_case.py. Writes casing/renders/drawings/FR4-C-001-sheet1.svg/.pdf (views, section,
key stack detail), FR4-C-001-sheet2.svg/.pdf (exploded view, parts list, assembly order) and a
combined FR4-C-001.pdf. Third-angle projection, A3, mm.
"""
import math
import os

from build123d import Box, Compound, Pos

SHEET_W, SHEET_H = 420.0, 297.0
FONT = "IBM Plex Mono"
LW_VIS, LW_THIN, LW_DIM = 0.35, 0.18, 0.13
OUTDIR = None


# ------------------------------------------------------------------ geometry helpers
def edge_pts(e):
    if e.geom_type.name == "LINE":
        a, b = e.position_at(0), e.position_at(1)
        return [(a.X, a.Y), (b.X, b.Y)]
    n = max(4, min(48, int(e.length / 0.4)))
    return [(p.X, p.Y) for p in (e.position_at(i / n) for i in range(n + 1))]


def project(shapes, viewpoint, up, look_at=(0, 0, 0)):
    if not shapes:
        return []
    vis, _hid = Compound(shapes).drawing_view(viewpoint, up, look_at)
    return [edge_pts(e) for e in vis if e.length > 1e-3]


class Sheet:
    def __init__(self):
        self.out = []

    def add(self, s):
        self.out.append(s)

    def polys(self, polys, ox, oy, s, lw=LW_VIS, clip=None, color="#111"):
        d = []
        for pl in polys:
            d.append("M" + " L".join(f"{ox + u * s:.2f},{oy - v * s:.2f}" for u, v in pl))
        cp = f' clip-path="url(#{clip})"' if clip else ""
        self.add(f'<path d="{" ".join(d)}" fill="none" stroke="{color}" stroke-width="{lw}" stroke-linejoin="round" stroke-linecap="round"{cp}/>')

    def text(self, x, y, t, size=2.5, anchor="start", weight="normal", rot=0):
        tr = f' transform="rotate({rot} {x:.2f} {y:.2f})"' if rot else ""
        t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        self.add(f'<text x="{x:.2f}" y="{y:.2f}" font-family="{FONT}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="#111"{tr}>{t}</text>')

    def line(self, x1, y1, x2, y2, lw=LW_DIM, dash=None):
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="#111" stroke-width="{lw}"{da}/>')

    def rect(self, x, y, w, h, lw=LW_THIN, fill="none"):
        self.add(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{fill}" stroke="#111" stroke-width="{lw}"/>')

    def arrow(self, x, y, ang):
        a = math.radians(ang)
        L, W = 2.2, 0.6
        p1 = (x - L * math.cos(a) + W * math.sin(a), y - L * math.sin(a) - W * math.cos(a))
        p2 = (x - L * math.cos(a) - W * math.sin(a), y - L * math.sin(a) + W * math.cos(a))
        self.add(f'<path d="M{x:.2f},{y:.2f} L{p1[0]:.2f},{p1[1]:.2f} L{p2[0]:.2f},{p2[1]:.2f} Z" fill="#111"/>')

    def dim_h(self, x1, x2, y_feat, y_dim, label, size=2.5):
        """Horizontal dimension between sheet x1 and x2, features at y_feat, dimension line at y_dim."""
        g = 1.0 if y_dim < y_feat else -1.0
        for x in (x1, x2):
            self.line(x, y_feat - g * 0.8, x, y_dim - g * 1.5)
        self.line(x1, y_dim, x2, y_dim)
        if abs(x2 - x1) > 6:
            self.arrow(x1, y_dim, 180)
            self.arrow(x2, y_dim, 0)
        else:
            self.arrow(x1, y_dim, 0)
            self.arrow(x2, y_dim, 180)
        self.text((x1 + x2) / 2, y_dim - 0.8, label, size, "middle")

    def dim_v(self, y1, y2, x_feat, x_dim, label, size=2.5):
        g = 1.0 if x_dim < x_feat else -1.0
        for y in (y1, y2):
            self.line(x_feat - g * 0.8, y, x_dim - g * 1.5, y)
        self.line(x_dim, y1, x_dim, y2)
        if abs(y2 - y1) > 6:
            self.arrow(x_dim, y1, 270 if y1 < y2 else 90)
            self.arrow(x_dim, y2, 90 if y1 < y2 else 270)
        else:
            self.arrow(x_dim, y1, 90 if y1 < y2 else 270)
            self.arrow(x_dim, y2, 270 if y1 < y2 else 90)
        self.text(x_dim - 0.8, (y1 + y2) / 2, label, size, "middle", rot=-90)

    def svg(self):
        hatch = """
<defs>
 <pattern id="h45" patternUnits="userSpaceOnUse" width="1.2" height="1.2" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="1.2" stroke="#111" stroke-width="0.12"/></pattern>
 <pattern id="h135" patternUnits="userSpaceOnUse" width="0.9" height="0.9" patternTransform="rotate(135)"><line x1="0" y1="0" x2="0" y2="0.9" stroke="#111" stroke-width="0.12"/></pattern>
 <pattern id="hplate" patternUnits="userSpaceOnUse" width="2.4" height="2.4" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="2.4" stroke="#111" stroke-width="0.1"/><line x1="0.6" y1="0" x2="0.6" y2="2.4" stroke="#111" stroke-width="0.1"/></pattern>
 <pattern id="hcross" patternUnits="userSpaceOnUse" width="1.6" height="1.6" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="1.6" stroke="#111" stroke-width="0.1"/><line x1="0" y1="0" x2="1.6" y2="0" stroke="#111" stroke-width="0.1"/></pattern>
 <pattern id="hnylon" patternUnits="userSpaceOnUse" width="0.7" height="0.7" patternTransform="rotate(0)"><line x1="0" y1="0" x2="0" y2="0.7" stroke="#111" stroke-width="0.1"/></pattern>
 CLIPS
</defs>"""
        clips = "\n".join(getattr(self, "clips", []))
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{SHEET_W}mm" height="{SHEET_H}mm" viewBox="0 0 {SHEET_W} {SHEET_H}">'
                + hatch.replace("CLIPS", clips) + f'<rect x="0" y="0" width="{SHEET_W}" height="{SHEET_H}" fill="#fff"/>'
                + "\n".join(self.out) + "</svg>")


def frame(sh, sheet_no, title, scale_note, dc):
    sh.rect(10, 10, SHEET_W - 20, SHEET_H - 20, lw=0.5)
    # title block
    x0, y0, w, h = 250, 252, 160, 35
    sh.rect(x0, y0, w, h, lw=0.35)
    for yy in (y0 + 9, y0 + 17, y0 + 26):
        sh.line(x0, yy, x0 + w, yy, lw=LW_THIN)
    sh.line(x0 + 80, y0 + 9, x0 + 80, y0 + h, lw=LW_THIN)
    sh.line(x0 + 120, y0 + 17, x0 + 120, y0 + h, lw=LW_THIN)
    sh.text(x0 + 2, y0 + 6, title, 3.5, weight="bold")
    sh.text(x0 + 2, y0 + 14, "FR4 Deck v2, casing", 2.5)
    sh.text(x0 + 82, y0 + 14, "Owner: Geo Subash", 2.5)
    sh.text(x0 + 2, y0 + 22.5, f"Drawing FR4-C-001  sheet {sheet_no}/2  rev B", 2.5)
    sh.text(x0 + 82, y0 + 22.5, scale_note, 2.5)
    sh.text(x0 + 122, y0 + 22.5, "Units mm", 2.5)
    sh.text(x0 + 2, y0 + 31.5, "Date 2026-12-26   Third angle", 2.5)
    sh.text(x0 + 82, y0 + 31.5, "Tol. +/-0.2 print", 2.5)
    sh.text(x0 + 122, y0 + 31.5, "+/-0.1 laser", 2.5)
    # third-angle symbol
    sx, sy = x0 + 147, y0 + 4.5
    sh.add(f'<path d="M{sx - 6},{sy - 2} L{sx - 1},{sy - 3} L{sx - 1},{sy + 3} L{sx - 6},{sy + 2} Z" fill="none" stroke="#111" stroke-width="0.2"/>')
    sh.add(f'<circle cx="{sx + 5}" cy="{sy}" r="3" fill="none" stroke="#111" stroke-width="0.2"/><circle cx="{sx + 5}" cy="{sy}" r="1.5" fill="none" stroke="#111" stroke-width="0.2"/>')


# ------------------------------------------------------------------ section helpers
HATCH = {"tray_warmgrey": "url(#h45)", "clear_plate": "url(#hplate)", "cap_offwhite": "url(#h135)",
         "cap_graphite": "url(#h135)", "pcb_black": "#111", "battery_foil": "url(#hcross)",
         "nylon_white": "url(#hnylon)", "part_black": "#bbb", "oled_glass": "#555", "brass": "url(#hnylon)"}


def face_paths(face, ox, oy, s, axis="Y"):
    """SVG path for a planar section face in plane Y=const, drawn as (X, Z)."""
    d = []
    for w in [face.outer_wire()] + list(face.inner_wires()):
        pts = []
        for e in w.order_edges() if hasattr(w, "order_edges") else w.edges():
            n = 1 if e.geom_type.name == "LINE" else max(4, int(e.length / 0.3))
            for i in range(n + 1):
                p = e.position_at(i / n)
                pts.append((ox + p.X * s, oy - p.Z * s))
        d.append("M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts) + " Z")
    return " ".join(d)


def section_data(m, y_cut, keep_depth=14.0):
    """Cut faces at model Y = y_cut and the beyond-edges of the part behind it (toward +Y)."""
    slab = Pos(0, y_cut + keep_depth / 2, 0) * Box(300, keep_depth, 100)
    faces, beyond = [], []
    for name, d in m.items():
        if name.startswith("ink_"):
            continue
        bb = d["shape"].bounding_box()
        if bb.max.Y < y_cut or bb.min.Y > y_cut + keep_depth:
            continue
        try:
            half = d["shape"] & slab
        except Exception:
            continue
        if not half.faces():
            continue
        beyond.append(half)
        if bb.min.Y < y_cut < bb.max.Y:
            for f in half.faces():
                if f.geom_type.name == "PLANE" and abs(f.center().Y - y_cut) < 1e-4 and abs(abs(f.normal_at().Y) - 1) < 1e-6:
                    faces.append((name, d["mat"], f))
    return faces, beyond


def draw_section(sh, faces, beyond_polys, ox, oy, s, clip=None):
    cp = f' clip-path="url(#{clip})"' if clip else ""
    sh.polys(beyond_polys, ox, oy, s, lw=LW_THIN, clip=clip, color="#444")
    for name, mat, f in faces:
        fill = HATCH.get(mat, "none")
        if name.startswith("screw_"):
            fill = "#fff"
        sh.add(f'<path d="{face_paths(f, ox, oy, s)}" fill="{fill}" fill-rule="evenodd" stroke="#111" stroke-width="{LW_VIS}"{cp}/>')


# ------------------------------------------------------------------ sheets
def sheet1(m, st, dc):
    sh = Sheet()
    sh.clips = []
    frame(sh, 1, "General arrangement", "Scale 1:1 (U.N.O.)", dc)
    case_keys = [k for k, d in m.items() if d["group"] in ("case", "caps", "fasteners") and k != "plate" and not k.startswith("ink_")]
    board_keys = ["pcb_board", "oled_pcb", "oled_glass", "D18"] + [k for k in m if k.endswith("_body") and k.startswith("SW") and k != "SW17_body"]
    opaque = [m[k]["shape"] for k in case_keys]
    plate = [m["plate"]["shape"]]
    under = [m[k]["shape"] for k in board_keys if k in m]

    X0, Y1 = dc.OUT_X0, -dc.OUT_Y0              # left, top in model
    W, H = dc.OUT_W, dc.OUT_H
    ztop, zbot = dc.NUM_TOP, st["z_back"]

    # FRONT
    fox, foy = 57.0, 57.0
    sh.polys(project(opaque + under, (0, 0, 500), (0, 1, 0)), fox, foy, 1)
    sh.polys(project(plate, (0, 0, 500), (0, 1, 0)), fox, foy, 1, lw=LW_THIN)
    sh.text(fox + X0 + W / 2, foy + H + 9.5, "FRONT", 3, "middle", "bold")
    L, R, T, B = fox + X0, fox + X0 + W, foy - Y1, foy - Y1 + H
    sh.dim_h(L, R, B, B + 6, f"{W:.0f}")
    sh.dim_v(T, B, L, L - 6, f"{H:.0f}")
    # key pitch along row 4
    ky = foy + dc.ps.KEY_ROW_Y[3] + 6
    xs = [fox + x for x in dc.ps.KEY_COL_X]
    for a, b, lab in ((xs[0], xs[1], "16"), (xs[1], xs[2], "16"), (xs[2], xs[3], "18")):
        sh.dim_h(a, b, ky, ky + 10, lab, 2.2)
    sh.dim_h(fox + 7, fox + 19, foy + 40, foy + 36.5, "12", 2.2)
    # OLED aperture
    gx, gy = dc.OLED_GLASS_C
    aw, ah = dc.OLED_GLASS[0] + 2 * dc.APERTURE_CLR, dc.OLED_GLASS[1] + 2 * dc.APERTURE_CLR
    sh.dim_h(fox + gx - aw / 2, fox + gx + aw / 2, foy + gy + ah / 2, foy + gy + ah / 2 + 3.0, f"{aw:.1f}", 2.2)
    sh.dim_v(foy + gy - ah / 2, foy + gy + ah / 2, fox + gx + aw / 2, fox + gx + aw / 2 + 5, f"{ah:.1f}", 2.2)
    sh.text(R + 1.5, T + 3, "R4", 2.2)
    # section line A-A at row 2
    yA = foy + dc.ps.KEY_ROW_Y[1]
    sh.line(L - 4, yA, L + 3, yA, lw=0.5)
    sh.line(R - 3, yA, R + 4, yA, lw=0.5)
    sh.line(L + 3, yA, R - 3, yA, lw=LW_THIN, dash="6 1 1 1")
    sh.text(L - 3.5, yA + 7.5, "A", 3, weight="bold")
    sh.text(R + 1.5, yA + 7.5, "A", 3, weight="bold")
    sh.line(L - 2.5, yA, L - 2.5, yA + 3.5, lw=0.35)
    sh.arrow(L - 2.5, yA + 3.5, 90)
    sh.line(R + 2.5, yA, R + 2.5, yA + 3.5, lw=0.35)
    sh.arrow(R + 2.5, yA + 3.5, 90)

    # TOP (looking at the top edge)
    tox, toy = fox, 40.0
    sh.polys(project(opaque + plate, (0, 500, 0), (0, 0, -1)), tox, toy, 1)
    sh.text(tox + X0 + W / 2, 22.5, "TOP", 3, "middle", "bold")
    t_front, t_back = toy - (-ztop), toy - (-zbot)
    t_plate = toy + dc.PLATE_Z1 * -1
    sh.dim_v(toy - (-dc.PLATE_Z1), t_back, R, R + 6, f"{dc.PLATE_Z1 - zbot:.1f}", 2.2)
    sh.dim_v(t_front, t_back, R, R + 13, f"{ztop - zbot:.1f}", 2.2)
    sh.dim_h(L, tox + dc.JACK_X, t_back, t_back + 3.5, f"{dc.JACK_X - X0:.1f}", 2.2)
    zj = -dc.BOARD_T - dc.JACK_H / 2
    sh.text(tox + dc.JACK_X - dc.JACK_D_OPEN / 2 - 1.5, toy + zj + 0.7, f"jack opening dia {dc.JACK_D_OPEN:.0f}", 2.0, "end")

    # RIGHT
    rox, roy = 156.0, foy
    sh.polys(project(opaque + plate, (500, 0, 0), (0, 1, 0)), rox, roy, 1)
    sh.text(rox + 4, foy + H + 9.5, "RIGHT", 3, "middle", "bold")
    sy = roy + dc.SLIDE_Y
    rx_out = rox - zbot + 1.0                 # right view: u = -Z, so the back face is the right edge
    sh.line(rox + dc.BOARD_T + 1.5, sy, rx_out + 2.5, sy + 4, lw=LW_DIM)
    sh.text(rx_out + 3, sy + 4.7, "power slide,", 2.0)
    sh.text(rx_out + 3, sy + 7.3, "knob 0.6 below", 2.0)
    sh.text(rx_out + 3, sy + 9.9, "surface", 2.0)
    sh.dim_v(roy - Y1, sy, rox - (-dc.PLATE_Z1), rox - 12, f"{dc.SLIDE_Y - (-Y1) * -1 + 0:.0f}" if False else f"{dc.SLIDE_Y + Y1:.0f}", 2.2)

    # LEFT
    lox, loy = 34.0, foy
    sh.polys(project(opaque + plate, (-500, 0, 0), (0, 1, 0)), lox, loy, 1)
    sh.text(lox - 4, foy + H + 9.5, "LEFT", 3, "middle", "bold")
    sh.text(lox - 17.0, loy + dc.SD_Y, "microSD", 2.0, "middle", rot=-90)

    # BOTTOM
    box_, boy = fox, 200.0
    sh.polys(project(opaque + plate, (0, -500, 0), (0, 0, 1)), box_, boy, 1)
    sh.text(box_ + X0 + W / 2, boy - zbot + 8, "BOTTOM", 3, "middle", "bold")
    uw, uh = dc.USB_OPEN
    sh.dim_h(box_ + dc.USB_X - uw / 2, box_ + dc.USB_X + uw / 2, boy - zbot, boy - zbot + 4, f"{uw:.1f}", 2.0)
    yu = boy + dc.BOARD_T + dc.USB_SHELL[1] / 2
    xr_b = box_ + X0 + W
    sh.line(box_ + dc.USB_X + uw / 2 - 0.5, yu, xr_b + 2.5, yu, lw=LW_DIM)
    sh.text(xr_b + 3, yu + 0.7, f"USB-C opening {uw:.1f} x {uh:.1f}", 2.0)

    # SECTION A-A, 2:1
    y_cut = -dc.ps.KEY_ROW_Y[1]
    faces, beyond = section_data(m, y_cut)
    bpolys = project(beyond, (0, -500, 0), (0, 0, 1))
    s2, sox, soy = 2.0, 200.0, 50.0
    draw_section(sh, faces, bpolys, sox, soy, s2)
    sh.text(sox + (X0 + W / 2) * s2, soy - zbot * s2 + 9, "SECTION A-A  2:1", 3, "middle", "bold")
    sh.dim_v(soy - dc.PLATE_Z1 * s2, soy - zbot * s2, sox + (X0 + W) * s2, sox + (X0 + W) * s2 + 6, f"{dc.PLATE_Z1 - zbot:.1f}", 2.2)
    # detail circle B around key 5
    cx, cz = 29.0, -3.0
    sh.add(f'<circle cx="{sox + cx * s2:.2f}" cy="{soy - cz * s2:.2f}" r="{13 * s2:.2f}" fill="none" stroke="#111" stroke-width="{LW_THIN}" stroke-dasharray="4 1"/>')
    sh.text(sox + (cx + 9) * s2, soy - (cz + 13) * s2, "B", 3, weight="bold")

    # DETAIL B, 5:1
    s5, dox, doy = 5.0, 195.0 - 21 * 5.0, 90.0 + 9 * 5.0
    clip = "clipB"
    x0d, x1d, z0d, z1d = 21.0, 37.0, -6.0, 9.0
    sh.clips.append(f'<clipPath id="{clip}"><rect x="{dox + x0d * s5:.2f}" y="{doy - z1d * s5:.2f}" width="{(x1d - x0d) * s5:.2f}" height="{(z1d - z0d) * s5:.2f}"/></clipPath>')
    draw_section(sh, faces, bpolys, dox, doy, s5, clip=clip)
    sh.rect(dox + x0d * s5, doy - z1d * s5, (x1d - x0d) * s5, (z1d - z0d) * s5, lw=LW_THIN)
    sh.text(dox + (x0d + x1d) / 2 * s5, doy - z0d * s5 + 8, "DETAIL B  5:1  key 5 stack", 3, "middle", "bold")
    # Z levels at the right of the detail
    xr = dox + x1d * s5
    levels = [(dc.NUM_TOP, f"{dc.NUM_TOP:.1f} number cap top"), (dc.PLATE_Z1, f"{dc.PLATE_Z1:.1f} plate top"),
              (dc.PLATE_Z0, f"{dc.PLATE_Z0:.1f} plate underside"), (dc.SW_TOP, f"{dc.SW_TOP:.1f} switch top"),
              (0.0, "0 board front"), (-dc.BOARD_T, f"{-dc.BOARD_T:.1f} board back"),
              (st["z_cav_top"], f"{st['z_cav_top']:.1f} cavity top"), (st["z_cell_top"], f"{st['z_cell_top']:.1f} cell top"),
              (st["z_cell_bot"], f"{st['z_cell_bot']:.1f} cell bottom"), (zbot, f"{zbot:.1f} back face")]
    lasty = -99
    below = [lab for z, lab in levels if z < z0d]
    levels = [(z, lab) for z, lab in levels if z >= z0d]
    for z, lab in levels:
        yy = doy - z * s5
        ty = max(yy, lasty + 3.2)
        sh.line(xr, yy, xr + 6, yy, lw=LW_DIM)
        sh.line(xr + 6, yy, xr + 9, ty, lw=LW_DIM)
        sh.text(xr + 10, ty + 0.9, lab, 2.2)
        lasty = ty
    for lab in below:                            # levels below the detail frame, same column, no leader
        lasty += 3.4
        sh.text(xr + 10, lasty + 0.9, lab + " (below frame)", 2.2)
    sh.text(xr + 10, lasty + 5.5, "(Z from board front face)", 2.2)
    col_bottom = lasty + 5.5

    # notes: under the detail title, clear of the Z column and the title block
    nx, ny = dox + x0d * s5, max(doy - z0d * s5 + 17, col_bottom + 8)
    notes = ["NOTES",
             "1. Plate: clear cast acrylic 2.0, laser cut (out/plate-laser.dxf).",
             "   Screw seats engraved 1.0 deep. Front edge 1 x 45 deg by hand.",
             "2. Tray: PETG FDM for fit, MJF PA12 for use. Wall 1.7, floor 1.2.",
             "   Heat-set inserts M2.5 in dia 3.6 pilots (check insert sheet), bosses dia 8.",
             "3. Caps: SLA. Legends IBM Plex Mono, 4.7 cap height, 0.3 deep,",
             "   paint filled. Dot on 5: dia 1.5 x 0.6. A-D flat, 0.5 lower.",
             "4. Switch heights from the LCSC listing (no datasheet): check",
             "   a sample before printing caps.",
             "5. OLED glass and module sizes ASSUMPTION until bought.",
             "6. Fasteners: 6x M2.5 x 12 button head A2 in the engraved seats,",
             "   M2.5 x 4 PA66 spacers, DIN 433 PA66 washers. Torque 0.2 N m max."]
    for i, t in enumerate(notes):
        sh.text(nx, ny + i * 3.6, t, 2.2, weight="bold" if i == 0 else "normal")
    return sh


def sheet2(m, st, dc):
    sh = Sheet()
    sh.clips = []
    frame(sh, 2, "Exploded view and parts", "Scale 3:4", dc)
    offs = {"tray": -50.0, "battery": -30.0, "pcb_assembly": 0.0, "caps": 24.0, "fasteners": 0.0}
    shapes = []
    for name, d in m.items():
        if name.startswith("ink_") or name == "slide_sleeve":
            continue
        g = d["group"]
        if g == "pcb_assembly" and not (name in ("pcb_board", "oled_pcb", "oled_glass", "oled_header", "U1_module_pcb", "U1_shield",
                                                 "J1_usbc", "J2_jack", "J5_microsd", "SW17_body", "BZ1") or name.endswith(("_body", "_button"))):
            continue
        dz = {"tray": -50.0, "plate": 50.0}.get(name, offs.get(g, 0.0))
        if name.startswith("screw_"):
            dz = 70.0
        if name.startswith(("spacer_", "washer_")):
            dz = 11.0
        if name.startswith("insert_"):
            dz = -40.0
        shapes.append(Pos(0, 0, dz) * d["shape"])
    vp = (-160.0, -210.0, 170.0)
    polys = project(shapes, vp, (0, 0, 1), (38, -62, 0))
    s, ox, oy = 0.75, 125.0, 155.0
    sh.polys(polys, ox, oy, s, lw=0.25)
    sh.text(125, 278, "EXPLODED VIEW  (assembly order bottom to top)", 3, "middle", "bold")

    # parts list
    rows = [("1", "Tray", "1", "PETG FDM / MJF PA12, RAL 7044", "out/stl/tray.stl"),
            ("2", "Heat-set insert M2.5 x 4", "6", "brass", "CNC Kitchen / ruthex M2.5"),
            ("3", "Li-Po cell 103450, protected, JST-PH", "1", "~1800 mAh, 10 x 34 x 50", "on tape 0.1, no foam"),
            ("4", "PCB assembly FR4 Deck v2", "1", "FR4 1.6, black mask", "hardware/kicad"),
            ("5", "Spacer M2.5 x 4, OD 5", "6", "PA66", "round, unthreaded"),
            ("6", "Washer M2.5, OD 5 x 0.5", "6", "PA66", "DIN 433"),
            ("7", "Key cap 1-9, *, 0, #", "12", "SLA resin, RAL 9002", "out/stl/caps_number_x12"),
            ("8", "Key cap A-D", "4", "SLA resin, RAL 7024", "out/stl/caps_AD_x4"),
            ("9", "Front plate", "1", "cast acrylic 2.0 clear", "out/plate-laser.dxf"),
            ("10", "Screw M2.5 x 12 button head, hex 1.5", "6", "A2 stainless", "Accu SSB-M2.5-12-A2"),
            ("11", "Slide knob sleeve", "1", "SLA resin, RAL 2004 orange", "out/stl/slide_sleeve.stl"),
            ("12", "Back label", "1", "vinyl, owner's label.png", "docs/00-brief/label.png")]
    tx, ty = 250.0, 30.0
    cols = [0, 9, 70, 80, 130]
    sh.text(tx, ty - 4, "PARTS LIST", 3, weight="bold")
    heads = ("Item", "Part", "Qty", "Material / finish", "Source / standard")
    rh = 6.0
    sh.rect(tx, ty, 160, rh * (len(rows) + 1), lw=0.35)
    for j, hd in enumerate(heads):
        sh.text(tx + cols[j] + 1, ty + 4.2, hd, 2.0, weight="bold")
    for i, r in enumerate(rows, 1):
        yy = ty + i * rh
        sh.line(tx, yy, tx + 160, yy, lw=LW_THIN)
        for j, c in enumerate(r):
            size = 1.75 if j in (3, 4) else 2.0
            sh.text(tx + cols[j] + 1, yy + 4.2, c, size)
    for c in cols[1:]:
        sh.line(tx + c, ty, tx + c, ty + rh * (len(rows) + 1), lw=LW_THIN)
    seq = ["ASSEMBLY ORDER",
           "1. Press the 6 inserts into the tray bosses with a soldering iron",
           "   at ~230 C (PETG); flush with the boss top.",
           "2. Tape the cell into its rib pocket, lead out of the gap in the",
           "   lower rib, straight down to J4. No metal touches the cell.",
           "3. Plug the battery, slide the board into the tray onto the bosses.",
           "4. Spacers and washers over the 6 holes.",
           "5. Press the 16 caps onto the switches (lip down).",
           "6. Lower the plate over the caps; fit the 6 screws, 0.2 N m max",
           "   (acrylic: stop when the head seats).",
           "7. Orange sleeve onto the slide knob through the side slot.",
           "Open: 6 screws, one 1.5 mm hex key."]
    for i, t in enumerate(seq):
        sh.text(250, 120 + i * 3.8, t, 2.2, weight="bold" if i == 0 else "normal")
    return sh


def make_all(m, st, dc):
    global OUTDIR
    OUTDIR = os.path.join(dc.ROOT, "casing", "renders", "drawings")
    os.makedirs(OUTDIR, exist_ok=True)
    import cairosvg
    from pypdf import PdfWriter
    pdfs = []
    for i, fn in enumerate((sheet1, sheet2), 1):
        sh = fn(m, st, dc)
        p = os.path.join(OUTDIR, f"FR4-C-001-sheet{i}")
        with open(p + ".svg", "w") as f:
            f.write(sh.svg())
        cairosvg.svg2pdf(url=p + ".svg", write_to=p + ".pdf")
        cairosvg.svg2png(url=p + ".svg", write_to=p + ".png", output_width=3508)
        pdfs.append(p + ".pdf")
    w = PdfWriter()
    for p in pdfs:
        w.append(p)
    w.write(os.path.join(OUTDIR, "FR4-C-001.pdf"))
    print("drawings in", OUTDIR)
