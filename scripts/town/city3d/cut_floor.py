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
# each house's own wall parts, from the materials of its town model; where its body is cut (zf: through the main walls,
# below the roof or dome) and the room set on that cut: half width and centre, from the body's size in build_styles.py
STY = {  # pier (wall face), band (sill and head), glass, cut height, room half, room centre x, y
    "core":      ("#f4e4cc", "#ead5b6", ("glass", "#4f7fae"), 1.55, 1.2, 0, 0),       # tower body +-1.2
    "hayaku":    ("#f4f2ee", "#e4e2de", ("domeglass", "#9fd2f0"), 0.55, 0.8, 0, 0),   # round lab r 1.05: a round room

    "choinao":   ("#c8342a", "#a0764c", ("paper", "#fbeed2"), 0.45, 0.85, 0, 0),      # red column ring +-0.85
    "phetho":    ("#cdbb9c", "#b9a688", ("slit", "#2e3236"), 0.5, 1.05, 0, 0),        # keep walls +-1.05
    "doantau":   ("#b5624a", "#cdbb9c", ("roofglass", "#8fb8d8"), 0.45, 0.85, 0, 0),  # brick hall +-1.0 x +-0.7
    "toangtown": ("#8d9590", "#6f7772", ("slit", "#2e3236"), 0.45, 1.1, 0, 0),        # metal walls +-1.1
    "falling":   ("#2e3236", None,      ("shopglass", "#f6dca6"), 0.55, 1.1, 0, 0),   # arcade hall +-1.1
    "kpi":       ("#f4f2ee", "#cdbb9c", ("glass", "#4f7fae"), 0.55, 0.85, 0, 0.1),    # bank body x +-0.85, y -0.6..0.9
    "ivss":      ("#f4f2ee", "#cdbb9c", ("cabglass", "#5f9fcf"), 0.45, 1.0, 0, 0),    # tower base +-1.0
}
def sides(hw, cx, cy):
    return [("S", (cx - hw, cy - hw), (cx + hw, cy - hw), (0, -1)), ("E", (cx + hw, cy - hw), (cx + hw, cy + hw), (1, 0)),
            ("N", (cx + hw, cy + hw), (cx - hw, cy + hw), (0, 1)), ("W", (cx - hw, cy + hw), (cx - hw, cy - hw), (-1, 0))]

def style_mats(hid):
    pier, band, (gname, gcol) = STY[hid][:3]; col = SPEC_B[hid]["colour"]
    m = dict(BASE)
    m["pier"] = mat("pier-" + hid, pier, 0.55); m["spandrel"] = mat("band-" + hid, band or col, 0.6); m["ledge"] = mat("ledge-" + hid, band or col, 0.5)
    m["accent"] = mat("accent-" + hid, col, 0.45)
    if gname == "paper": m["glass"] = mat("paperglass-" + hid, gcol, 0.7, 0, "#ffd99a")
    elif gname == "slit": m["glass"] = mat("slit-" + hid, gcol, 0.5)
    else: m["glass"] = mat(gname + "glass-" + hid, gcol, 0.06, 0.2)
    return m

