# The floor seen inside its building, topless cut (the owner, 2026-12-18: "the office floor (inside layer) need to render
# the building, the town outside, the environment, use the topless cut style to display the wall the environment outside
# then inside is the office inferior"; picked "B. Near walls low"). For each of the 9 house styles: the lower storeys in
# the house's own materials ("cutbase:<id>"), and its four walls, each full and low ("cutwall:<id>:<S|E|N|W>:<full|low>"),
# so the engine cuts down the two walls nearest the camera at any turn. Shared by all: the office inside ("cutin": floor,
# two rows of shared desks, plants, the plan board), a route piece ("seg", a unit box the engine stretches; white while a
# robot rides it, grey when none), a dock and its role-coloured glow, and the five role robots of the approved v5 floor
# (PO floater, Leader planner, Dev tread, DBA cube, QA scrub), white EVE style, each with its eyes as their own mesh so
# the engine colours them (role colour, red when a run failed). Exported for our engine like the city (export_city.py).
# Run: blender -b -P cut_floor.py -- <town scripts dir> <spec.json> <out dir>
import sys, os, math, json, struct
argv = sys.argv[sys.argv.index("--") + 1:]
TOWN, SPECP, OUTD = argv[0], argv[1], argv[2]
# the town's own house models (ring_preview.py lot_house -> build_styles.py STYLES), the same the town draws
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ring_preview.py"), encoding="utf-8").read().split("# ---------- the scene ----------")[0])
import bpy, bmesh
from mathutils import Vector, Matrix
os.makedirs(OUTD, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
F2 = FOOT / 2
WH = 0.62                    # wall height of the open floor
LOW = 0.14                   # a low wall: cut at the sill
IN = F2 - 0.07               # inside half width

def srgb(c): return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
def mat_info(m):
    b = m.node_tree.nodes.get("Principled BSDF")
    c = b.inputs["Base Color"].default_value; ec = b.inputs["Emission Color"].default_value; es = b.inputs["Emission Strength"].default_value
    emit = es if (ec[0] + ec[1] + ec[2]) > 0.05 else 0.0
    n = m.name.lower(); flag = 2 if "glass" in n else 0
    return (c[0], c[1], c[2], emit, b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value, flag)

V, I, MESHES = bytearray(), bytearray(), []
def export(name, objs, smooth=False):
    dg = bpy.context.evaluated_depsgraph_get(); key = {}; vb = bytearray(); ib = []; nv = 0; lo = [1e9] * 3; hi = [-1e9] * 3
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); M = o.matrix_world; N = M.to_3x3().inverted_safe().transposed()
        mats = [mat_info(s.material) for s in o.material_slots]; cn = me.corner_normals
        for t in me.loop_triangles:
            mi = mats[min(t.material_index, len(mats) - 1)]
            col = tuple(max(0, min(255, round(srgb(mi[j]) * 255))) for j in range(3)) + (max(0, min(255, round(min(mi[3], 8) / 8 * 255))),)
            prm = (round(max(0, min(1, mi[4])) * 255), round(max(0, min(1, mi[5])) * 255), mi[6] * 60, 0)
            for li in t.loops:
                p = M @ me.vertices[me.loops[li].vertex_index].co
                fn = (N @ (Vector(cn[li].vector) if smooth else t.normal)).normalized()
                k = (round(p.x, 4), round(p.y, 4), round(p.z, 4), round(fn.x * 127), round(fn.y * 127), round(fn.z * 127), col, prm)
                j = key.get(k)
                if j is None:
                    j = nv; key[k] = j; nv += 1; vb += struct.pack("<3f4b4B4B", p.x, p.y, p.z, k[3], k[4], k[5], 0, *col, *prm)
                    for a in range(3): lo[a] = min(lo[a], p[a]); hi[a] = max(hi[a], p[a])
                ib.append(j)
        e.to_mesh_clear()
    global V, I
    MESHES.append({"name": name, "v0": len(V), "nv": nv, "i0": len(I), "ni": len(ib), "lo": lo, "hi": hi, "pivot": [0, 0, 0]})
    V += vb; I += struct.pack(f"<{len(ib)}I", *ib); print("MESH", name, nv, len(ib) // 3)

def clear():
    for o in list(bpy.context.scene.objects): bpy.data.objects.remove(o)
def kit(mats, tag):
    clear(); root = bpy.data.objects.new("root", None); bpy.context.scene.collection.objects.link(root)
    return root, {k: Mesh(f"{k}-{tag}", m) for k, m in mats.items()}
def finish(root, M): return [m.done(root) for m in M.values() if len(m.bm.verts)]

SPEC_B = {b["id"]: b for b in SPEC["buildings"]}
BASE = {"core": mat("core", "#3a3a40", 0.9), "glass": mat("glass", "#4f7fae", 0.06, 0.2), "lit": mat("lit", "#ffd98a", 0.3, 0, "#ffcf70"),
        "shopglass": mat("shopglass", "#f6dca6", 0.2, 0, "#f3c879"), "frame": mat("frame", "#e9dcc6", 0.4), "door": mat("door", "#5a3a1e", 0.6),
        "awn2": mat("awn2", "#fff4e2", 0.6), "plinth": mat("plinth", "#d8c3a2", 0.8), "cut": mat("cutface", "#c9b79c", 0.9), "wallin": mat("wallin", "#fff1dc", 0.8)}
# The top floor under the roof, in the house's own shape (the owner, 2026-12-18: "I want the floor office to show at the
# floor below the roof with the form is the building form and must keep the building shape so user can identify the
# building and only see the top floor below the rooftop without the roof"). The whole house stays at its full height;
# only the roof goes: every part over the room above the roof line (zr) is cut there, what stands outside the room (a
# clock tower, a marquee, battlements, front columns) stays whole. The opened walls are the house's own walls, cut with a
# section on top and an inner face; the two walls nearest the camera also come in a low cut ("B. Near walls low").
# Measured from build_styles.py: zf = the top floor's floor, zr = where the roof starts, wall = the room's outer wall
# (half x, half y, centre x, y, round), the office scale k fits the room inside its walls and under its roof.
T = 0.07                     # wall thickness shown at a cut
SPAN = 1.13                  # the office's half size at scale 1 (desks to the docks)
TALL = 0.45                  # the room height the office needs at scale 1 (robots 0.34, desks 0.33, head room)
_core_f = (3.133 - (3.133 * 13 / 20 + 0.05)) / 7     # core: a crown storey (build_styles style_tower); the top one is 0.45
TOP = {  # zf, zr, (half x, half y, cx, cy), round
    "core":      (3.133 - _core_f, 3.133 - _core_f + 0.45, (1.26, 1.26, 0, 0), False),  # the tall top storey, inner block +-1.26
    "hayaku":    (0.03, 0.96, (1.05, 1.05, 0, 0), True),                 # round lab r 1.05 + its top band, dome above
    "choinao":   (0.18, 0.75, (0.73, 0.73, 0, 0), False),                # paper hall +-0.73 on the stone base, roofs above
    "phetho":    (0.0, 0.9, (1.05, 1.05, 0, 0), False),                  # keep walls +-1.05, battlements and towers stay
    "doantau":   (0.08, 0.75, (1.0, 0.7, 0, 0), False),                  # brick hall +-1.0 x +-0.7, barrel roof above
    "toangtown": (0.0, 0.8, (1.1, 1.1, 0, 0), False),                    # metal walls +-1.1, sawtooth roof above
    "falling":   (0.0, 1.0, (1.1, 1.1, 0, 0), False),                    # arcade hall +-1.1, the marquee stays
    "kpi":       (0.18, 0.95, (0.85, 0.75, 0, 0.15), False),             # bank body x +-0.85, y -0.6..0.9, columns stay
    "ivss":      (2.08, 2.38, (0.58, 0.58, 0, 0), True),                 # the glass cab r 0.58 on the shaft, cap above
}
def scale_of(hid):
    zf, zr, (hx, hy, cx, cy), rnd_ = TOP[hid]
    inner = min(hx, hy) - T - 0.03
    return round(min(inner / (SPAN * (1.33 if rnd_ else 1)), (zr - zf) / TALL), 3)
def low_of(hid): zf, zr = TOP[hid][:2]; return zf + min(0.2, 0.25 * (zr - zf))

def bm_of(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); return bm
def parts(bm):
    """the loose parts (each box, cylinder, slab the style drew), as vertex sets"""
    seen, out = set(), []
    for v in bm.verts:
        if v.index in seen: continue
        st, comp = [v], []
        seen.add(v.index)
        while st:
            u = st.pop(); comp.append(u)
            for e in u.link_edges:
                w = e.other_vert(u)
                if w.index not in seen: seen.add(w.index); st.append(w)
        out.append(comp)
    return out
def inside(hid, x, y, margin=0.0):
    hx, hy, cx, cy = TOP[hid][2]
    return (math.hypot(x - cx, y - cy) < hx + margin) if TOP[hid][3] else (abs(x - cx) < hx + margin and abs(y - cy) < hy + margin)
# what makes each house known and is not its roof: it stays whole in the full walls (plan boxes x0, y0, x1, y1)
KEEP = {"doantau": [(-1.2, -1.2, -0.6, -0.6)],                     # the clock tower and its roof
        "falling": [(-1.3, -1.4, 1.3, -1.12)],                     # the marquee over the door
        "phetho": "ring:0.93"}                                     # the corner towers and the battlements on the walls
def kept(hid, x, y):
    k = KEEP.get(hid)
    if not k: return False
    if isinstance(k, str): return max(abs(x), abs(y)) >= float(k.split(":")[1])
    return any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in k)
