# Each house's own office inside and its own workers (the owner, 2026-12-18: "the office view need the inferior design
# different in each kind of building, and the avatar need another kind of workers inside each type of building too,
# make all with high poly 3D standard and more variant to randomly display each time come into the office."
# / "no keep of the route trace and robot like wall-e film style").
# 2026-12-19: no route network, no dock line; the room plan (desk pairs, lounge, request board) and a walk map per
# room (see DESKS). Still from the v5 floor: one robot per role (PO floater, Leader
# planner, Dev tread, DBA cube, QA scrub), our own robots in the style and idea of the Wall-E film (sleek EVE-like
# shells, round visors, glowing eyes). New: per house style a theme (floor, desks, wall and corner props, dock pad) in
# 3 variants (the engine picks one at random each time the floor opens) and a worker family (shell colour, finish and
# kit per role in the house's theme). High poly: bevelled edges, 32 to 64 sided rounds, smooth shading.
# Exec'd by cut_floor.py after its own meshes (needs mat, export, clear, TOP, scale_of, T, ROW, SEAT, DX, CX, DOCKX,
# DY, OUTD, V, I, MESHES). Writes public/town3d/rooms/<style>.bin + .json: plate:<v>, cutin:<v>, dock:<v>, bot:<role>,
# boteye:<role>.
import random

def _obj(bm, m, smooth, mtx=None):
    if mtx is not None: bm.transform(mtx)
    for f in bm.faces: f.smooth = smooth
    me = bpy.data.meshes.new("p"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("p", me); o.data.materials.append(m); bpy.context.scene.collection.objects.link(o); PARTS.append(o); return o
PARTS = []
def _bev(bm, w, seg):
    if w > 0: bmesh.ops.bevel(bm, geom=list(bm.verts) + list(bm.edges), offset=w, segments=seg, profile=0.5, affect="EDGES", clamp_overlap=True)
def BX(m, x0, y0, z0, x1, y1, z1, bev=0.006, seg=2, mtx=None):
    """a box with rounded edges (bev), corners given in world space; mtx turns it about its own centre"""
    x0, x1 = min(x0, x1), max(x0, x1); y0, y1 = min(y0, y1), max(y0, y1); z0, z1 = min(z0, z1), max(z0, z1)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(x1 - x0, y1 - y0, z1 - z0), verts=bm.verts)
    _bev(bm, min(bev, 0.45 * min(x1 - x0, y1 - y0, z1 - z0)), seg)
    c = Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    return _obj(bm, m, bev > 0, c @ (mtx or Matrix.Identity(4)))
def CY(m, x, y, z0, z1, r, r2=None, seg=40, bev=0.0, axis="z", smooth=True):
    """a cylinder (or cone with r2) from z0 to z1 along its axis, centred at x, y"""
    seg = max(10, min(seg, int(max(r, r2 or 0) * 900)))
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=abs(z1 - z0))
    if bev: _bev(bm, min(bev, 0.4 * r, 0.4 * abs(z1 - z0)), 2)
    rot = {"z": Matrix.Identity(4), "x": Matrix.Rotation(math.pi / 2, 4, "Y"), "y": Matrix.Rotation(math.pi / 2, 4, "X")}[axis]
    zc = (z0 + z1) / 2
    pos = (x, y, zc) if axis == "z" else ((zc, y, x) if axis == "x" else (x, zc, y))
    return _obj(bm, m, smooth, Matrix.Translation(pos) @ rot)
def SP(m, x, y, z, r, sx=1, sy=1, sz=1, seg=40, ring=20):
    k = max(sx, sy, sz); seg = max(10, min(seg, int(r * k * 900))); ring = max(6, min(ring, seg // 2))
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=ring, radius=r)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts); return _obj(bm, m, True, Matrix.Translation((x, y, z)))
def TO(m, x, y, z, R, r, seg=40, rseg=12, axis="z", sz=1.0):
    seg = max(12, min(seg, int(R * 900))); rseg = max(6, min(rseg, int(r * 900)))
    bm = bmesh.new(); vs = []
    for i in range(seg):
        a = 2 * math.pi * i / seg; ring_ = []
        for j in range(rseg):
            b = 2 * math.pi * j / rseg; rr = R + r * math.cos(b)
            ring_.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), r * math.sin(b) * sz)))
        vs.append(ring_)
    for i in range(seg):
        for j in range(rseg): bm.faces.new([vs[i][j], vs[(i + 1) % seg][j], vs[(i + 1) % seg][(j + 1) % rseg], vs[i][(j + 1) % rseg]])
    rot = {"z": Matrix.Identity(4), "x": Matrix.Rotation(math.pi / 2, 4, "Y"), "y": Matrix.Rotation(math.pi / 2, 4, "X")}[axis]
    return _obj(bm, m, True, Matrix.Translation((x, y, z)) @ rot)
def take():
    global PARTS
    out = PARTS; PARTS = []; return out
def RZ(a): return Matrix.Rotation(a, 4, "Z")
def RX(a): return Matrix.Rotation(a, 4, "X")

Z0 = 0.03                                  # the office floor (cutin is lifted by the engine to the house floor)
SIDES = (-1, 1)
def dy(s, w): return s * (0.37 + w)        # desk local depth w (0 = the robot's edge, 0.22 = the far edge) to world y
def wy(s, w): return s * (1.1 - w)         # back strip depth w from the wall to world y
DOCKS = list(DY.values())

# ---------- shared props (each takes a material dict P of its theme) ----------
def plant(P, x, y, h=0.26, pot="pot", leaf="leaf", kind=0):
    CY(P[pot], x, y, Z0, Z0 + 0.09, 0.055, 0.045, 32, 0.006); CY(P.get("soil", P[pot]), x, y, Z0 + 0.088, Z0 + 0.092, 0.05, None, 32)
    if kind == 0:   # round bush
        for i in range(7):
            a = i * 2.4; r = 0.035 + 0.01 * (i % 3)
            SP(P[leaf], x + 0.03 * math.cos(a), y + 0.03 * math.sin(a), Z0 + 0.12 + 0.025 * (i % 4) + h * 0.25, r, 1, 1, 0.9, 20, 10)
    elif kind == 1:  # tall leaves
        for i in range(9):
            a = i * 2 * math.pi / 9; l = h * (0.6 + 0.4 * ((i * 7) % 5) / 5)
            BX(P[leaf], x - 0.008, y - 0.003, Z0 + 0.09, x + 0.008, y + 0.003, Z0 + 0.09 + l, 0.002, 1,
               RZ(a) @ Matrix.Translation((0.0, 0.0, 0.0)) @ RX(0.25))
    else:            # a little tree
        CY(P.get("trunk", P[pot]), x, y, Z0 + 0.09, Z0 + h * 0.7, 0.008, 0.005, 12)
        for i in range(5): SP(P[leaf], x + 0.025 * math.cos(i * 1.3), y + 0.025 * math.sin(i * 1.3), Z0 + h * 0.75 + 0.02 * (i % 2), 0.045, 1, 1, 0.8, 24, 12)
def shelf(P, x0, x1, s, w0, w1, h, n, body="wood", items=("book",), seed=0):
    rnd_ = random.Random(seed); y0, y1 = wy(s, w0), wy(s, w1)
    BX(P[body], x0, y0, Z0, x0 + 0.015, y1, Z0 + h); BX(P[body], x1 - 0.015, y0, Z0, x1, y1, Z0 + h)
    for k in range(n + 1):
        z = Z0 + k * h / n; BX(P[body], x0, y0, z, x1, y1, z + 0.012)
        if k == n: break
        x = x0 + 0.02
        while x < x1 - 0.05:
            it = rnd_.choice(items); wd = 0.012 + rnd_.random() * 0.012
            if it == "book": BX(P[rnd_.choice(["b1", "b2", "b3"])], x, min(y0, y1) + 0.01, z + 0.012, x + wd, max(y0, y1) - 0.01, z + 0.012 + h / n * (0.55 + 0.3 * rnd_.random()), 0.002, 1); x += wd + 0.003
            elif it == "box": BX(P[rnd_.choice(["b1", "b2", "b3"])], x, min(y0, y1) + 0.01, z + 0.012, x + 0.06, max(y0, y1) - 0.01, z + 0.012 + h / n * 0.6, 0.005); x += 0.07
            elif it == "jar": CY(P["glass"], x + 0.02, (y0 + y1) / 2, z + 0.012, z + 0.012 + h / n * 0.5, 0.018, None, 24); x += 0.05
            else: x += 0.03
def crate(P, x, y, sz, m="crate", rot=0.0):
    BX(P[m], x - sz, y - sz, Z0, x + sz, y + sz, Z0 + 2 * sz, 0.004, 1, RZ(rot))
    for k in (-1, 1):
        BX(P.get("strap", P[m]), x - sz - 0.002, y + k * sz * 0.6 - 0.006, Z0, x + sz + 0.002, y + k * sz * 0.6 + 0.006, Z0 + 2 * sz + 0.002, 0.001, 1, RZ(rot))
def barrel(P, x, y, h=0.16, r=0.05, m="barrel"):
    CY(P[m], x, y, Z0, Z0 + h, r, None, 40, 0.006)
    for z in (0.2, 0.8): TO(P.get("strap", P[m]), x, y, Z0 + h * z, r + 0.001, 0.004, 40, 8)
def lamp_desk(P, x, y, s, shade="shade", m="metal"):
    CY(P[m], x, y, Z0 + 0.225, Z0 + 0.232, 0.025, None, 32); CY(P[m], x, y, Z0 + 0.232, Z0 + 0.3, 0.004, None, 12)
    CY(P[shade], x, y - s * 0.02, Z0 + 0.28, Z0 + 0.31, 0.03, 0.012, 32, 0.0)
def monitor(P, x, y, s, w=0.08, h=0.07, z=None, tilt=0.12, scr="screen", body="mon"):
    z = Z0 + 0.225 if z is None else z
    CY(P[body], x, y + s * 0.02, z, z + 0.006, 0.03, None, 32); CY(P[body], x, y + s * 0.025, z, z + 0.05, 0.006, None, 12)
    BX(P[body], x - w, y - 0.007, z + 0.03, x + w, y + 0.007, z + 0.03 + 2 * h, 0.004, 2, RX(-s * tilt))
    BX(P[scr], x - w + 0.006, y - s * 0.0085 - 0.001, z + 0.036, x + w - 0.006, y - s * 0.0085 + 0.001, z + 0.024 + 2 * h, 0, 1, RX(-s * tilt))
