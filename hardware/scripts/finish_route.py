#!/usr/bin/python3
"""Finishes the connections Freerouting left open, with a small grid router (A*, F.Cu + B.Cu, vias).

Reads the unconnected pairs from KiCad's DRC report, routes each in a window around the two ends
on a 0.1 mm grid with every foreign copper item inflated by clearance + half the track width, then
refills the zones and saves. Run after route.py:  /usr/bin/python3 hardware/scripts/finish_route.py
"""
import os, sys, re, heapq, math
import numpy as np
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import place_table

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PCB = os.path.join(ROOT, "hardware", "kicad", "fr4-deck.kicad_pcb")
RPT = os.path.join(ROOT, "hardware", "fab", "drc-report.txt")
G = 0.1          # grid (mm)
TW = 0.2         # track width
CLR = 0.2        # clearance used by this router (>= every net class)
VIA_D, VIA_H = 0.6, 0.3
RIPUP = False
NETS = {}
LAYERS = [pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In2_Cu]  # In2 = +3V3 plane: a short signal hop there is allowed, the pour flows around it
mm = pcbnew.FromMM
def MM(v): return pcbnew.ToMM(v)


def drc_pairs():
    pcbnew.WriteDRCReport(pcbnew.LoadBoard(PCB), RPT, pcbnew.EDA_UNITS_MILLIMETRES, True)
    t = open(RPT).read()
    out = []
    for blk in re.split(r"\n(?=\[)", t):
        if not blk.startswith("[unconnected_items]"):
            continue
        items = re.findall(r"@\(([\d.]+) mm, ([\d.]+) mm\): (.*)", blk)
        if len(items) >= 2:
            net = re.search(r"\[([^\]]+)\]", items[0][2]).group(1)
            out.append((net, [(float(x), float(y), d) for x, y, d in items[:2]]))
    return out


def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    if L == 0:
        return np.hypot(px - ax, py - ay)
    t = np.clip(((px - ax) * dx + (py - ay) * dy) / L, 0, 1)
    return np.hypot(px - (ax + t * dx), py - (ay + t * dy))