def whole(hid, comp, z):
    """a part that stays whole above the floor: a known part (KEEP), or one that rises from below the cut outside the walls
    (front columns, a tower beside the room). Everything else over the roof line is roof: cut there or dropped."""
    xs = [v.co.x for v in comp]; ys = [v.co.y for v in comp]; mx, my = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    if kept(hid, mx, my): return True
    return min(v.co.z for v in comp) < z - 1e-4 and not inside(hid, mx, my, 0.03)

class Out:
    """new faces for the cut: the section on top of a wall and its inner face, in their own materials"""
    def __init__(self): self.cut = bmesh.new(); self.inn = bmesh.new()
    def face(self, bm, pts, want):
        f = bm.faces.new([bm.verts.new(p) for p in pts]); f.normal_update()
        if f.normal.dot(Vector(want)) < 0: f.normal_flip()
def cut_top(bm, z, hid, out, keep_out=True):
    """cut the parts over the room at z (drop what is above); parts outside the room stay whole when keep_out. A big cut
    (a wall) gets a section T wide on top and an inner face down to its foot; a small one (a post) is capped."""
    bm.verts.ensure_lookup_table(); bm.verts.index_update()
    gone = []
    for comp in parts(bm):
        if keep_out and whole(hid, comp, z): gone += comp; continue     # the caller adds these back whole
        if min(v.co.z for v in comp) >= z - 1e-4: gone += comp          # all above the roof line: roof
    bmesh.ops.delete(bm, geom=list(set(gone)), context="VERTS")
    drop_lids(bm, hid)    # after the roof parts went whole, so a roof is never left in pieces
    r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, 1), clear_outer=True)
    edges = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    loops = []; left = set(edges)
    while left:
        e0 = left.pop(); grp = {e0}; st = [e0]
        while st:
            e = st.pop()
            for v in e.verts:
                for e2 in v.link_edges:
                    if e2 in left: left.discard(e2); grp.add(e2); st.append(e2)
        loops.append(list(grp))
    hx, hy, cx, cy = TOP[hid][2]
    for grp in loops:
        vs = list({v for e in grp for v in e.verts}); xs = [v.co.x for v in vs]; ys = [v.co.y for v in vs]
        if min(max(xs) - min(xs), max(ys) - min(ys)) < 0.35:
            try: bmesh.ops.holes_fill(bm, edges=grp, sides=0)
            except Exception: pass
            continue
        foot = z
        comp = set(vs); st = list(vs)
        while st:
            u = st.pop(); foot = min(foot, u.co.z)
            for e in u.link_edges:
                w = e.other_vert(u)
                if w not in comp: comp.add(w); st.append(w)
        foot = max(foot, TOP[hid][0])
        for e in grp:
            a, b = e.verts[0].co, e.verts[1].co
            def inw(p):  # the point T in toward the room's middle (round: along the radius; box: square to the nearer side)
                if TOP[hid][3]:
                    dx, dy = cx - p.x, cy - p.y; l = math.hypot(dx, dy) or 1; return (p.x + dx / l * T, p.y + dy / l * T)
                ux = 0 if abs(abs(p.x - cx) - hx) > abs(abs(p.y - cy) - hy) else -math.copysign(T, p.x - cx)
                uy = 0 if ux else -math.copysign(T, p.y - cy)
                if abs(abs(p.x - cx) - hx) < 0.12 and abs(abs(p.y - cy) - hy) < 0.12: ux, uy = -math.copysign(T, p.x - cx), -math.copysign(T, p.y - cy)
                return (p.x + ux, p.y + uy)
            ia, ib = inw(a), inw(b)
            out.face(out.cut, [(a.x, a.y, z), (b.x, b.y, z), (ib[0], ib[1], z + 0.001), (ia[0], ia[1], z + 0.001)], (0, 0, 1))
            m = ((ia[0] + ib[0]) / 2, (ia[1] + ib[1]) / 2)
            if z - foot > 0.01: out.face(out.inn, [(ia[0], ia[1], foot), (ib[0], ib[1], foot), (ib[0], ib[1], z), (ia[0], ia[1], z)], (cx - m[0], cy - m[1], 0))