def keyboard(P, x, y, m="mon"):
    BX(P[m], x - 0.06, y - 0.02, Z0 + 0.225, x + 0.06, y + 0.02, Z0 + 0.232, 0.002, 1)
def mug(P, x, y, m="mug"):
    CY(P[m], x, y, Z0 + 0.225, Z0 + 0.255, 0.013, None, 24, 0.002); TO(P[m], x + 0.015, y, Z0 + 0.24, 0.008, 0.0025, 16, 6, "y")
def rug(P, m, x0, y0, x1, y1): BX(P[m], x0, y0, Z0, x1, y1, Z0 + 0.004, 0.002, 1)
def frame(P, x, s, w, h, z, m="frame", art="art"):
    y = wy(s, 0.0)
    for u in (-w * 0.8, w * 0.8): BX(P[m], x + u - 0.006, y - 0.006, Z0, x + u + 0.006, y + 0.006, z + 0.02, 0.002, 1)   # its stand
    BX(P[m], x - w, y - 0.008, z, x + w, y + 0.008, z + h, 0.003, 1); BX(P[art], x - w + 0.012, y - s * 0.009, z + 0.012, x + w - 0.012, y - s * 0.011, z + h - 0.012, 0, 1)
def pendant(P, x, y, z, m="metal", bulb="bulb"):
    CY(P[m], x, y, z, z + 0.4, 0.002, None, 8); CY(P[m], x, y, z - 0.03, z, 0.04, 0.012, 40); SP(P[bulb], x, y, z - 0.025, 0.015, 1, 1, 1, 20, 10)

# ---------- desks (each in its theme; robot stands at y = s * SEAT, faces the desk) ----------
def desk_modern(P, dx, s, v):
    BX(P["desk"], dx - 0.2, dy(s, 0), Z0 + 0.205, dx + 0.2, dy(s, 0.22), Z0 + 0.225, 0.006)
    for u in (-0.17, 0.17):
        BX(P["metal"], dx + u - 0.008, dy(s, 0.08), Z0 + 0.01, dx + u + 0.008, dy(s, 0.14), Z0 + 0.205, 0.003)
        BX(P["metal"], dx + u - 0.01, dy(s, 0.0), Z0, dx + u + 0.01, dy(s, 0.22), Z0 + 0.012, 0.004)
    if v == 1: BX(P["glassp"], dx - 0.2, dy(s, 0.215), Z0 + 0.225, dx + 0.2, dy(s, 0.225), Z0 + 0.36, 0.002)
    monitor(P, dx - 0.07, dy(s, 0.15), s); monitor(P, dx + 0.07, dy(s, 0.15), s)
    keyboard(P, dx, dy(s, 0.06)); mug(P, dx + 0.15, dy(s, 0.05))
def desk_lab(P, dx, s, v):
    BX(P["desk"], dx - 0.2, dy(s, 0), Z0 + 0.19, dx + 0.2, dy(s, 0.22), Z0 + 0.225, 0.012, 3)
    BX(P["cab"], dx - 0.19, dy(s, 0.03), Z0, dx + 0.19, dy(s, 0.21), Z0 + 0.19, 0.01, 2)
    for u in (-0.095, 0.095): CY(P["metal"], dx + u, Z0 + 0.12, dy(s, 0.022), dy(s, 0.032), 0.012, None, 24, axis="y")  # drawer knobs (axis y: 2nd arg is the height)
    if v != 2:   # a holo disc with its light column
        CY(P["metal"], dx - 0.08, dy(s, 0.12), Z0 + 0.225, Z0 + 0.24, 0.05, None, 48, 0.004); CY(P["holo"], dx - 0.08, dy(s, 0.12), Z0 + 0.24, Z0 + 0.33, 0.04, 0.03, 48)
    else:        # a small robot arm
        CY(P["metal"], dx - 0.08, dy(s, 0.12), Z0 + 0.225, Z0 + 0.245, 0.03, None, 32, 0.004)
        BX(P["accent"], dx - 0.088, dy(s, 0.112), Z0 + 0.245, dx - 0.072, dy(s, 0.128), Z0 + 0.33, 0.006, 2, RZ(0.3)); SP(P["metal"], dx - 0.08, dy(s, 0.12), Z0 + 0.335, 0.012)
    BX(P["mon"], dx + 0.02, dy(s, 0.16), Z0 + 0.225, dx + 0.16, dy(s, 0.175), Z0 + 0.33, 0.01, 3); BX(P["screen"], dx + 0.03, dy(s, 0.158), Z0 + 0.235, dx + 0.15, dy(s, 0.16), Z0 + 0.32, 0, 1)
def desk_low(P, dx, s, v):   # lacquer table
    BX(P["desk"], dx - 0.2, dy(s, 0), Z0 + 0.15, dx + 0.2, dy(s, 0.22), Z0 + 0.172, 0.008, 3)
    for u in (-0.18, 0.18):
        for w in (0.02, 0.2): CY(P["leg"], dx + u, dy(s, w), Z0, Z0 + 0.15, 0.012, 0.009, 16)
    TO(P["gold"], dx, dy(s, 0.11), Z0 + 0.172, 0.06, 0.002, 48, 6)
    BX(P["paper"], dx - 0.1, dy(s, 0.03), Z0 + 0.172, dx + 0.06, dy(s, 0.12), Z0 + 0.175, 0.001, 1)
    CY(P["ink"], dx + 0.12, dy(s, 0.08), Z0 + 0.172, Z0 + 0.185, 0.025, None, 32, 0.003)
    if v == 1:  # a scroll stand
        BX(P["wood"], dx - 0.1, dy(s, 0.17), Z0 + 0.172, dx + 0.1, dy(s, 0.2), Z0 + 0.3, 0.004); BX(P["paper"], dx - 0.09, dy(s, 0.168), Z0 + 0.19, dx + 0.09, dy(s, 0.17), Z0 + 0.29, 0, 1)
    else:       # an incense burner
        CY(P["bronze"], dx - 0.13, dy(s, 0.17), Z0 + 0.172, Z0 + 0.2, 0.025, 0.03, 32, 0.004); SP(P["bronze"], dx - 0.13, dy(s, 0.17), Z0 + 0.205, 0.012)
    CY(P["cushion"], dx, s * SEAT, Z0, Z0 + 0.02, 0.07, None, 40, 0.008)
def desk_scrap(P, dx, s, v):
    for k in range(5): BX(P["plank"], dx - 0.2, dy(s, k * 0.044), Z0 + 0.19, dx + 0.2, dy(s, k * 0.044 + 0.042), Z0 + 0.21 + 0.002 * (k % 2), 0.003, 1, RZ(0.01 * (k - 2)))
    for u in (-0.15, 0.15): barrel(P, dx + u, dy(s, 0.11), 0.19, 0.045, "barrel")
    BX(P["map"], dx - 0.12, dy(s, 0.04), Z0 + 0.212, dx + 0.1, dy(s, 0.17), Z0 + 0.214, 0, 1, RZ(0.08))
    if v != 1: CY(P["metal"], dx + 0.15, dy(s, 0.15), Z0 + 0.212, Z0 + 0.27, 0.018, None, 24); SP(P["flame"], dx + 0.15, dy(s, 0.15), Z0 + 0.25, 0.012, 1, 1, 1.4)
    else: BX(P["radio"], dx + 0.08, dy(s, 0.12), Z0 + 0.212, dx + 0.18, dy(s, 0.19), Z0 + 0.27, 0.006); CY(P["metal"], dx + 0.16, dy(s, 0.15), Z0 + 0.27, Z0 + 0.36, 0.002, None, 8)
def desk_counter(P, dx, s, v):
    BX(P["wood"], dx - 0.2, dy(s, 0.02), Z0, dx + 0.2, dy(s, 0.22), Z0 + 0.2, 0.006)
    for u in range(-3, 4): BX(P["wood2"], dx + u * 0.055 - 0.02, dy(s, 0.019), Z0 + 0.02, dx + u * 0.055 + 0.02, dy(s, 0.017), Z0 + 0.18, 0.003, 1)
    BX(P["desk"], dx - 0.21, dy(s, 0), Z0 + 0.2, dx + 0.21, dy(s, 0.22), Z0 + 0.222, 0.006)
    CY(P["brass"], dx, dy(s, 0.005), Z0 + 0.235, Z0 + 0.235, 0.004, None, 12)
    BX(P["brass"], dx - 0.2, dy(s, 0.0), Z0 + 0.222, dx + 0.2, dy(s, 0.01), Z0 + 0.232, 0.004)
    if v == 0:  # an old screen with a green line
        BX(P["mon"], dx - 0.06, dy(s, 0.1), Z0 + 0.222, dx + 0.06, dy(s, 0.2), Z0 + 0.32, 0.012, 3); BX(P["screen"], dx - 0.045, dy(s, 0.097), Z0 + 0.24, dx + 0.045, dy(s, 0.099), Z0 + 0.305, 0, 1)
    else:       # a ticket punch and stamps
        BX(P["metal"], dx - 0.05, dy(s, 0.1), Z0 + 0.222, dx + 0.02, dy(s, 0.15), Z0 + 0.26, 0.006); BX(P["paper"], dx + 0.04, dy(s, 0.06), Z0 + 0.222, dx + 0.14, dy(s, 0.12), Z0 + 0.226, 0.001)
    lamp_desk(P, dx + 0.15, dy(s, 0.17), s, "shade", "brass")