# a round house gets a round room (the owner, 2026-12-18: "round room too and push it"): its wall is a ring, cut in four
# quarters named like the sides (S faces -y, E +x, N +y, W -x) so the two nearest the camera go low the same way
ROUND = {"hayaku": 1.0}       # inner radius of the room's ring wall
def ring(m, a0, a1, r0, r1, z0, z1, cx=0.0, cy=0.0):
    P = lambda a, r, z: (cx + r * math.cos(a), cy + r * math.sin(a), z)
    m.add([P(a0, r0, z0), P(a1, r0, z0), P(a1, r1, z0), P(a0, r1, z0), P(a0, r0, z1), P(a1, r0, z1), P(a1, r1, z1), P(a0, r1, z1)],
          [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
def round_wall(M, sd, top, zf, R, cx, cy):
    mid = {"S": -math.pi / 2, "E": 0.0, "N": math.pi / 2, "W": math.pi}[sd]; z0 = zf + 0.03; top = z0 + top; t = 0.07
    n = 12; a = [mid - math.pi / 4 + k * (math.pi / 2) / n for k in range(n + 1)]
    sill = min(top, z0 + LOW)
    for k in range(n):
        ring(M["spandrel"], a[k], a[k + 1], R, R + t + 0.02, z0, sill, cx, cy); ring(M["wallin"], a[k], a[k + 1], R - 0.005, R, z0, sill, cx, cy)
        ring(M["cut"], a[k], a[k + 1], R, R + t + 0.02, top, top + 0.012, cx, cy)
        if top > z0 + LOW + 0.01:
            if k % 3 == 0: ring(M["pier"], a[k], a[k] + 0.06, R, R + t + 0.03, sill, top, cx, cy)      # a pier every third piece
            ring(M["glass"], a[k], a[k + 1], R + 0.03, R + 0.04, sill + 0.02, top - 0.08, cx, cy)
            ring(M["spandrel"], a[k], a[k + 1], R, R + t + 0.02, top - 0.08, top, cx, cy)

def wall(M, side, top, zf):
    nm, a, b, n = side; t = 0.07; z0 = zf + 0.03; top = z0 + top
    L = math.hypot(b[0] - a[0], b[1] - a[1]); ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    def bx(m, u0, u1, d0, d1, za, zb):
        p0 = (a[0] + ux * u0 + n[0] * d0, a[1] + uy * u0 + n[1] * d0); p1 = (a[0] + ux * u1 + n[0] * d1, a[1] + uy * u1 + n[1] * d1)
        M[m].box(min(p0[0], p1[0]), min(p0[1], p1[1]), za, max(p0[0], p1[0]), max(p0[1], p1[1]), zb)
    sill = min(top, z0 + LOW)
    bx("spandrel", 0, L, -t, 0.04, z0, sill); bx("wallin", 0, L, -t - 0.005, -t, z0, sill)
    if top > z0 + LOW + 0.01:
        cols = 5; gw = L / cols
        for k in range(cols + 1):
            u = k * gw; w = 0.04 if 0 < k < cols else 0.07
            bx("pier", u - w, u + w, -t, 0.05, sill, top)
        for k in range(cols):
            bx("glass", k * gw + 0.04, (k + 1) * gw - 0.04, -0.02, -0.01, sill + 0.02, top - 0.08)
            bx("frame", k * gw + 0.04, (k + 1) * gw - 0.04, -0.03, 0.0, sill, sill + 0.02)
        bx("spandrel", 0, L, -t, 0.04, top - 0.08, top)
    bx("cut", 0, L, -t, 0.04, top, top + 0.012)          # the cut: a flat section on top of the wall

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

for hid in STY:
    zf, hw, cx, cy = STY[hid][3:]; mats = style_mats(hid)
    clear(); lot_house(SPEC_B[hid], 0, 0, False)                     # the house as the town draws it
    export("cutbase:" + hid, slice_below(zf))
    for sd in sides(hw, cx, cy):
        for kind, h in (("full", WH), ("low", LOW)):
            root, M = kit(mats, f"{hid}{sd[0]}{kind}")
            if hid in ROUND: round_wall(M, sd[0], h, zf - 0.03, ROUND[hid], cx, cy)
            else: wall(M, sd, h, zf - 0.03)
            export(f"cutwall:{hid}:{sd[0]}:{kind}", finish(root, M))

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
for hid in STY:   # floor plates in the house's place (not scaled by the engine): wood, and the charging corner in grass
    zf, hw, cx, cy = STY[hid][3:]; k = hw / F2; root, M = kit(INM, "plate" + hid)
    if hid in ROUND:
        R = ROUND[hid]; M["wood"].cyl(cx, cy, zf, zf + 0.03, R, 48)
        x0 = (CX + 0.12) * k; th = math.acos(min(1, x0 / R)); n = 16
        arc = [(cx + R * math.cos(-th + 2 * th * i / n), cy + R * math.sin(-th + 2 * th * i / n), zf + 0.034) for i in range(n + 1)]
        M["grass"].add(arc, [tuple(range(n + 1))])
    else:
        M["wood"].box(cx - IN * k, cy - IN * k, zf, cx + IN * k, cy + IN * k, zf + 0.03); M["grass"].box(cx + (CX + 0.12) * k, cy - IN * k, zf + 0.03, cx + IN * k, cy + IN * k, zf + 0.034)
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
       "floor": {h: STY[h][3] + 0.03 for h in STY}, "room": {h: [STY[h][4] / F2, STY[h][5], STY[h][6]] for h in STY}, "row": ROW, "seat": SEAT, "desk_x": DX, "cx": CX, "dock_x": DOCKX, "dock_y": DY}
open(os.path.join(OUTD, "cut.bin"), "wb").write(bytes(V) + bytes(I))
json.dump(man, open(os.path.join(OUTD, "cut.json"), "w"), indent=0)
print("DONE cut", len(V), len(I), len(MESHES))