def slice_below(zf):
    """Cut every part of the house at zf: what is above goes (the topless cut), each cut is capped so walls read solid."""
    keep = []
    for o in [o for o in bpy.context.scene.objects if o.type == "MESH"]:
        bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
        zs = [v.co.z for v in bm.verts]
        if not zs or min(zs) >= zf - 1e-4: bm.free(); bpy.data.objects.remove(o); continue
        if max(zs) > zf + 1e-4:
            r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, zf), plane_no=(0, 0, 1), clear_outer=True)
            cut = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
            if cut: bmesh.ops.holes_fill(bm, edges=cut, sides=0)
        me = bpy.data.meshes.new(o.name + "-cut"); bm.to_mesh(me); bm.free()
        for m in o.data.materials: me.materials.append(m)
        o.data = me; o.parent = None; o.matrix_world = Matrix.Identity(4); keep.append(o)
    return keep

def drop_lids(bm, hid):
    """flat faces over the room (a body's top or the underside of a cornice or band) would close the room like a lid:
    every flat face above the floor whose middle is over the room, away from the walls, goes"""
    zf, zr, (hx, hy, cx, cy), rnd_ = TOP[hid]; m = T + 0.04
    lid = []
    for f in bm.faces:
        if abs(f.normal.z) < 0.995 or f.calc_area() < 0.02: continue   # flat only (a low roof slope is 0.95)
        c = f.calc_center_median()
        if c.z < zf + 0.01: continue
        over = math.hypot(c.x - cx, c.y - cy) < hx - m if rnd_ else (abs(c.x - cx) < hx - m and abs(c.y - cy) < hy - m)
        if over: lid.append(f)
    bmesh.ops.delete(bm, geom=lid, context="FACES")