def desk_bench(P, dx, s, v):
    BX(P["plate"], dx - 0.2, dy(s, 0), Z0 + 0.2, dx + 0.2, dy(s, 0.22), Z0 + 0.215, 0.003)
    for u in (-0.19, 0.19):
        for w in (0.01, 0.21): BX(P["metal"], dx + u - 0.01, dy(s, w) - 0.01, Z0, dx + u + 0.01, dy(s, w) + 0.01, Z0 + 0.2, 0.002)
    BX(P["metal"], dx - 0.19, dy(s, 0.02), Z0 + 0.06, dx + 0.19, dy(s, 0.2), Z0 + 0.07, 0.002)
    BX(P["ammo"], dx - 0.18, dy(s, 0.05), Z0 + 0.07, dx - 0.08, dy(s, 0.17), Z0 + 0.13, 0.004); BX(P["ammo"], dx + 0.05, dy(s, 0.05), Z0 + 0.07, dx + 0.15, dy(s, 0.17), Z0 + 0.13, 0.004)
    BX(P["metal"], dx - 0.2, dy(s, 0.21), Z0 + 0.215, dx + 0.2, dy(s, 0.22), Z0 + 0.38, 0.002)   # peg board
    for k in range(3):  # tools on the board
        BX(P["dark"], dx - 0.15 + k * 0.1, dy(s, 0.205), Z0 + 0.26, dx - 0.13 + k * 0.1, dy(s, 0.21), Z0 + 0.35, 0.003)
    if v != 1:  # a rifle laid on the bench
        BX(P["dark"], dx - 0.14, dy(s, 0.09), Z0 + 0.215, dx + 0.1, dy(s, 0.11), Z0 + 0.235, 0.003); BX(P["wood"], dx + 0.1, dy(s, 0.085), Z0 + 0.215, dx + 0.17, dy(s, 0.115), Z0 + 0.24, 0.005)
        BX(P["dark"], dx - 0.04, dy(s, 0.095), Z0 + 0.235, dx + 0.0, dy(s, 0.105), Z0 + 0.25, 0.002)
    else:       # a laptop
        BX(P["mon"], dx - 0.06, dy(s, 0.05), Z0 + 0.215, dx + 0.06, dy(s, 0.13), Z0 + 0.222, 0.003); BX(P["mon"], dx - 0.06, dy(s, 0.13), Z0 + 0.222, dx + 0.06, dy(s, 0.138), Z0 + 0.3, 0.003, 1, RX(-s * 0.2))
        BX(P["screen"], dx - 0.05, dy(s, 0.128), Z0 + 0.228, dx + 0.05, dy(s, 0.129), Z0 + 0.294, 0, 1, RX(-s * 0.2))
    lamp_desk(P, dx - 0.17, dy(s, 0.17), s, "bulb", "dark")
def desk_arcade(P, dx, s, v):
    col = ["cab1", "cab2", "cab3"][int((dx + 1) * 2) % 3]
    BX(P[col], dx - 0.16, dy(s, 0.05), Z0, dx + 0.16, dy(s, 0.22), Z0 + 0.36, 0.012, 3)
    BX(P["dark"], dx - 0.14, dy(s, 0.0), Z0 + 0.15, dx + 0.14, dy(s, 0.06), Z0 + 0.2, 0.008, 2)
    BX(P["screen"], dx - 0.12, dy(s, 0.049), Z0 + 0.22, dx + 0.12, dy(s, 0.051), Z0 + 0.32, 0, 1, RX(-s * 0.15))
    BX(P["neon"], dx - 0.15, dy(s, 0.048), Z0 + 0.335, dx + 0.15, dy(s, 0.05), Z0 + 0.355, 0.004)
    CY(P["metal"], dx - 0.07, dy(s, 0.025), Z0 + 0.2, Z0 + 0.23, 0.004, None, 12); SP(P["btnr"], dx - 0.07, dy(s, 0.025), Z0 + 0.232, 0.011)
    for k in range(3): CY(P[["btnr", "btny", "btnb"][k]], dx + 0.02 + k * 0.035, dy(s, 0.03), Z0 + 0.2, Z0 + 0.206, 0.01, None, 24, 0.002)
    if v == 2: CY(P["stool"], dx, s * (SEAT + 0.02), Z0, Z0 + 0.012, 0.06, None, 40, 0.004)
def desk_banker(P, dx, s, v):
    BX(P["desk"], dx - 0.2, dy(s, 0), Z0 + 0.2, dx + 0.2, dy(s, 0.22), Z0 + 0.222, 0.008, 3)
    for u in (-1, 1): BX(P["desk"], dx + u * 0.13 - 0.065, dy(s, 0.02), Z0, dx + u * 0.13 + 0.065, dy(s, 0.21), Z0 + 0.2, 0.008, 2)
    for u in (-1, 1):
        for k in range(3): BX(P["wood2"], dx + u * 0.13 - 0.055, dy(s, 0.019), Z0 + 0.02 + k * 0.06, dx + u * 0.13 + 0.055, dy(s, 0.017), Z0 + 0.07 + k * 0.06, 0.004); SP(P["gold"], dx + u * 0.13, dy(s, 0.012), Z0 + 0.045 + k * 0.06, 0.005)
    BX(P["leather"], dx - 0.12, dy(s, 0.03), Z0 + 0.222, dx + 0.12, dy(s, 0.15), Z0 + 0.225, 0.002)
    CY(P["brass"], dx - 0.15, dy(s, 0.17), Z0 + 0.222, Z0 + 0.23, 0.025, None, 32); CY(P["brass"], dx - 0.15, dy(s, 0.17), Z0 + 0.23, Z0 + 0.29, 0.004, None, 12)
    BX(P["greenglass"], dx - 0.2, dy(s, 0.15), Z0 + 0.285, dx - 0.1, dy(s, 0.19), Z0 + 0.31, 0.01, 3)
    if v != 1:
        BX(P["ledger"], dx - 0.06, dy(s, 0.05), Z0 + 0.225, dx + 0.08, dy(s, 0.14), Z0 + 0.24, 0.004)
        BX(P["paper"], dx - 0.055, dy(s, 0.055), Z0 + 0.24, dx + 0.075, dy(s, 0.135), Z0 + 0.242, 0.001, 1)
    else:   # an abacus
        BX(P["wood"], dx - 0.08, dy(s, 0.08), Z0 + 0.225, dx + 0.08, dy(s, 0.15), Z0 + 0.232, 0.003)
        for k in range(4):
            for j in range(6): SP(P["gold"], dx - 0.06 + j * 0.022, dy(s, 0.09 + k * 0.016), Z0 + 0.238, 0.006, 1, 1, 0.7, 16, 8)
def desk_console(P, dx, s, v):
    BX(P["console"], dx - 0.2, dy(s, 0.02), Z0, dx + 0.2, dy(s, 0.22), Z0 + 0.19, 0.008, 2)
    BX(P["console"], dx - 0.2, dy(s, 0.0), Z0 + 0.19, dx + 0.2, dy(s, 0.16), Z0 + 0.215, 0.008, 2, RX(s * 0.25))
    for k in range(6):
        for j in range(2): CY(P[["btng", "btny", "btnr"][(k + j) % 3]], dx - 0.15 + k * 0.06, dy(s, 0.04 + j * 0.05), Z0 + 0.21 + j * 0.012, Z0 + 0.218 + j * 0.012, 0.008, None, 20)
    CY(P["mon"], dx, dy(s, 0.2), Z0 + 0.215, Z0 + 0.235, 0.075, None, 48, 0.004)
    BX(P["mon"], dx - 0.09, dy(s, 0.19), Z0 + 0.19, dx + 0.09, dy(s, 0.22), Z0 + 0.36, 0.01, 3)
    CY(P["scope"], dx, Z0 + 0.275, dy(s, 0.184), dy(s, 0.19), 0.064, None, 48, axis="y", smooth=False)   # the scope face
    TO(P["metal"], dx, dy(s, 0.187), Z0 + 0.275, 0.066, 0.004, 48, 8, "y")
    if v == 1: monitor(P, dx + 0.16, dy(s, 0.12), s, 0.035, 0.03, Z0 + 0.215, 0.1)
    CY(P["chair"], dx, s * (SEAT + 0.02), Z0, Z0 + 0.012, 0.055, None, 40, 0.004)

# ---------- the 9 themes: materials, floor, desks, decor per variant ----------
def M_(n, c, r=0.6, me=0.0, e=None): return mat(n, c, r, me, e)
COMMON = lambda t: {"metal": M_(t + "metal", "#b9c0c8", 0.3, 0.8), "dark": M_(t + "dark", "#2a2e33", 0.5, 0.4), "mon": M_(t + "mon", "#1d2228", 0.3),
                    "screen": M_(t + "screen", "#5ab8ff", 0.2, 0, "#5ab8ff"), "glass": M_(t + "glass", "#9fd3ff", 0.05, 0.1), "bulb": M_(t + "bulb", "#ffe2a0", 0.3, 0, "#ffd27a"),
                    "pot": M_(t + "pot", "#b5624a", 0.8), "soil": M_(t + "soil", "#3b2a1e", 1.0), "leaf": M_(t + "leaf", "#4f9a4a", 0.8), "leaf2": M_(t + "leaf2", "#7cbf5a", 0.8),
                    "trunk": M_(t + "trunk", "#6b4a2e", 0.9), "b1": M_(t + "b1", "#b2463a", 0.7), "b2": M_(t + "b2", "#3d6fa8", 0.7), "b3": M_(t + "b3", "#d9b44a", 0.7),
                    "mug": M_(t + "mug", "#f2efe9", 0.4), "frame": M_(t + "frame", "#2b2b2b", 0.5), "art": M_(t + "art", "#e9a55a", 0.8), "shade": M_(t + "shade", "#fff1d0", 0.5, 0, "#ffe6a8"),
                    "strap": M_(t + "strap", "#4a4f55", 0.5, 0.6)}