def build_obstacles(b, net, x0, y0, nx, ny):
    """blocked[layer] = a track centre may not go here; holes = a via centre may not go here.
    Each item only touches the grid window around itself."""
    xs = x0 + np.arange(nx) * G
    ys = y0 + np.arange(ny) * G
    blocked = [np.zeros((ny, nx), bool) for _ in LAYERS]
    soft = [np.zeros((ny, nx), bool) for _ in LAYERS]   # blocked only by unlocked tracks (may be ripped up)
    holes = np.zeros((ny, nx), bool)
    softh = np.zeros((ny, nx), bool)
    inf = CLR + TW / 2
    vinf = CLR + VIA_D / 2
    R = max(inf, vinf, VIA_H / 2 + 0.5 + 0.3) + 0.6

    def win(ax0, ay0, ax1, ay1):
        c0 = max(int((ax0 - R - x0) / G), 0); c1 = min(int((ax1 + R - x0) / G) + 2, nx)
        r0 = max(int((ay0 - R - y0) / G), 0); r1 = min(int((ay1 + R - y0) / G) + 2, ny)
        if c0 >= c1 or r0 >= r1:
            return None
        X, Y = np.meshgrid(xs[c0:c1], ys[r0:r1])
        return (slice(r0, r1), slice(c0, c1)), X, Y

    for f in b.GetFootprints():
        for p in f.Pads():
            bb = p.GetBoundingBox()
            ax0, ay0, ax1, ay1 = MM(bb.GetLeft()), MM(bb.GetTop()), MM(bb.GetRight()), MM(bb.GetBottom())
            w = win(ax0, ay0, ax1, ay1)
            if not w:
                continue
            sl, X, Y = w
            d = np.hypot(np.maximum(np.maximum(ax0 - X, 0), X - ax1), np.maximum(np.maximum(ay0 - Y, 0), Y - ay1))
            same = p.GetNetname() == net and net != ""
            if not same:
                for i, L in enumerate(LAYERS):
                    if p.IsOnLayer(L):
                        blocked[i][sl] |= d < inf
                holes[sl] |= d < vinf
            if p.GetDrillSize().x > 0:
                cx, cy = MM(p.GetPosition().x), MM(p.GetPosition().y)
                holes[sl] |= np.hypot(X - cx, Y - cy) < MM(p.GetDrillSize().x) / 2 + VIA_H / 2 + 0.5
    for t in b.GetTracks():
        same = t.GetNetname() == net
        if t.GetClass() == "PCB_VIA":
            cx, cy = MM(t.GetPosition().x), MM(t.GetPosition().y)
            r = MM(t.GetWidth()) / 2
            w = win(cx - r, cy - r, cx + r, cy + r)
            if not w:
                continue
            sl, X, Y = w
            d = np.hypot(X - cx, Y - cy)
            holes[sl] |= d < MM(t.GetDrillValue()) / 2 + VIA_H / 2 + 0.5
            if not same:
                for i in range(len(LAYERS)):
                    blocked[i][sl] |= d < r + inf
                holes[sl] |= d < r + vinf
            continue
        L = t.GetLayer()
        if L not in LAYERS or same:
            continue
        a, c = t.GetStart(), t.GetEnd()
        ax, ay, cx, cy = MM(a.x), MM(a.y), MM(c.x), MM(c.y)
        w = win(min(ax, cx), min(ay, cy), max(ax, cx), max(ay, cy))
        if not w:
            continue
        sl, X, Y = w
        d = seg_dist(X, Y, ax, ay, cx, cy)
        hw = MM(t.GetWidth()) / 2
        tgt, tgh = (soft[LAYERS.index(L)], softh) if (RIPUP and not t.IsLocked()) else (blocked[LAYERS.index(L)], holes)
        tgt[sl] |= d < hw + inf
        tgh[sl] |= d < hw + vinf
    X, Y = np.meshgrid(xs, ys)
    for z in b.Zones():
        if not z.GetIsRuleArea() or not z.GetDoNotAllowTracks():
            continue
        bb = z.GetBoundingBox()
        w = win(MM(bb.GetLeft()) + R, MM(bb.GetTop()) + R, MM(bb.GetRight()) - R, MM(bb.GetBottom()) - R)
        if not w:
            continue
        sl, Xw, Yw = w
        o = z.Outline()
        m = np.array([[o.Contains(pcbnew.VECTOR2I(mm(float(xx)), mm(float(yy)))) for xx in Xw[0]] for yy in Yw[:, 0]])
        for i, L in enumerate(LAYERS):
            if z.IsOnLayer(L):
                blocked[i][sl] |= m
        if z.GetDoNotAllowVias():
            holes[sl] |= m
    edge = 0.5 + TW / 2 + 0.1
    for d_ in b.GetDrawings():
        if d_.GetLayer() == pcbnew.Edge_Cuts:
            a, c = d_.GetStart(), d_.GetEnd()
            d = seg_dist(X, Y, MM(a.x), MM(a.y), MM(c.x), MM(c.y))
            for i in range(len(LAYERS)):
                blocked[i] |= d < edge
            holes |= d < 0.5 + VIA_D / 2 + 0.1
    # outside the board outline
    ol = pcbnew.SHAPE_POLY_SET()
    b.GetBoardPolygonOutlines(ol)
    step = 5
    sub = np.array([[ol.Contains(pcbnew.VECTOR2I(mm(float(xs[c])), mm(float(ys[r])))) for c in range(0, nx, step)]
                    for r in range(0, ny, step)])
    inside = np.repeat(np.repeat(sub, step, 0), step, 1)[:ny, :nx]
    for i in range(len(LAYERS)):
        blocked[i] |= ~inside
    holes |= ~inside
    return xs, ys, blocked, holes, soft, softh