def clip(bm, planes):
    for co, no in planes:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_outer=True)
def wedge(hid, sd):
    """the quarter of the house on one side: S faces -y, E +x, N +y, W -x (split on the diagonals through its middle)"""
    cx, cy = TOP[hid][2][2:]; c = (cx, cy, 0)
    nn = {"S": [(1, 1, 0), (-1, 1, 0)], "E": [(-1, 1, 0), (-1, -1, 0)], "N": [(1, -1, 0), (-1, -1, 0)], "W": [(1, 1, 0), (1, -1, 0)]}[sd]
    return [(c, n) for n in nn]

def house_objs(hid):
    clear(); lot_house(SPEC_B[hid], 0, 0, False)
    out = []
    for o in [o for o in bpy.context.scene.objects if o.type == "MESH"]:
        out.append((bm_of(o), list(o.data.materials)))
    return out
def to_objs(items, tag):
    objs = []
    for k, (bm, mats) in enumerate(items):
        if not len(bm.faces): bm.free(); continue
        me = bpy.data.meshes.new(f"{tag}-{k}"); bm.to_mesh(me); bm.free()
        for m in mats: me.materials.append(m)
        o = bpy.data.objects.new(f"{tag}-{k}", me); bpy.context.scene.collection.objects.link(o); objs.append(o)
    return objs