def theme(hid, v):
    """materials, floor plate colour, desk builder and decor for house style hid, variant v (0, 1, 2)"""
    P = COMMON(hid + str(v)); f = None; D = None
    def decor(): pass
    if hid == "core":          # the company tower: open office (0), glass pods (1), green atrium (2)
        P.update(desk=M_("cdesk%d" % v, ["#f4f4f2", "#e8e2d8", "#f7f7f7"][v], 0.4), glassp=M_("cglassp%d" % v, "#bfe3ff", 0.05, 0.1), sofa=M_("csofa%d" % v, ["#3b5b8c", "#8c3b4a", "#3c7a5a"][v], 0.8),
                 carpet=M_("ccarpet%d" % v, ["#5d6670", "#4a5160", "#6d7a63"][v], 1.0), accent=M_("caccent%d" % v, "#ff9a3c", 0.5), coffee=M_("ccoffee", "#3a2a20", 0.4, 0.3))
        f = ["#a9adb3", "#c6c2bb", "#d8d0c0"][v]; D = desk_modern
        def decor():
            for s in SIDES:
                if v == 0:
                    BX(P["sofa"], -1.0, wy(s, 0.02), Z0, -0.5, wy(s, 0.16), Z0 + 0.1, 0.03, 3); BX(P["sofa"], -1.0, wy(s, 0.02), Z0, -0.5, wy(s, 0.06), Z0 + 0.2, 0.025, 3)
                    BX(P["coffee"], -0.85, wy(s, 0.22), Z0, -0.65, wy(s, 0.32), Z0 + 0.08, 0.01, 2); plant(P, -0.3, wy(s, 0.12), 0.3, kind=1)
                    BX(P["coffee"], 0.0, wy(s, 0.02), Z0, 0.45, wy(s, 0.18), Z0 + 0.22, 0.008); CY(P["metal"], 0.1, wy(s, 0.1), Z0 + 0.22, Z0 + 0.3, 0.035, None, 32, 0.008)
                    for k in range(3): mug(P, 0.25 + k * 0.05, wy(s, 0.1) - 0.0 if True else 0) if False else CY(P["mug"], 0.25 + k * 0.05, wy(s, 0.1), Z0 + 0.22, Z0 + 0.25, 0.013, None, 24, 0.002)
                elif v == 1:
                    for x0 in (-1.0, -0.4):
                        BX(P["glassp"], x0, wy(s, 0.0), Z0, x0 + 0.5, wy(s, 0.01), Z0 + 0.4, 0.002); BX(P["glassp"], x0, wy(s, 0.0), Z0, x0 + 0.01, wy(s, 0.4), Z0 + 0.4, 0.002)
                        BX(P["glassp"], x0 + 0.49, wy(s, 0.0), Z0, x0 + 0.5, wy(s, 0.4), Z0 + 0.4, 0.002)
                        CY(P["desk"], x0 + 0.25, wy(s, 0.2), Z0 + 0.19, Z0 + 0.205, 0.11, None, 48, 0.004); CY(P["metal"], x0 + 0.25, wy(s, 0.2), Z0, Z0 + 0.19, 0.012, None, 16)
                        for a in range(4): CY(P["sofa"], x0 + 0.25 + 0.15 * math.cos(a * 1.57 + 0.78), wy(s, 0.2) + 0.15 * math.sin(a * 1.57 + 0.78), Z0, Z0 + 0.1, 0.035, None, 24, 0.01)
                    plant(P, 0.3, wy(s, 0.15), 0.32, kind=2)
                else:
                    for k in range(4): plant(P, -1.0 + k * 0.32, wy(s, 0.1), 0.34, kind=k % 3)
                    BX(P["leaf"], -1.05, wy(s, 0.0), Z0, 0.45, wy(s, 0.02), Z0 + 0.42, 0.004)   # moss wall
                    for k in range(14): SP(P["leaf2"], -1.0 + k * 0.105, wy(s, 0.02), Z0 + 0.1 + 0.25 * ((k * 7) % 5) / 5, 0.035, 1, 0.4, 1, 20, 10)
                    BX(P["sofa"], -0.6, wy(s, 0.25), Z0, -0.1, wy(s, 0.33), Z0 + 0.09, 0.03, 3)
            rug(P, "carpet", -1.08, -0.62, 0.52, 0.62)
    elif hid == "hayaku":      # the robot lab: clean lab (0), assembly bay (1), holo theatre (2)
        P.update(desk=M_("hdesk%d" % v, "#f7f9fc", 0.25), cab=M_("hcab%d" % v, ["#dfe7ef", "#e9eef4", "#d6e2ee"][v], 0.35), holo=M_("hholo%d" % v, "#6fd6ff", 0.1, 0, ["#6fd6ff", "#9b8cff", "#5affc8"][v]),
                 accent=M_("hacc%d" % v, ["#4aa8ff", "#ff8a4a", "#8a6cff"][v], 0.3, 0.2), white=M_("hwhite", "#f4f6fa", 0.2), tile=M_("htile%d" % v, "#e3e9f0", 0.3))
        f = ["#eef2f6", "#e4e9ee", "#dde6f0"][v]; D = desk_lab
        def decor():
            for s in SIDES:
                if v == 0:
                    for k in range(3): CY(P["white"], -0.85 + k * 0.4, wy(s, 0.15), Z0, Z0 + 0.32, 0.09, None, 56, 0.02); CY(P["holo"], -0.85 + k * 0.4, wy(s, 0.15), Z0 + 0.12, Z0 + 0.28, 0.07, None, 56)
                    plant(P, 0.35, wy(s, 0.12), 0.28, kind=0)
                elif v == 1:   # robot frames on stands being built
                    for k in range(3):
                        x = -0.85 + k * 0.42; CY(P["metal"], x, wy(s, 0.18), Z0, Z0 + 0.02, 0.1, None, 48, 0.006); CY(P["metal"], x, wy(s, 0.18), Z0, Z0 + 0.3, 0.008, None, 12)
                        SP(P["white"], x, wy(s, 0.18), Z0 + 0.22, 0.07, 1, 1, 1.4); SP(P["mon"], x + 0.0, wy(s, 0.18) - s * 0.05, Z0 + 0.3, 0.035, 1, 0.6, 0.6)
                    crate(P, 0.35, wy(s, 0.14), 0.07, "cab")
                else:          # holo theatre: a big ring and seats
                    TO(P["holo"], -0.4, wy(s, 0.2), Z0 + 0.25, 0.22, 0.012, 64, 12, "y"); CY(P["white"], -0.4, wy(s, 0.2), Z0, Z0 + 0.05, 0.12, None, 56, 0.015)
                    for k in range(4): CY(P["accent"], -0.95 + k * 0.08 if k < 2 else 0.05 + (k - 2) * 0.1, wy(s, 0.25), Z0, Z0 + 0.07, 0.035, None, 32, 0.01)
    elif hid == "choinao":     # the temple hall: scribe hall (0), scroll library (1), lantern court (2)
        P.update(desk=M_("tdesk%d" % v, ["#8e2a22", "#2b1d14", "#7a2a1e"][v], 0.35), leg=M_("tleg", "#1e1410", 0.4), gold=M_("tgold", "#d8a93a", 0.3, 0.9), paper=M_("tpaper", "#f3e8cf", 0.8),
                 ink=M_("tink", "#151515", 0.3), wood=M_("twood", "#6b4528", 0.6), bronze=M_("tbronze", "#8a6a3a", 0.4, 0.8), cushion=M_("tcush%d" % v, ["#c2a14a", "#8e2a22", "#4b6b3a"][v], 0.9),
                 lantern=M_("tlantern", "#e8492e", 0.6, 0, "#ff7a3a"), tatami=M_("ttatami", "#c9b77d", 0.9), red=M_("tred", "#a52a1e", 0.4))
        f = ["#cdb98a", "#a88058", "#c4a874"][v]; D = desk_low
        def decor():
            for s in SIDES:
                if v == 0:
                    for k in range(4): x = -0.95 + k * 0.45; CY(P["red"], x, wy(s, 0.05), Z0, Z0 + 0.45, 0.025, None, 32, 0.004); CY(P["stone"] if "stone" in P else P["leg"], x, wy(s, 0.05), Z0, Z0 + 0.03, 0.04, None, 32, 0.006)
                    frame(P, -0.5, s, 0.25, 0.22, Z0 + 0.12, "wood", "paper")
                    BX(P["ink"], -0.6, wy(s, 0.008), Z0 + 0.2, -0.4, wy(s, 0.009), Z0 + 0.28, 0, 1)
                elif v == 1:
                    shelf(P, -1.05, -0.35, s, 0.0, 0.12, 0.4, 4, "wood", ("book", "box"), 3 + s)
                    for k in range(8): CY(P["paper"], -0.25 + k * 0.08, wy(s, 0.08), Z0, Z0 + 0.012, 0.012, None, 16, axis="x") if False else CY(P["paper"], -0.25 + k * 0.08, wy(s, 0.08), Z0, Z0 + 0.15, 0.012, None, 20)
                else:
                    for k in range(5): x = -1.0 + k * 0.35; CY(P["wood"], x, wy(s, 0.1), Z0, Z0 + 0.3, 0.008, None, 12); SP(P["lantern"], x, wy(s, 0.1), Z0 + 0.34, 0.045, 1, 1, 1.25, 32, 16); CY(P["gold"], x, wy(s, 0.1), Z0 + 0.39, Z0 + 0.4, 0.02, None, 24)
                    plant(P, 0.35, wy(s, 0.15), 0.3, "bronze", kind=2)
            if v != 1: rug(P, "tatami", -1.08, -0.62, 0.52, 0.62)
    elif hid == "phetho":      # the wasteland keep: war room (0), scrap yard (1), camp (2)
        P.update(plank=M_("pplank%d" % v, ["#6e5236", "#5a4632", "#7a5c3a"][v], 0.9), barrel=M_("pbarrel", "#8a3b22", 0.6, 0.5), map=M_("pmap", "#d7c49a", 0.9), flame=M_("pflame", "#ffb040", 0.5, 0, "#ff8a20"),
                 radio=M_("pradio", "#4f5a3a", 0.6, 0.3), crate=M_("pcrate", "#7a5a34", 0.85), stone=M_("pstone", "#8a8178", 0.95), rust=M_("prust", "#9a5a2e", 0.7, 0.6),
                 tarp=M_("ptarp%d" % v, ["#7a6a3a", "#5d6b4a", "#8a4a32"][v], 0.95))
        f = ["#7d7268", "#8a7a66", "#6f665c"][v]; D = desk_scrap
        def decor():
            for s in SIDES:
                if v == 0:
                    BX(P["plank"], -0.9, wy(s, 0.15), Z0 + 0.15, -0.3, wy(s, 0.42), Z0 + 0.17, 0.004); BX(P["map"], -0.85, wy(s, 0.18), Z0 + 0.17, -0.35, wy(s, 0.39), Z0 + 0.172, 0, 1)
                    for u in (-0.85, -0.35): barrel(P, u, wy(s, 0.28), 0.15, 0.04)
                    for k in range(3): crate(P, 0.0 + k * 0.17, wy(s, 0.1), 0.07, rot=0.2 * k)
                elif v == 1:
                    for k in range(6): BX(P["rust"], -1.0 + k * 0.12, wy(s, 0.05 + 0.04 * (k % 2)), Z0, -0.92 + k * 0.12, wy(s, 0.15 + 0.03 * (k % 3)), Z0 + 0.08 + 0.05 * (k % 3), 0.006, 2, RZ(0.3 * k))
                    for k in range(4): barrel(P, -0.2 + k * 0.13, wy(s, 0.1), 0.16, 0.05)
                    TO(P["dark"], 0.35, wy(s, 0.2), Z0 + 0.06, 0.06, 0.025, 40, 12, "x")   # a tyre
                else:
                    CY(P["stone"], -0.5, wy(s, 0.22), Z0, Z0 + 0.03, 0.12, None, 40, 0.01); SP(P["flame"], -0.5, wy(s, 0.22), Z0 + 0.07, 0.05, 1, 1, 1.6)
                    BX(P["tarp"], -1.05, wy(s, 0.0), Z0 + 0.3, -0.05, wy(s, 0.3), Z0 + 0.32, 0.005, 1, RX(s * 0.25))
                    for k in range(2): CY(P["plank"], -1.0 + k * 0.95, wy(s, 0.28), Z0, Z0 + 0.36, 0.01, None, 12)
                    crate(P, 0.3, wy(s, 0.12), 0.08)
    elif hid == "doantau":     # the railway hall: ticket hall (0), waiting room (1), freight office (2)
        P.update(wood=M_("dwood", "#6a4127", 0.5), wood2=M_("dwood2", "#7d4e30", 0.5), desk=M_("ddesk%d" % v, ["#2f5d46", "#5a2a22", "#3a3f5a"][v], 0.4), brass=M_("dbrass", "#c8a24a", 0.3, 0.9),
                 paper=M_("dpaper", "#efe5cf", 0.8), rail=M_("drail", "#7a7f86", 0.3, 0.9), sleeper=M_("dsleeper", "#4a3220", 0.9), bench=M_("dbench", "#5e3a22", 0.6),
                 trunk_=M_("dtrunk%d" % v, ["#7a3a2a", "#3a5a7a", "#6a5a2a"][v], 0.7), clock=M_("dclock", "#f5f1e6", 0.5))
        f = ["#b08a62", "#9b7b5a", "#a69072"][v]; D = desk_counter
        def decor():
            for s in SIDES:
                if v == 1 or s < 0:  # benches
                    for k in range(2):
                        x0 = -1.0 + k * 0.6; BX(P["bench"], x0, wy(s, 0.1), Z0 + 0.1, x0 + 0.5, wy(s, 0.22), Z0 + 0.115, 0.005)
                        BX(P["bench"], x0, wy(s, 0.08), Z0 + 0.115, x0 + 0.5, wy(s, 0.1), Z0 + 0.22, 0.005)
                        for u in (0.04, 0.46): BX(P["dark"], x0 + u - 0.01, wy(s, 0.1), Z0, x0 + u + 0.01, wy(s, 0.22), Z0 + 0.1, 0.003)
                if v == 2 or s > 0:  # trunks and a luggage cart
                    for k in range(3): BX(P["trunk_"], -0.95 + k * 0.2, wy(s, 0.25), Z0 + 0.04 * (k % 2), -0.8 + k * 0.2, wy(s, 0.36), Z0 + 0.1 + 0.04 * (k % 2), 0.008, 2)
                    BX(P["metal"], -0.1, wy(s, 0.1), Z0 + 0.04, 0.4, wy(s, 0.3), Z0 + 0.055, 0.004)
                    for u in (-0.05, 0.35): CY(P["dark"], u, wy(s, 0.1), Z0 + 0.03, Z0 + 0.03, 0.03, None, 24, axis="y") if False else TO(P["dark"], u, wy(s, 0.1), Z0 + 0.03, 0.025, 0.008, 24, 8, "y")
                    for k in range(2): BX(P["trunk_"], -0.05 + k * 0.2, wy(s, 0.13), Z0 + 0.055, 0.12 + k * 0.2, wy(s, 0.28), Z0 + 0.15, 0.008, 2)
                CY(P["clock"], 0.3 if v == 0 else -0.5, wy(s, 0.012), Z0 + 0.32, Z0 + 0.32, 0.07, None, 48, axis="y") if False else None
                CY(P["brass"], 0.3, wy(s, 0.007), Z0, Z0 + 0.27, 0.008, None, 16); CY(P["clock"], 0.3, Z0 + 0.34, wy(s, 0.0), wy(s, 0.014), 0.07, None, 48, axis="y", smooth=False)   # the clock face
                for hh in (0.0, 1.0): BX(P["dark"], 0.298, wy(s, 0.015), Z0 + 0.34, 0.302, wy(s, 0.017), Z0 + 0.34 + 0.05 - 0.015 * hh, 0, 1, RX(0) @ Matrix.Rotation(hh * 2.0, 4, "Y"))
                TO(P["brass"], 0.3, wy(s, 0.01), Z0 + 0.34, 0.072, 0.006, 48, 8, "y")
            for k in range(13): BX(P["sleeper"], -1.0 + k * 0.125, -0.07, Z0, -0.96 + k * 0.125, 0.07, Z0 + 0.004, 0.002, 1) if v == 2 else None
    elif hid == "toangtown":   # the fortified warehouse: armoury (0), workshop (1), bunker (2)
        P.update(plate=M_("wplate", "#8a8f94", 0.35, 0.8), ammo=M_("wammo", "#4f5a32", 0.6, 0.3), wood=M_("wwood", "#6a4a2a", 0.7), crate=M_("wcrate%d" % v, ["#5d6a3a", "#6a5a3a", "#4a5240"][v], 0.8),
                 sand=M_("wsand", "#b9a57a", 0.95), conc=M_("wconc", "#8d8d88", 0.95), hazard=M_("whaz", "#e6b422", 0.5), red=M_("wred", "#c8331e", 0.5, 0, "#ff3a2a"))
        f = ["#7c7c78", "#86827a", "#6e706c"][v]; D = desk_bench
        def decor():
            for s in SIDES:
                if v == 0:   # gun racks
                    for k in range(2):
                        x0 = -1.0 + k * 0.6; BX(P["wood"], x0, wy(s, 0.0), Z0, x0 + 0.5, wy(s, 0.1), Z0 + 0.05, 0.004); BX(P["wood"], x0, wy(s, 0.0), Z0 + 0.3, x0 + 0.5, wy(s, 0.05), Z0 + 0.33, 0.004)
                        for j in range(6): BX(P["dark"], x0 + 0.04 + j * 0.08, wy(s, 0.03), Z0 + 0.05, x0 + 0.06 + j * 0.08, wy(s, 0.05), Z0 + 0.36, 0.004)
                    for k in range(3): crate(P, 0.15 + k * 0.13 if k < 2 else 0.2, wy(s, 0.12), 0.055, rot=0.1 * k)
                elif v == 1:   # shelving
                    shelf(P, -1.05, -0.3, s, 0.0, 0.16, 0.42, 3, "plate", ("box", "jar", "box"), 7 + s)
                    barrel(P, 0.0, wy(s, 0.1), 0.17, 0.05, "ammo"); barrel(P, 0.13, wy(s, 0.1), 0.17, 0.05, "hazard")
                    BX(P["hazard"], 0.25, wy(s, 0.02), Z0, 0.5, wy(s, 0.3), Z0 + 0.003, 0.001, 1)
                else:   # sandbags and a radio post
                    for r in range(3):
                        for k in range(7 - r): CY(P["sand"], -1.0 + k * 0.13 + r * 0.065, wy(s, 0.15), Z0 + 0.03 + r * 0.05, Z0 + 0.03 + r * 0.05, 0.06, None, 24, axis="x") if False else SP(P["sand"], -1.0 + k * 0.13 + r * 0.065, wy(s, 0.15), Z0 + 0.03 + r * 0.05, 0.065, 1, 0.55, 0.4, 24, 12)
                    BX(P["ammo"], 0.1, wy(s, 0.05), Z0, 0.3, wy(s, 0.2), Z0 + 0.15, 0.006); CY(P["metal"], 0.25, wy(s, 0.1), Z0 + 0.15, Z0 + 0.42, 0.003, None, 8); SP(P["red"], 0.25, wy(s, 0.1), Z0 + 0.42, 0.01)
            for k in range(4): BX(P["hazard"], -1.08 + k * 0.4, -0.66 if True else 0, Z0, -0.9 + k * 0.4, -0.62, Z0 + 0.003, 0.001, 1)
    elif hid == "falling":     # the arcade: classic floor (0), prize corner (1), neon lounge (2)
        P.update(cab1=M_("acab1%d" % v, ["#e83e8c", "#2f7de1", "#7a3cff"][v], 0.35), cab2=M_("acab2%d" % v, ["#2fc4e8", "#ffb020", "#ff4f7a"][v], 0.35), cab3=M_("acab3%d" % v, ["#ffd23a", "#3ad17a", "#2fe8d0"][v], 0.35),
                 neon=M_("aneon%d" % v, "#ff5ad0", 0.2, 0, ["#ff5ad0", "#5affea", "#ffe05a"][v]), btnr=M_("abtnr", "#ff3a3a", 0.3), btny=M_("abtny", "#ffd23a", 0.3), btnb=M_("abtnb", "#3a8aff", 0.3),
                 stool=M_("astool", "#e8e8f0", 0.3, 0.5), tA=M_("atA", "#ff5a7a", 0.4), tB=M_("atB", "#5ac8ff", 0.4), tC=M_("atC", "#ffd05a", 0.4), tD=M_("atD", "#7aff7a", 0.4), floorD=M_("afd%d" % v, ["#2a1f3d", "#1f2a3d", "#3d1f2f"][v], 0.6))
        f = ["#3a2f55", "#2f3a55", "#4a2f45"][v]; D = desk_arcade
        def decor():
            for s in SIDES:
                for k in range(12):   # block wall: falling blocks stacked
                    c = ["tA", "tB", "tC", "tD"][(k * 3 + (s > 0)) % 4]; x = -1.02 + (k % 6) * 0.07 + (0 if k < 6 else 0.035)
                    BX(P[c], x, wy(s, 0.0), Z0 + (k // 6) * 0.07, x + 0.065, wy(s, 0.06), Z0 + 0.065 + (k // 6) * 0.07, 0.008, 2) if v != 1 else None
                if v == 1:   # claw machines
                    for k in range(2):
                        x0 = -1.0 + k * 0.35; BX(P["cab2"], x0, wy(s, 0.02), Z0, x0 + 0.28, wy(s, 0.3), Z0 + 0.12, 0.01, 2); BX(P["glass"], x0 + 0.01, wy(s, 0.03), Z0 + 0.12, x0 + 0.27, wy(s, 0.29), Z0 + 0.36, 0.003)
                        BX(P["cab2"], x0, wy(s, 0.02), Z0 + 0.36, x0 + 0.28, wy(s, 0.3), Z0 + 0.4, 0.01, 2)
                        for j in range(5): SP(P[["tA", "tB", "tC", "tD", "tA"][j]], x0 + 0.05 + j * 0.045, wy(s, 0.16), Z0 + 0.14, 0.025, 1, 1, 1, 20, 10)
                else:
                    for k in range(5): c = ["tA", "tB", "tC", "tD", "tB"][k]; BX(P[c], -0.95 + k * 0.08, wy(s, 0.15), Z0, -0.88 + k * 0.08, wy(s, 0.22), Z0 + 0.07 * (1 + k % 2), 0.01, 2)
                if v == 2:
                    BX(P["neon"], -1.05, wy(s, 0.0), Z0 + 0.42, 0.45, wy(s, 0.01), Z0 + 0.43, 0.003)
                    for u in (-1.04, 0.44): BX(P["dark"], u - 0.006, wy(s, 0.0), Z0, u + 0.006, wy(s, 0.01), Z0 + 0.42, 0.002)
                    CY(P["cab1"], 0.25, wy(s, 0.2), Z0, Z0 + 0.06, 0.13, None, 56, 0.02)
                else: BX(P["cab3"], 0.1, wy(s, 0.02), Z0, 0.45, wy(s, 0.15), Z0 + 0.28, 0.012, 3); BX(P["screen"], 0.12, wy(s, 0.15), Z0 + 0.15, 0.43, wy(s, 0.152), Z0 + 0.26, 0, 1)
            for i in range(10):    # checker floor
                for j in range(8):
                    if (i + j) % 2: BX(P["floorD"], -1.08 + i * 0.16, -0.62 + j * 0.155, Z0, -0.92 + i * 0.16, -0.465 + j * 0.155, Z0 + 0.003, 0, 1)
    elif hid == "kpi":         # the counting house: banking hall (0), ledger room (1), vault office (2)
        P.update(desk=M_("kdesk%d" % v, ["#5a2a1a", "#3a2418", "#4a2a20"][v], 0.35), wood=M_("kwood", "#4a2a1a", 0.5), wood2=M_("kwood2", "#6a3a22", 0.4), gold=M_("kgold", "#e0b44a", 0.25, 1.0),
                 brass=M_("kbrass", "#c8a24a", 0.3, 0.9), leather=M_("kleather", "#2e4a32", 0.6), greenglass=M_("kgreen", "#2f8a4a", 0.2, 0, "#7aff9a"), ledger=M_("kledger", "#6a1e1e", 0.6),
                 paper=M_("kpaper", "#f3ecd8", 0.8), marble=M_("kmarble", "#ece6dc", 0.15), steel=M_("ksteel", "#9aa2aa", 0.25, 0.9), rugk=M_("krug%d" % v, ["#7a1e2a", "#1e3a6a", "#2a5a3a"][v], 1.0))
        f = ["#e6e0d4", "#d9cdb6", "#cfd2d4"][v]; D = desk_banker
        def decor():
            for s in SIDES:
                if v == 2 and s > 0:   # the vault door
                    CY(P["steel"], -0.5, wy(s, 0.03), Z0 + 0.22, Z0 + 0.22, 0.2, None, 64, axis="y") if False else None
                    BX(P["marble"], -0.76, wy(s, 0.0), Z0, -0.24, wy(s, 0.025), Z0 + 0.46, 0.006)   # the vault wall it sits in
                    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=64, radius1=0.21, radius2=0.21, depth=0.05); _bev(bm, 0.01, 2)
                    _obj(bm, P["steel"], True, Matrix.Translation((-0.5, wy(s, 0.03), Z0 + 0.22)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
                    for a in range(6): BX(P["gold"], -0.5 - 0.004, wy(s, 0.06), Z0 + 0.22, -0.5 + 0.004, wy(s, 0.065), Z0 + 0.32, 0.002, 1, RZ(0) @ Matrix.Rotation(a * math.pi / 3, 4, "Y"))
                    TO(P["gold"], -0.5, wy(s, 0.06), Z0 + 0.22, 0.04, 0.008, 40, 10, "y")
                elif v == 1:
                    shelf(P, -1.05, -0.2, s, 0.0, 0.12, 0.42, 5, "wood", ("book", "book", "box"), 11 + s)
                else:
                    for k in range(4): x = -0.95 + k * 0.4; CY(P["marble"], x, wy(s, 0.06), Z0, Z0 + 0.45, 0.035, None, 40, 0.004); CY(P["marble"], x, wy(s, 0.06), Z0, Z0 + 0.03, 0.05, None, 40, 0.006); CY(P["marble"], x, wy(s, 0.06), Z0 + 0.42, Z0 + 0.45, 0.05, None, 40, 0.006)
                    frame(P, -0.55, s, 0.15, 0.18, Z0 + 0.15, "gold", "art")
                plant(P, 0.35, wy(s, 0.14), 0.3, "brass", kind=1)
            rug(P, "rugk", -1.0, -0.62, 0.45, 0.62); TO(P["gold"], -0.27, 0, Z0 + 0.005, 0.25, 0.006, 64, 6, sz=0.4)
    else:                      # ivss, the control tower cab: tower ops (0), radar room (1), night watch (2)
        P.update(console=M_("ccons%d" % v, ["#3a4452", "#2f3a46", "#22282f"][v], 0.4, 0.3), scope=M_("cscope%d" % v, "#2aff8a", 0.2, 0, ["#2aff8a", "#3ad1ff", "#ffb03a"][v]), btng=M_("cbtng", "#2aff6a", 0.3, 0, "#2aff6a"),
                 btny=M_("cbtny", "#ffd23a", 0.3, 0, "#ffd23a"), btnr=M_("cbtnr", "#ff3a3a", 0.3, 0, "#ff3a3a"), chair=M_("cchair", "#2a3038", 0.6), orange=M_("corange", "#ff7a1a", 0.4), board=M_("cboard", "#1a1f24", 0.5))
        f = ["#4a525c", "#3e4650", "#2e343b"][v]; D = desk_console
        def decor():
            for s in SIDES:
                if v == 0:   # tower ops: flight strip boards along the back
                    for k in range(4):
                        x = -0.9 + k * 0.3; BX(P["board"], x, wy(s, 0.15), Z0, x + 0.25, wy(s, 0.2), Z0 + 0.3, 0.006)
                        for j in range(5): BX(P[["orange", "btny", "btng", "metal", "orange"][(j + k) % 5]], x + 0.02, wy(s, 0.148), Z0 + 0.05 + j * 0.045, x + 0.23, wy(s, 0.146), Z0 + 0.08 + j * 0.045, 0, 1)
                elif v == 1:   # radar room: a big dish on its mast, a round plot table
                    x = -0.55; CY(P["console"], x, wy(s, 0.25), Z0, Z0 + 0.05, 0.12, 0.1, 48, 0.01); CY(P["metal"], x, wy(s, 0.25), Z0 + 0.05, Z0 + 0.3, 0.015, None, 24)
                    SP(P["metal"], x, wy(s, 0.25), Z0 + 0.38, 0.17, 1, 1, 0.35, 64, 24); CY(P["metal"], x, wy(s, 0.25), Z0 + 0.38, Z0 + 0.48, 0.006, None, 12); SP(P["btnr"], x, wy(s, 0.25), Z0 + 0.49, 0.012)
                    CY(P["console"], 0.15, wy(s, 0.25), Z0, Z0 + 0.17, 0.16, None, 64, 0.01); CY(P["scope"], 0.15, wy(s, 0.25), Z0 + 0.17, Z0 + 0.176, 0.14, None, 64)
                    for r_ in (0.05, 0.1): TO(P["btng"], 0.15, wy(s, 0.25), Z0 + 0.178, r_, 0.002, 48, 6)
                    BX(P["btng"], 0.15, wy(s, 0.25) - 0.002, Z0 + 0.177, 0.29, wy(s, 0.25) + 0.002, Z0 + 0.18, 0, 1, RZ(0.6))
                else:          # night watch: a glowing airfield map table, telescopes on stands
                    BX(P["console"], -0.95, wy(s, 0.12), Z0, -0.25, wy(s, 0.38), Z0 + 0.17, 0.01, 2); BX(P["scope"], -0.93, wy(s, 0.14), Z0 + 0.17, -0.27, wy(s, 0.36), Z0 + 0.174, 0.002, 1)
                    for k in range(2): BX(P["board"], -0.88 + k * 0.08, wy(s, 0.2), Z0 + 0.174, -0.4 + k * 0.08, wy(s, 0.22), Z0 + 0.177, 0, 1, RZ(0.25 - 0.5 * k))   # runways
                    for k in range(2):
                        x = 0.05 + k * 0.3
                        for a_ in range(3): BX(P["metal"], x - 0.003, wy(s, 0.2) - 0.003, Z0, x + 0.003, wy(s, 0.2) + 0.003, Z0 + 0.25, 0.001, 1, RZ(a_ * 2.09) @ RX(0.2))
                        CY(P["dark"], x, Z0 + 0.27, wy(s, 0.14), wy(s, 0.3), 0.025, 0.018, 32, 0.003, axis="y")
    return P, f, D, decor

exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "themed.py"), encoding="utf-8").read())