def stitch(b, pitch=4.0):
    """GND stitching vias wherever a via fits, on a pitch grid (ties the F/B pours to L2)."""
    BW, BH = 76.0, 120.0
    x0, y0 = 50.0, 50.0
    nx, ny = int(BW / G) + 1, int(BH / G) + 1
    xs, ys, blocked, holes, soft, softh = build_obstacles(b, "/GND", x0, y0, nx, ny)
    blocked = [bl | so for bl, so in zip(blocked, soft)]; holes = holes | softh
    gnd = b.GetNetsByName()["/GND"]
    n = 0
    k = int(pitch / G)
    for r in range(k // 2, ny, k):
        for c in range(k // 2, nx, k):
            if not holes[r, c] and not any(bl[r, c] for bl in blocked):
                v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(mm(float(xs[c])), mm(float(ys[r]))))
                v.SetWidth(mm(VIA_D)); v.SetDrill(mm(VIA_H)); v.SetNet(gnd); b.Add(v); n += 1
    print("stitching vias:", n)


def route_pair(b, net, p0, p1, margin=6.0):
    (xa, ya, da), (xb, yb, db) = p0, p1
    lay = lambda d: 1 if "B.Cu" in d else (0 if "F.Cu" in d else None)
    la, lb = lay(da), lay(db)
    x0 = min(xa, xb) - margin; y0 = min(ya, yb) - margin
    nx = int((abs(xa - xb) + 2 * margin) / G) + 1; ny = int((abs(ya - yb) + 2 * margin) / G) + 1
    xs, ys, blocked, holes, soft, softh = build_obstacles(b, net, x0, y0, nx, ny)
    s = (int(round((ya - y0) / G)), int(round((xa - x0) / G)))
    g = (int(round((yb - y0) / G)), int(round((xb - x0) / G)))
    starts = [l for l in ((la,) if la is not None else (0, 1))]
    goals = set(l for l in ((lb,) if lb is not None else (0, 1)))
    for l in range(len(LAYERS)):  # the end points sit on their own copper
        blocked[l][s] = False; blocked[l][g] = False
    h = lambda r, c: math.hypot(r - g[0], c - g[1])
    pq, seen, prev = [], {}, {}
    for l in starts:
        heapq.heappush(pq, (h(*s), 0.0, (l, s[0], s[1])))
        seen[(l, s[0], s[1])] = 0.0
    nb = [(-1, 0, 1), (1, 0, 1), (0, -1, 1), (0, 1, 1), (-1, -1, 1.414), (-1, 1, 1.414), (1, -1, 1.414), (1, 1, 1.414)]
    end = None
    while pq:
        f, cost, (l, r, c) = heapq.heappop(pq)
        if (r, c) == g and l in goals:
            end = (l, r, c); break
        if cost > seen.get((l, r, c), 1e9):
            continue
        for dr, dc, w in nb:
            rr, cc = r + dr, c + dc
            if 0 <= rr < ny and 0 <= cc < nx and not blocked[l][rr, cc]:
                k = (l, rr, cc); nc = cost + w + (60 if soft[l][rr, cc] else 0)
                if nc < seen.get(k, 1e9):
                    seen[k] = nc; prev[k] = (l, r, c); heapq.heappush(pq, (nc + h(rr, cc), nc, k))
        if not holes[r, c] and all(not blocked[q][r, c] for q in range(len(LAYERS))) and (RIPUP or not softh[r, c]):
            for l2 in range(len(LAYERS)):
                if l2 == l:
                    continue
                k = (l2, r, c); nc = cost + 25 + (15 if l2 == 2 else 0) + (300 if softh[r, c] or any(so[r, c] for so in soft) else 0)
                if nc < seen.get(k, 1e9):
                    seen[k] = nc; prev[k] = (l, r, c); heapq.heappush(pq, (nc + h(r, c), nc, k))
    if not end:
        return False
    path = [end]
    while path[-1] in prev:
        path.append(prev[path[-1]])
    path.reverse()
    if RIPUP:
        pts = [(LAYERS[l], float(xs[c]), float(ys[r])) for l, r, c in path]
        vias_at = [(float(xs[c]), float(ys[r])) for (l, r, c), (l2, _, _) in zip(path, path[1:]) if l2 != l]
        gone = 0
        for t in list(b.GetTracks()):
            if t.IsLocked() or t.GetNetname() == net or t.GetClass() == "PCB_VIA":
                continue
            a, cc_ = t.GetStart(), t.GetEnd()
            ax, ay, bx, by = MM(a.x), MM(a.y), MM(cc_.x), MM(cc_.y)
            lim = MM(t.GetWidth()) / 2 + TW / 2 + CLR
            hit = any(L == t.GetLayer() and seg_dist(px, py, ax, ay, bx, by) < lim for L, px, py in pts)
            hit = hit or any(seg_dist(vx, vy, ax, ay, bx, by) < MM(t.GetWidth()) / 2 + VIA_D / 2 + CLR for vx, vy in vias_at)
            if hit:
                b.Delete(t); gone += 1
        if gone:
            print("    ripped up %d segments for %s" % (gone, net))
    ni = NETS[net]
    # emit: merge collinear steps
    def P(l, r, c): return pcbnew.VECTOR2I(mm(float(xs[c])), mm(float(ys[r])))
    i = 0
    while i < len(path) - 1:
        l, r, c = path[i]
        if path[i + 1][0] != l:
            v = pcbnew.PCB_VIA(b); v.SetPosition(P(l, r, c)); v.SetWidth(mm(VIA_D)); v.SetDrill(mm(VIA_H))
            v.SetNet(ni); v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); b.Add(v)
            i += 1; continue
        j = i + 1
        d = (path[j][1] - r, path[j][2] - c)
        while j + 1 < len(path) and path[j + 1][0] == l and (path[j + 1][1] - path[j][1], path[j + 1][2] - path[j][2]) == d:
            j += 1
        t = pcbnew.PCB_TRACK(b); t.SetStart(P(l, r, c)); t.SetEnd(P(*path[j])); t.SetWidth(mm(TW))
        t.SetLayer(LAYERS[l]); t.SetNet(ni); b.Add(t)
        i = j
    # connect end points exactly to the item centres given by DRC
    for (x, y, dsc), node in ((p0, path[0]), (p1, path[-1])):
        l = node[0]
        t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(mm(x), mm(y))); t.SetEnd(P(*node)); t.SetWidth(mm(TW))
        t.SetLayer(LAYERS[l]); t.SetNet(ni)
        if t.GetLength() > 0:
            b.Add(t)
    return True


def main():
    if "--stitch" in sys.argv:
        b = pcbnew.LoadBoard(PCB)
        stitch(b)
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        pcbnew.SaveBoard(PCB, b)
        place_table.patch_fonts(PCB)
    global RIPUP
    for it in range(12):
        RIPUP = it >= 2
        pairs = drc_pairs()
        print("pass %d: %d open connections" % (it + 1, len(pairs)))
        if not pairs:
            break
        b = pcbnew.LoadBoard(PCB)
        global NETS
        NETS = {str(k): v for k, v in b.GetNetsByName().items()}
        ok = 0
        for net, (a, c) in pairs:
            if "Zone" in a[2] or "Zone" in c[2]:
                print("  skipped (zone end)", net, a[2][:40], "->", c[2][:40]); continue
            if route_pair(b, net, a, c):
                ok += 1
            else:
                print("  could not route", net, a[2][:40], "->", c[2][:40])
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        pcbnew.SaveBoard(PCB, b)
        place_table.patch_fonts(PCB)
        print("  routed", ok)


if __name__ == "__main__":
    main()