def upper_cut(hid, z, keep_out, tag):
    """the house above its top floor's floor, cut at z: (kept parts, new section and inner faces)"""
    src = house_objs(hid); res = []; out = Out()
    for bm, mats in src:
        clip(bm, [((0, 0, TOP[hid][0]), (0, 0, -1))])              # keep what is above the floor
        keep = bm.copy()
        cut_top(bm, z, hid, out, keep_out)
        if keep_out:   # the parts outside the room, whole
            keep.verts.ensure_lookup_table(); keep.verts.index_update()
            gone = [v for comp in parts(keep) if not whole(hid, comp, z) for v in comp]
            bmesh.ops.delete(keep, geom=list(set(gone)), context="VERTS")
            res.append((keep, mats))
        else: keep.free()
        res.append((bm, mats))
    res.append((out.cut, [BASE["cut"]])); res.append((out.inn, [BASE["wallin"]]))
    return res

for hid in TOP:
    zf, zr = TOP[hid][:2]; zl = low_of(hid)
    # below the top floor: the house as the town draws it, cut at the floor and capped (the floor under the room)
    clear(); lot_house(SPEC_B[hid], 0, 0, False)
    if zf > 1e-3: export("cutbase:" + hid, slice_below(zf))   # a one-storey house on the ground has nothing below
    for kind, z, keep in (("full", zr - 0.002, True), ("low", zl, False)):
        for sd in "SENW":
            clear(); items = upper_cut(hid, z, keep, f"{hid}{sd}{kind}")
            for bm, _ in items: clip(bm, wedge(hid, sd))
            export(f"cutwall:{hid}:{sd}:{kind}", to_objs(items, f"{hid}{sd}{kind}"))

# ---- the office inside, at z = 0 (the engine lifts it to the floor) ----
INM = {"wood": mat("floorwood", "#e9c193", 0.7), "grass": mat("dockgrass", "#a9d48a", 0.9), "desk": mat("desk", "#f7f3ec", 0.4), "leg": mat("leg", "#4a4f55", 0.4, 0.6),
       "screen": mat("screen", "#5ab8ff", 0.2, 0, "#5ab8ff"), "mon": mat("mon", "#1d2228", 0.3), "chair": mat("chair", "#2e3a48", 0.6),
       "pot": mat("pot", "#b5624a", 0.8), "leaf": mat("leaf", "#4f9a4a", 0.8), "board": mat("board", "#2b1d14", 0.6), "route": mat("route", "#cfc6b8", 0.8),
       "dock": mat("dock", "#d9dde2", 0.35, 0.4), "glow": mat("dockglow", "#ffffff", 0.3, 0, "#ffffff")}
ROW = 0.48; SEAT = 0.2; DX = [-0.85, -0.32, 0.21]; CX = 0.62; DOCKX = 0.98; DY = {"PO": -0.92, "Leader": -0.46, "Dev": 0.0, "DBA": 0.46, "QA": 0.92}
root, M = kit(INM, "in")
z = 0.03   # the floor plate is each house's own (plate:<id>, below): square, or round in a round house
for s in (-1, 1):
    ry = s * ROW
    for dx in DX:
        M["desk"].box(dx - 0.2, ry - 0.11, z + 0.2, dx + 0.2, ry + 0.11, z + 0.225)
        for sx in (-0.18, 0.18):
            for sy in (-0.09, 0.09): M["leg"].box(dx + sx - 0.01, ry + sy - 0.01, z, dx + sx + 0.01, ry + sy + 0.01, z + 0.2)
        M["mon"].box(dx - 0.08, ry + s * 0.03 - 0.01, z + 0.225, dx + 0.08, ry + s * 0.03 + 0.01, z + 0.33)
        M["screen"].box(dx - 0.07, ry + s * 0.03 - s * 0.012 - 0.002, z + 0.235, dx + 0.07, ry + s * 0.03 - s * 0.012 + 0.002, z + 0.32)
        cy = s * (SEAT - 0.02)
        M["chair"].cyl(dx, cy + s * 0.0, z + 0.1, z + 0.12, 0.06, 12); M["leg"].cyl(dx, cy, z, z + 0.1, 0.01, 6)