# ---------- the room plan (the owner, 2026-12-19: "the inferior design is not too good in view arrangement" / "remove the
# route line so avatar can move freely but with some path to the work station or roaming free or notify the request") ----------
# Worker spots (x, y, facing): three desk pairs face each other across the middle (faces turn to the camera side), a
# lounge in the open corner by the low walls (rest), a request board in the near corner (notify). No dock line, no route.
DESKS = [(x, s * 0.42, (-math.pi / 2 if s > 0 else math.pi / 2)) for x in (-0.8, -0.25, 0.3) for s in (-1, 1)]
LOUNGE_C = (0.8, 0.3)
REST = [(LOUNGE_C[0] + 0.24 * math.cos(a), LOUNGE_C[1] + 0.24 * math.sin(a), a + math.pi) for a in [math.radians(d) for d in (90, 150, 210, 270, 330)]]
ASK = (0.72, -0.5, -math.pi / 4)      # the worker stands here, facing the board in the near corner
BOARD = (0.9, -0.68)
SPOTS = DESKS + REST + [ASK]

def place_desk(D, P, v, x, y, rz):
    """build a theme desk at the old row spot (dx 0, side +1), then carry it so its worker spot is (x, y) facing rz"""
    n0 = len(PARTS); D(P, 0.0, 1, v)
    M = Matrix.Translation((x, y, 0)) @ RZ(rz - math.pi / 2) @ Matrix.Translation((0, -SEAT, 0))
    for o in PARTS[n0:]: o.data.transform(M)      # only this desk's new parts