for px, py in ((-IN + 0.12, IN - 0.12), (-IN + 0.12, -IN + 0.12), (CX + 0.05, IN - 0.1), (CX + 0.05, -IN + 0.1)):
    M["pot"].cyl(px, py, z, z + 0.1, 0.06, 12); M["leaf"].cyl(px, py, z + 0.1, z + 0.28, 0.09, 10)
M["board"].box(-0.9, IN - 0.012, z + 0.25, 0.3, IN - 0.002, z + 0.5)
export("cutin", finish(root, M))
PT = 0.015   # the floor plate on the cut floor
for hid in TOP:   # floor plates in the house's place (not scaled by the engine): wood, and the charging corner in grass
    zf = TOP[hid][0]; cx, cy = TOP[hid][2][2:]; k = scale_of(hid); root, M = kit(INM, "plate" + hid)
    hx, hy = TOP[hid][2][0] - T, TOP[hid][2][1] - T
    if TOP[hid][3]:
        R = hx; M["wood"].cyl(cx, cy, zf, zf + PT, R, 48)
        x0 = cx + (CX + 0.12) * k; th = math.acos(max(-1, min(1, (x0 - cx) / R))); n = 16
        arc = [(cx + R * math.cos(-th + 2 * th * i / n), cy + R * math.sin(-th + 2 * th * i / n), zf + PT + 0.003) for i in range(n + 1)]
        M["grass"].add(arc, [tuple(range(n + 1))])
    else:
        M["wood"].box(cx - hx, cy - hy, zf, cx + hx, cy + hy, zf + PT); M["grass"].box(cx + (CX + 0.12) * k, cy - IN * k, zf + PT, cx + (DOCKX + 0.15) * k, cy + IN * k, zf + PT + 0.003)
    export("plate:" + hid, finish(root, M))
root, M = kit(INM, "seg"); M["route"].box(-0.5, -0.5, 0, 0.5, 0.5, 1); export("seg", finish(root, M))
root, M = kit(INM, "dock"); M["dock"].cyl(0, 0, 0, 0.03, 0.12, 28); M["dock"].box(0.16, -0.04, 0, 0.2, 0.04, 0.22); export("dock", finish(root, M))
root, M = kit(INM, "dockglow"); M["glow"].cyl(0, 0, 0.03, 0.036, 0.09, 28); M["glow"].box(0.155, -0.025, 0.17, 0.16, 0.025, 0.2); export("dockglow", finish(root, M))

# ---- the five role robots (front = +x), white EVE style; eyes are their own mesh, white light the engine colours ----
RB = {"w": mat("eve", "#f6f8fb", 0.18), "v": mat("visor", "#0b0f18", 0.1), "d": mat("tread", "#3a3f46", 0.6), "e": mat("eyew", "#ffffff", 0.2, 0, "#ffffff"), "m": mat("botmetal", "#c9ced4", 0.3, 0.7)}
def ball(m, x, y, z, r, sx=1, sy=1, sz=1, seg=24, ring=12):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=r, location=(x, y, z)); o = bpy.context.object; o.scale = (sx, sy, sz)
    o.data.materials.append(m); [setattr(p, "use_smooth", True) for p in o.data.polygons]; return o
def cyl(m, x, y, z0, z1, r, seg=24, rot=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=seg, radius=r, depth=z1 - z0, location=(x, y, (z0 + z1) / 2)); o = bpy.context.object
    if rot: o.rotation_euler = rot
    o.data.materials.append(m); return o
def box(m, x0, y0, z0, x1, y1, z1, bev=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)); o = bpy.context.object; o.scale = (x1 - x0, y1 - y0, z1 - z0)
    if bev: bpy.ops.object.transform_apply(scale=True); md = o.modifiers.new("b", "BEVEL"); md.width = bev; md.segments = 3
    o.data.materials.append(m); return o