def lounge(P, hid, v):
    """rest corner: a round rug, a low round table, five poufs round it (each worker's rest seat), in the theme's colours"""
    soft = P.get("sofa") or P.get("cushion") or P.get("bench") or M_(f"pouf{hid}{v}", "#8c6a4a", 0.8)
    top = P.get("desk") or P["dark"]
    cx, cy = LOUNGE_C
    CY(P.get("carpet") or M_(f"lrug{hid}{v}", "#c9b79a", 1.0), cx, cy, Z0, Z0 + 0.004, 0.34, None, 72, smooth=False)
    CY(P["metal"], cx, cy, Z0, Z0 + 0.09, 0.015, None, 24); CY(top, cx, cy, Z0 + 0.09, Z0 + 0.105, 0.1, None, 64, 0.004)
    for (x, y, _) in REST: CY(soft, x, y, Z0, Z0 + 0.045, 0.045, None, 40, 0.012)

def ask_board(P, hid, v):
    """the request board: a standing board with a bell lamp on top; a worker comes here when a run waits for the owner"""
    x, y = BOARD; r = RZ(math.radians(-45 + 90))
    BX(P["metal"], x - 0.006, y - 0.006, Z0, x + 0.006, y + 0.006, Z0 + 0.3, 0.002, 1)
    BX(P["dark"], x - 0.12, y - 0.01, Z0 + 0.16, x + 0.12, y + 0.01, Z0 + 0.32, 0.004, 2, r)
    BX(P.get("paper") or M_(f"apaper{hid}{v}", "#efe5cf", 0.8), x - 0.1, y - 0.013, Z0 + 0.18, x + 0.1, y - 0.011, Z0 + 0.3, 0, 1, r)
    SP(M_(f"abell{hid}{v}", "#ffb02e", 0.3, 0, "#ffb02e"), x, y, Z0 + 0.34, 0.018, 1, 1, 1, 24, 12)

NAV_X0, NAV_C, NAV_N = -1.2, 0.04, 60
def nav_of(objs, hid, SPOTS, rad=0.05):
    """walk map: 0.04 cells over the room; a cell is shut by anything standing on the floor (taller than 3 cm, lower
    than the walls' top), grown by the worker's radius, and by the room's own edge (square or round)"""
    g = [[0] * NAV_N for _ in range(NAV_N)]; lim = IN - 0.05; rnd_ = TOP[hid][3]
    for j in range(NAV_N):
        for i in range(NAV_N):
            x = NAV_X0 + (i + 0.5) * NAV_C; y = NAV_X0 + (j + 0.5) * NAV_C
            if (math.hypot(x, y) > lim) if rnd_ else (abs(x) > lim or abs(y) > lim): g[j][i] = 1
    for o in objs:
        vs = [o.matrix_world @ vv.co for vv in o.data.vertices]
        if not vs: continue
        z0 = min(q.z for q in vs); z1 = max(q.z for q in vs)
        if z1 < Z0 + 0.03 or z0 > Z0 + 0.47: continue      # rugs, cushions, plates; only what hangs over a worker's head (0.46) is passable
        bx0 = min(q.x for q in vs); bx1 = max(q.x for q in vs); by0 = min(q.y for q in vs); by1 = max(q.y for q in vs)
        if bx1 - bx0 < 0.2 and by1 - by0 < 0.2 and any(bx0 - 0.08 <= p[0] <= bx1 + 0.08 and by0 - 0.08 <= p[1] <= by1 + 0.08 for p in SPOTS): continue  # the worker's own seat (its legs and back too)
        x0 = min(q.x for q in vs) - rad; x1 = max(q.x for q in vs) + rad; y0 = min(q.y for q in vs) - rad; y1 = max(q.y for q in vs) + rad
        for j in range(max(0, int((y0 - NAV_X0) / NAV_C)), min(NAV_N, int((y1 - NAV_X0) / NAV_C) + 1)):
            for i in range(max(0, int((x0 - NAV_X0) / NAV_C)), min(NAV_N, int((x1 - NAV_X0) / NAV_C) + 1)): g[j][i] = 1
    cell = lambda x, y: (int((x - NAV_X0) / NAV_C), int((y - NAV_X0) / NAV_C))
    shut = [p for p in SPOTS if g[cell(p[0], p[1])[1]][cell(p[0], p[1])[0]]]
    # the main floor: the largest open area; a spot joins it, never a pocket cut off by furniture
    comp = {}; best = None
    for j0 in range(NAV_N):
        for i0 in range(NAV_N):
            if g[j0][i0] or (i0, j0) in comp: continue
            k0 = len(set(comp.values())); st = [(i0, j0)]; comp[(i0, j0)] = k0; n0 = 0
            while st:
                i, j = st.pop(); n0 += 1
                for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    c2 = (i + di, j + dj)
                    if 0 <= c2[0] < NAV_N and 0 <= c2[1] < NAV_N and not g[c2[1]][c2[0]] and c2 not in comp: comp[c2] = k0; st.append(c2)
            if best is None or n0 > best[1]: best = (k0, n0)
    main = {c for c, k in comp.items() if k == best[0]}
    for p in SPOTS:   # the spot stays open, with the shortest way in from the main floor (any side)
        si, sj = cell(p[0], p[1]); prev = {(si, sj): None}; q = [(si, sj)]; hit = None
        while q and hit is None:
            nq = []
            for (i, j) in q:
                for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    c2 = (i + di, j + dj)
                    if c2 in prev or not (0 <= c2[0] < NAV_N and 0 <= c2[1] < NAV_N): continue
                    prev[c2] = (i, j)
                    if c2 in main: hit = c2; break
                    nq.append(c2)
                if hit: break
            q = nq if len(prev) < 1600 else []
        k = hit
        while k is not None: g[k[1]][k[0]] = 0; k = prev[k]
    return {"x0": NAV_X0, "c": NAV_C, "n": NAV_N, "g": "".join("".join(map(str, r)) for r in g)}, len(shut)

def spots_of(hid):
    """worker spots of a house's room: its own plan's (themed.py PLANS) or the shared plan"""
    if hid in PLANS: sp = PLANS[hid][1]; return sp["desks"], sp["rest"], sp["ask"]
    return [list(d) for d in DESKS], [list(r) for r in REST], list(ASK)

def build_room(hid, v):
    P, fcol, D, decor = theme(hid, v)
    if hid in PLANS: PLANS[hid][0](P, v); return take(), P, fcol    # its own plan (the owner, 2026-12-19: "Own plan per theme")
    for (x, y, rz) in DESKS: place_desk(D, P, v, x, y, rz)
    decor(); lounge(P, hid, v); ask_board(P, hid, v)
    return take(), P, fcol

def plate(hid, v, fcol, P):
    """the floor in the house's place and shape (not scaled), its colour from the theme; the dock corner in the theme"""
    zf = max(TOP[hid][0], LOTZ); cx, cy = TOP[hid][2][2:]; k = scale_of(hid); hx, hy = TOP[hid][2][0] - T, TOP[hid][2][1] - T
    fm = M_(f"floor{hid}{v}", fcol, 0.6 if hid != "kpi" else 0.15); dm = P.get("dockzone") or M_(f"dz{hid}{v}", "#a9d48a", 0.9)
    if TOP[hid][3]:
        CY(fm, cx, cy, zf, zf + PT, hx, None, 72, smooth=False)
    else:
        BX(fm, cx - hx, cy - hy, zf, cx + hx, cy + hy, zf + PT, 0.004, 1)
    return take()

# ---------- the workers: one family per house style, one robot per role ----------
FAM = {  # shell, trim, extra; Wall-E film style: rounded shells, black visors, glowing eyes
    "core": ("#f3f5f8", "#22355a", "#c9ced4"), "hayaku": ("#f7f9fc", "#bfd8ff", "#d6dde6"), "choinao": ("#f1e6d0", "#a52a1e", "#d8a93a"),
    "phetho": ("#c9922e", "#4a3b2a", "#7a7f86"), "doantau": ("#2f5d46", "#c8a24a", "#1e2a24"), "toangtown": ("#5f6b3f", "#2e3326", "#a8a08a"),
    "falling": ("#ffffff", "#ff5a7a", "#5ac8ff"), "kpi": ("#22304f", "#e0b44a", "#f0ece4"), "ivss": ("#f4f6f8", "#ff7a1a", "#3a4452")}