def visor_eyes(z, r, fx):
    v = ball(RB["v"], fx - r * 0.35, 0, z, r * 0.75, 0.55, 1, 0.62)
    eyes = [ball(RB["e"], fx + r * 0.02, s * r * 0.3, z + r * 0.02, r * 0.17, 0.5, 1, 0.7, 12, 6) for s in (-1, 1)]
    return v, eyes
def robot(role):
    clear(); body, eyes = [], []
    if role == "PO":      # floater: an egg that hovers, a head on top, two small fins
        body += [ball(RB["w"], 0, 0, 0.13, 0.055, 1, 1, 1.35), ball(RB["w"], 0, 0, 0.23, 0.05, 1.05, 1.05, 0.78)]
        for s in (-1, 1): body.append(ball(RB["w"], 0, s * 0.06, 0.13, 0.015, 1, 0.6, 2.2, 12, 6))
        v, e = visor_eyes(0.232, 0.05, 0.03); body.append(v); eyes += e
    elif role == "Leader":   # planner: tall, a head, holds a tablet, a short antenna
        body += [ball(RB["w"], 0, 0, 0.12, 0.06, 1, 1, 1.6), ball(RB["w"], 0, 0, 0.255, 0.052, 1.05, 1.05, 0.8), box(RB["v"], 0.05, -0.045, 0.09, 0.062, 0.045, 0.16)]
        body.append(cyl(RB["m"], 0, 0, 0.29, 0.33, 0.004, 8)); body.append(ball(RB["e"], 0, 0, 0.335, 0.008, 1, 1, 1, 10, 6))
        v, e = visor_eyes(0.257, 0.052, 0.032); body.append(v); eyes += e
    elif role == "Dev":      # tread: a box body on two treads, a head on a neck
        for s in (-1, 1): body.append(box(RB["d"], -0.06, s * 0.05 - 0.018, 0.0, 0.06, s * 0.05 + 0.018, 0.045, 0.012))
        body += [box(RB["w"], -0.05, -0.045, 0.045, 0.05, 0.045, 0.15, 0.02), cyl(RB["m"], 0, 0, 0.15, 0.175, 0.012, 10), ball(RB["w"], 0, 0, 0.205, 0.048, 1.1, 1.05, 0.75)]
        v, e = visor_eyes(0.206, 0.048, 0.03); body.append(v); eyes += e
    elif role == "DBA":      # cube: a rounded cube that hops, a band of lights, a small head
        body += [box(RB["w"], -0.065, -0.065, 0.0, 0.065, 0.065, 0.13, 0.025), box(RB["v"], 0.064, -0.05, 0.05, 0.068, 0.05, 0.08), ball(RB["w"], 0, 0, 0.165, 0.042, 1.1, 1.1, 0.75)]
        v, e = visor_eyes(0.166, 0.042, 0.026); body.append(v); eyes += e
    else:                     # QA scrub: a low round body with a brush ring and a dome head
        body += [cyl(RB["w"], 0, 0, 0.02, 0.075, 0.085, 32), cyl(RB["d"], 0, 0, 0.0, 0.02, 0.075, 32), ball(RB["w"], 0, 0, 0.1, 0.055, 1, 1, 0.7)]
        v, e = visor_eyes(0.105, 0.055, 0.03); body.append(v); eyes += e
    export("bot:" + role, body, smooth=True); export("boteye:" + role, eyes, smooth=True)
for r in ("PO", "Leader", "Dev", "DBA", "QA"): robot(r)

man = {"meshes": MESHES, "vbytes": len(V), "wall_h": WH, "low": LOW, "half": F2, "inside": IN,
       "floor": {h: TOP[h][0] + PT for h in TOP}, "room": {h: [scale_of(h), TOP[h][2][2], TOP[h][2][3]] for h in TOP},
       "top": {h: [TOP[h][0], TOP[h][1], max(TOP[h][2][0], TOP[h][2][1])] for h in TOP}, "row": ROW, "seat": SEAT, "desk_x": DX, "cx": CX, "dock_x": DOCKX, "dock_y": DY}
open(os.path.join(OUTD, "cut.bin"), "wb").write(bytes(V) + bytes(I))
json.dump(man, open(os.path.join(OUTD, "cut.json"), "w"), indent=0)
print("DONE cut", len(V), len(I), len(MESHES))