CANDY = {"PO": "#b48cff", "Leader": "#ff7a5a", "Dev": "#5ac8ff", "DBA": "#ffd05a", "QA": "#5ae0a0"}
def robot_fam(hid, role):
    sh, tr, ex = FAM[hid]
    if hid == "falling": sh = CANDY[role]
    W = M_(f"rb{hid}{role}", sh, 0.15 if hid in ("hayaku", "core", "falling", "ivss") else 0.45, 0.0 if hid not in ("phetho", "toangtown") else 0.35)
    Tm = M_(f"rt{hid}", tr, 0.35, 0.6 if hid in ("choinao", "doantau", "kpi") else 0.1); X = M_(f"rx{hid}", ex, 0.35, 0.6)
    Vz = M_("rvisor", "#0b0f18", 0.08); Ey = M_("reye", "#ffffff", 0.2, 0, "#ffffff"); Tr = M_("rtread", "#3a3f46", 0.6)
    eyes = []
    def visor(z, r, fx, sx=1.05):
        # the face: a black visor that comes out of the head's front (its front at 1.06 r, the head's at 1.0 to 1.1 r),
        # two glowing eyes on it (the old visor sat inside the head, so no face showed)
        vx = r * (0.66 + 1.4 * (sx - 1.05)); SP(Vz, vx, 0, z, r * 0.75, 0.55, 1, 0.62, 48, 24)
        for s in (-1, 1):
            SP(Ey, vx + r * 0.37, s * r * 0.3, z + r * 0.02, r * 0.17, 0.35, 1, 0.7, 24, 12); eyes.append(PARTS.pop())
    def arms(z, r, w, l=0.07):   # EVE fins: long smooth ovals at the sides
        for s in (-1, 1): SP(W, 0, s * (r + w), z - l * 0.4, w, 0.9, 1, l / w, 32, 16)
    if role == "PO":   # floater
        SP(W, 0, 0, 0.13, 0.055, 1, 1, 1.35); SP(W, 0, 0, 0.23, 0.05, 1.05, 1.05, 0.78); arms(0.15, 0.05, 0.014, 0.06); hz, hr = 0.232, 0.05
        TO(Tm, 0, 0, 0.17, 0.052, 0.004, 48, 8)
    elif role == "Leader":   # planner with a tablet
        SP(W, 0, 0, 0.12, 0.06, 1, 1, 1.6); SP(W, 0, 0, 0.255, 0.052, 1.05, 1.05, 0.8); arms(0.15, 0.058, 0.014, 0.07)
        BX(Vz, 0.05, -0.045, 0.09, 0.062, 0.045, 0.16, 0.004); BX(M_(f"rtab{hid}", "#5ab8ff", 0.2, 0, "#5ab8ff"), 0.061, -0.04, 0.095, 0.063, 0.04, 0.155, 0, 1)
        CY(X, 0, 0, 0.29, 0.33, 0.004, None, 12); SP(Ey, 0, 0, 0.335, 0.008, 1, 1, 1, 16, 8); eyes.append(PARTS.pop()); hz, hr = 0.257, 0.052
        TO(Tm, 0, 0, 0.2, 0.05, 0.005, 48, 8)
    elif role == "Dev":      # tread
        for s in (-1, 1):
            BX(Tr, -0.06, s * 0.05 - 0.018, 0.0, 0.06, s * 0.05 + 0.018, 0.045, 0.014, 3)
            for u in (-0.04, 0, 0.04): CY(X, u, s * 0.05, 0.0225, 0.0225, 0.016, None, 24, axis="y") if False else TO(X, u, s * 0.069, 0.0225, 0.012, 0.003, 24, 6, "y")
        BX(W, -0.05, -0.045, 0.045, 0.05, 0.045, 0.15, 0.022, 4); CY(X, 0, 0, 0.15, 0.175, 0.012, None, 24); SP(W, 0, 0, 0.205, 0.048, 1.1, 1.05, 0.75); hz, hr = 0.206, 0.048
        for s in (-1, 1): BX(X, -0.01, s * 0.05, 0.08, 0.04, s * 0.06, 0.13, 0.004, 2)
        BX(Tm, 0.049, -0.03, 0.08, 0.052, 0.03, 0.12, 0.003)
    elif role == "DBA":      # cube
        BX(W, -0.065, -0.065, 0.0, 0.065, 0.065, 0.13, 0.03, 5); BX(Vz, 0.064, -0.05, 0.05, 0.068, 0.05, 0.08, 0.003)
        for k in range(4): BX(M_(f"rled{hid}", "#5affb0", 0.2, 0, "#5affb0"), 0.0685, -0.04 + k * 0.025, 0.06, 0.07, -0.03 + k * 0.025, 0.07, 0, 1)
        SP(W, 0, 0, 0.165, 0.042, 1.1, 1.1, 0.75); hz, hr = 0.166, 0.042; TO(Tm, 0, 0, 0.13, 0.05, 0.004, 48, 8)
    else:                    # QA scrub
        CY(W, 0, 0, 0.02, 0.075, 0.085, None, 64, 0.012); CY(Tr, 0, 0, 0.0, 0.02, 0.075, None, 64, 0.004)
        for a in range(16): CY(X, 0.08 * math.cos(a * math.pi / 8), 0.08 * math.sin(a * math.pi / 8), 0.0, 0.015, 0.004, None, 8)
        SP(W, 0, 0, 0.1, 0.055, 1, 1, 0.7); hz, hr = 0.105, 0.055; TO(Tm, 0, 0, 0.075, 0.084, 0.005, 64, 8)
    visor(hz, hr, 0, {"PO": 1.05, "Leader": 1.05, "Dev": 1.1, "DBA": 1.1, "QA": 1.0}[role])   # the head's front scale
    top = hz + hr * 0.75
    # the house's kit on each worker
    if hid == "core":        # a navy collar and a tie
        TO(Tm, 0, 0, hz - hr * 0.8, hr * 0.7, 0.006, 48, 8); BX(Tm, hr * 0.62, -0.006, hz - hr * 1.9, hr * 0.68, 0.006, hz - hr * 0.85, 0.003, 1)
    elif hid == "hayaku":    # a floating halo
        TO(M_("rhalo", "#9fe0ff", 0.1, 0, "#7fd6ff"), 0, 0, top + 0.03, hr * 0.6, 0.004, 48, 8)
    elif hid == "choinao":   # a conical hat and a red sash
        CY(M_("rstraw", "#d9c07a", 0.8), 0, 0, top - 0.005, top + 0.045, hr * 1.5, 0.002, 48); TO(Tm, 0, 0, hz - hr * 0.9, hr * 0.85, 0.006, 48, 8)
    elif hid == "phetho":    # scrap patches, a scavenger antenna with a rag flag
        for k in range(3): BX(X, -0.03 + k * 0.025, -hr * 0.9, hz - hr * 1.6 - k * 0.02, -0.01 + k * 0.025, -hr * 0.9 + 0.004, hz - hr * 1.3 - k * 0.02, 0.003, 1, RZ(0.0))
        CY(X, -hr * 0.4, -hr * 0.4, top - 0.01, top + 0.08, 0.002, None, 8); BX(M_("rrag", "#8a3b22", 0.9), -hr * 0.4, -hr * 0.4, top + 0.05, -hr * 0.4 - 0.002, -hr * 0.4 + 0.03, top + 0.075, 0, 1)
        SP(Tm, hr * 0.2, -hr * 0.95, hz + hr * 0.2, hr * 0.22, 1, 0.5, 1, 20, 10); SP(Tm, hr * 0.2, hr * 0.95, hz + hr * 0.2, hr * 0.22, 1, 0.5, 1, 20, 10)
    elif hid == "doantau":   # a conductor's cap with a brass badge
        CY(Tm if False else X, 0, 0, top - 0.008, top + 0.02, hr * 0.75, hr * 0.8, 48, 0.003); BX(X, hr * 0.3, -hr * 0.6, top - 0.008, hr * 1.1, hr * 0.6, top - 0.003, 0.002, 1)
        SP(Tm, hr * 0.75, 0, top + 0.006, 0.008, 0.4, 1, 1, 16, 8)
    elif hid == "toangtown": # a helmet, armour plates, a whip antenna
        SP(Tm, 0, 0, hz + hr * 0.25, hr * 1.12, 1.05, 1.05, 0.62, 48, 24)
        for s in (-1, 1): BX(Tm, -hr * 0.6, s * hr * 1.05 - 0.004, hz - hr * 2.2, hr * 0.6, s * hr * 1.05 + 0.004, hz - hr * 1.2, 0.003, 1)
        CY(X, -hr * 0.6, hr * 0.5, top, top + 0.1, 0.0015, None, 8)
    elif hid == "falling":   # a little block on the head, white trim
        for k, (a, b) in enumerate(((0, 0), (1, 0), (0, 1), (-1, 0))): BX(M_("rblk", "#ffffff", 0.3), a * 0.016 - 0.008, b * 0.016 - 0.008, top + 0.0, a * 0.016 + 0.008, b * 0.016 + 0.008, top + 0.016, 0.003, 2)
    elif hid == "kpi":       # a bow tie and a gold monocle
        for s in (-1, 1): CY(Tm, hr * 0.7, s * 0.012, hz - hr * 0.95, hz - hr * 0.95, 0.01, 0.003, 24, axis="y") if False else SP(Tm, hr * 0.62, s * 0.012, hz - hr * 0.95, 0.011, 0.5, 1, 0.7, 20, 10)
        TO(Tm, hr * 0.72, hr * 0.3, hz + hr * 0.02, hr * 0.22, 0.0025, 32, 6, "x")
    else:                    # ivss: hi-vis bands, a headset, a beacon on top
        TO(Tm, 0, 0, hz - hr * 0.5, hr * 1.03, 0.006, 48, 8); TO(X, 0, 0, hz + hr * 0.1, hr * 1.0, 0.004, 48, 8, "x") if False else None
        for s in (-1, 1): CY(X, 0, s * hr * 1.0, hz, hz, 0.014, None, 24, axis="y") if False else SP(X, 0, s * hr * 1.0, hz, 0.014, 1, 0.6, 1, 20, 10)
        CY(X, 0, 0, top - 0.004, top + 0.008, 0.008, None, 24); SP(M_("rbeacon", "#ff3a2a", 0.2, 0, "#ff3a2a"), 0, 0, top + 0.012, 0.008, 1, 1, 1, 20, 10)
    body = take(); return body, eyes

# ---------- write one file per house ----------
NAV = {}
def house_file(hid):
    """rooms/<style>-<v>.bin (cutin + plate of variant v) and rooms/<style>-bots.bin (the 5 workers): a floor visit loads two"""
    global V, I, MESHES
    keep = (V, I, MESHES); os.makedirs(os.path.join(OUTD, "rooms"), exist_ok=True); size = []
    def write(name):
        global V, I, MESHES
        open(os.path.join(OUTD, "rooms", name + ".bin"), "wb").write(bytes(V) + bytes(I))
        extra = {"nav": NAV[int(name[-1])][0], "shut": NAV[int(name[-1])][1], "spots": NAV[int(name[-1])][2]} if name[-1].isdigit() else ({"rig": RIG, "people": True} if hid in PEOPLE else {})
        json.dump({"meshes": MESHES, "vbytes": len(V), **extra}, open(os.path.join(OUTD, "rooms", name + ".json"), "w"), indent=0)
        size.append(f"{name} {(len(V) + len(I)) / 1e6:.2f} MB {sum(m['ni'] for m in MESHES) // 3} tris"); V, I, MESHES = bytearray(), bytearray(), []
    V, I, MESHES = bytearray(), bytearray(), []
    for v in range(3):
        clear(); objs, P, fcol = build_room(hid, v); dk, rs, ak = spots_of(hid); NAV[v] = nav_of(objs, hid, [tuple(q) for q in dk + rs + [ak]]) + ({"desks": dk, "rest": rs, "ask": ak},); export("cutin", objs, smooth=True)
        clear(); export("plate", plate(hid, v, fcol, P), smooth=True); write(f"{hid}-{v}")
    for role in ("PO", "Leader", "Dev", "DBA", "QA"):
        if hid in PEOPLE:   # people (real trade houses): 9 parts on the shared skeleton, each with its joint at the origin
            clear(); parts = human(hid + role, PEOPLE[hid][role])
            for pn, objs in parts.items(): export(f"w:{role}:{pn}", objs, smooth=True)
            continue
        clear(); body, eyes = robot_fam(hid, role); export("bot:" + role, body, smooth=True); export("boteye:" + role, eyes, smooth=True)
    write(f"{hid}-bots"); print("ROOM", " | ".join(size))
    V, I, MESHES = keep
_only = [h for h in os.environ.get("ROOMS", "").split(",") if h]   # ROOMS=a,b rebuilds those houses only (the others keep their files)
for _h in TOP:
    if not _only or _h in _only: house_file(_h)
