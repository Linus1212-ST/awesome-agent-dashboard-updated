# Town ring preview (the owner, 2026-12-17: "need more than just building and the road so more space more fun when look
# at"; picked "A + B + C"): the 9 real houses (build_styles.py) on their lots, and round them a park (A), a busy city
# ring (B) and a river with a harbour (C). One whole-scene render per light, same isometric camera as the town sprites.
# Run: blender -b -P ring_preview.py -- <town scripts dir> <spec.json> <out dir>
import sys, os, math, random, json
argv = sys.argv[sys.argv.index("--") + 1:]
TOWN, SPECP, OUTDIR = argv[0], argv[1], argv[2]
sys.argv = [sys.argv[0], "--", OUTDIR, SPECP]
src = open(os.path.join(TOWN, "build_styles.py"), encoding="utf-8").read()
src = src.replace('HERE = os.path.dirname(os.path.abspath(__file__))', 'HERE = ' + repr(TOWN))
exec(src.split("only = SPEC.get")[0])
import bpy, bmesh
from mathutils import Vector

FOOTc, SPAN, PAD, ROAD = 2.4, 4.2, 0.5, 0.8
N = len(SPEC["buildings"]); COLS = 3; ROWS = math.ceil(N / COLS)
GX, GY = COLS * SPAN + 0.4, ROWS * SPAN + 0.4
RX = [0.9 + c * SPAN - PAD - ROAD for c in range(COLS + 1)]; RY = [0.9 + r * SPAN - PAD - ROAD for r in range(ROWS + 1)]
RING = 9.0                               # land added round the town on every side (map units)
X0, Y0, X1, Y1 = -0.6 - RING, -0.6 - RING, GX + RING, GY + RING
B = lambda x, y: (x, -y)                 # map (x, y) -> Blender (x, -y), as the town sprites
rnd = random.Random(7)

def lot_house(spec, cx, cy, night):
    col = spec["colour"]
    mats = {"core": mat("core", "#3a3a40", 0.9), "glass": mat("glass", "#4f7fae", 0.06, 0.2), "lit": mat("lit", "#ffd98a", 0.3, 0, "#ffcf70"),
            "shopglass": mat("shopglass", "#f6dca6", 0.2, 0, "#f3c879"), "pier": mat("pier", "#f4e4cc", 0.55), "spandrel": mat("spandrel", "#ead5b6", 0.6),
            "ledge": mat("ledge", "#dcc29c", 0.5), "frame": mat("frame", "#e9dcc6", 0.4), "door": mat("door", "#5a3a1e", 0.6),
            "accent": mat("accent-" + spec["id"], col, 0.45), "awn2": mat("awn2", "#fff4e2", 0.6), "parapet": mat("parapet", "#efdcc0", 0.6),
            "roofdeck": mat("roofdeck", "#b9ab98", 0.95), "metal": mat("metal", "#cfd3d6", 0.35, 0.6), "dark": mat("dark", "#2e3236", 0.5),
            "wood": mat("wood", "#a0764c", 0.8), "solar": mat("solar", "#1d2b48", 0.15, 0.3), "red": mat("red2", "#c8342a", 0.45),
            "plinth": mat("plinth", "#d8c3a2", 0.8), "white": mat("white", "#f4f2ee", 0.35), "domeglass": mat("domeglass", "#9fd2f0", 0.05, 0.1),
            "stone": mat("stone", "#cdbb9c", 0.9), "stone2": mat("stone2", "#b9a688", 0.9), "tile": mat("tile-" + spec["id"], shade_hex(col, 0.75), 0.6),
            "paper": mat("paper", "#fbeed2", 0.7, 0, "#ffd99a"), "gold": mat("gold", "#e2b64a", 0.3, 0.8), "brick": mat("brick", "#b5624a", 0.85),
            "roofglass": mat("roofglass", "#8fb8d8", 0.1, 0.2), "metalwall": mat("metalwall", "#8d9590", 0.5, 0.5), "metalroof": mat("metalroof", "#6f7772", 0.45, 0.6),
            "sand": mat("sand", "#c9b083", 0.95), "neon": mat("neon-" + spec["id"], col, 0.3, 0, col), "cabglass": mat("cabglass", "#5f9fcf", 0.05, 0.3, "#bfe6ff" if night else None)}
    before = set(bpy.context.scene.collection.objects)
    root = bpy.data.objects.new("root-" + spec["id"], None); bpy.context.scene.collection.objects.link(root)
    M = {k: Mesh(k + "-" + spec["id"], m) for k, m in mats.items()}
    M["plinth"].box(-F2 - 0.06, -F2 - 0.06, 0, F2 + 0.06, F2 + 0.06, 0.03)
    STYLES[spec["id"]](M, spec["floors"], spec["height"], col, set(spec.get("lit", [])))
    for m in M.values(): m.done(root)
    for o in set(bpy.context.scene.collection.objects) - before:
        if o is not root and o.parent is None: o.parent = root
    root.location = (*B(cx, cy), 0)

# ---------- small parts ----------
def obj(name, me_fn, m, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), smooth=False):
    me_fn(); o = bpy.context.object; o.name = name; o.location = loc; o.rotation_euler = rot; o.scale = scale
    o.data.materials.append(m)
    if smooth: bpy.ops.object.shade_smooth()
    return o
def box(name, m, x0, y0, z0, x1, y1, z1):
    (a, b), (c, d) = B(x0, y0), B(x1, y1)
    return obj(name, lambda: bpy.ops.mesh.primitive_cube_add(size=1), m, ((a + c) / 2, (b + d) / 2, (z0 + z1) / 2), scale=(abs(c - a), abs(d - b), z1 - z0))
def cyl(name, m, x, y, z0, z1, r, seg=24, r2=None):
    if r2 is None: f = lambda: bpy.ops.mesh.primitive_cylinder_add(vertices=seg, radius=r, depth=z1 - z0)
    else: f = lambda: bpy.ops.mesh.primitive_cone_add(vertices=seg, radius1=r, radius2=r2, depth=z1 - z0)
    return obj(name, f, m, (*B(x, y), (z0 + z1) / 2), smooth=True)
def ball(name, m, x, y, z, r, sx=1, sy=1, sz=1):
    return obj(name, lambda: bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=r), m, (*B(x, y), z), scale=(sx, sy, sz), smooth=True)
def plight(x, y, z, e, col, r=0.2):
    L = bpy.data.lights.new("pl", "POINT"); L.energy = e; L.color = hexc(col)[:3]; L.shadow_soft_size = r
    o = bpy.data.objects.new("pl", L); bpy.context.scene.collection.objects.link(o); o.location = (*B(x, y), z)

def tree(x, y, s=1.0, kind=0):
    trunk = mat("trunk", "#7a5534", 0.8)
    greens = [["#5e9e45", "#6aad4e", "#78bd5a", "#8fcf6c"], ["#3f7f3a", "#4c8f45", "#5aa050", "#6cb35e"], ["#a7c94f", "#b9d65c", "#93b843", "#c7df73"]][kind % 3]
    cyl("trunk", trunk, x, y, 0, 0.5 * s, 0.05 * s, 10)
    if kind % 3 == 1:   # pine: stacked cones
        for k in range(3): cyl("pine", mat("pine", greens[k], 0.7), x, y, 0.3 * s + k * 0.28 * s, 0.75 * s + k * 0.28 * s, (0.34 - k * 0.08) * s, 16, 0.0)
        return
    for k in range(10):
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(0, 0.16) * s; z = rnd.uniform(0.5, 0.82) * s
        ball("leaf", mat("leaf" + greens[k % 4], greens[k % 4], 0.7), x + r * math.cos(a), y + r * math.sin(a), z, rnd.uniform(0.13, 0.21) * s)

def lamp_post(x, y, night):
    m = mat("lampm", "#5e5348", 0.4, 0.5); g = mat("glow", "#fff1c2", 0.2, 0, "#ffe6a0")
    cyl("lp", m, x, y, 0, 1.0, 0.03, 10); ball("lb", g, x, y, 1.02, 0.07)
    if night: plight(x, y, 0.95, 14, "#ffd08a", 0.15)

def car(x, y, along_x, col, night, bus=False):
    L, W, H = (1.25, 0.36, 0.42) if bus else (0.62, 0.3, 0.2)
    body = mat("car" + col, col, 0.25, 0.4); glass = mat("carglass", "#22323f", 0.05, 0.5); tyre = mat("tyre", "#1d1d1f", 0.8)
    lx, ly = (L / 2, W / 2) if along_x else (W / 2, L / 2)
    box("car", body, x - lx, y - ly, 0.06, x + lx, y + ly, 0.06 + H)
    if bus:
        for side in (-1, 1):  # window band
            if along_x: box("bw", glass, x - lx + 0.06, y + side * ly - 0.005, 0.27, x + lx - 0.12, y + side * ly + 0.005, 0.4)
            else: box("bw", glass, x + side * lx - 0.005, y - ly + 0.06, 0.27, x + side * lx + 0.005, y + ly - 0.12, 0.4)
        box("broof", mat("white", "#f4f2ee", 0.35), x - lx + 0.03, y - ly + 0.03, 0.06 + H, x + lx - 0.03, y + ly - 0.03, 0.08 + H)
    else:
        cx, cy = (L * 0.32, W / 2 - 0.02) if along_x else (W / 2 - 0.02, L * 0.32)
        box("cab", glass, x - cx, y - cy, 0.26, x + cx, y + cy, 0.4)
        box("cabtop", body, x - cx + 0.02, y - cy + 0.02, 0.4, x + cx - 0.02, y + cy - 0.02, 0.42)
    for sx in (-1, 1):
        for sy in (-1, 1):
            wx, wy = (x + sx * lx * 0.62, y + sy * ly) if along_x else (x + sx * lx, y + sy * ly * 0.62)
            o = cyl("tyre", tyre, wx, wy, 0.0, 0.05, 0.07, 14); o.rotation_euler = (math.radians(90), 0, 0 if along_x else math.radians(90)); o.location.z = 0.07
    if night:
        e = mat("head", "#fff6d8", 0.2, 0, "#fff3c4")
        hx, hy = (x + lx, y) if along_x else (x, y + ly)
        ball("hl", e, hx, hy - 0.08 if along_x else hy, 0.16, 0.035); ball("hl", e, hx, hy + 0.08 if along_x else hy, 0.16, 0.035)
        plight(hx + (0.3 if along_x else 0), hy + (0 if along_x else 0.3), 0.15, 3, "#fff0c0", 0.05)

def robot(x, y, night):
    w = mat("eve", "#f6f8fb", 0.18); v = mat("visor", "#0b0f18", 0.1); e = mat("eye", "#6fd3ff", 0.2, 0, "#6fd3ff")
    ball("rb", w, x, y, 0.3, 0.11, 1, 1, 1.45); ball("rh", w, x, y, 0.5, 0.1, 1.05, 1.05, 0.78); ball("rv", v, x + 0.05, y + 0.05, 0.5, 0.07, 1, 1, 0.6)
    ball("re", e, x + 0.095, y + 0.06, 0.505, 0.017); ball("re", e, x + 0.06, y + 0.095, 0.505, 0.017)

def traffic_light(x, y, night, phase):
    m = mat("tlm", "#3b3f44", 0.4, 0.6)
    cyl("tlp", m, x, y, 0, 0.82, 0.025, 8); box("tlb", m, x - 0.05, y - 0.05, 0.62, x + 0.05, y + 0.05, 0.92)
    for k, c in enumerate(["#ff3b2f", "#ffc02a", "#3ddc6a"]):
        on = k == phase; ball("tl", mat("tl" + c + str(on), c if on else "#2a2a2a", 0.2, 0, c if on else None), x + 0.055, y + 0.055, 0.87 - k * 0.1, 0.03)

def bench(x, y, along_x):
    w = mat("benchw", "#a0764c", 0.7); m = mat("benchm", "#3b3f44", 0.5, 0.5)
    lx, ly = (0.3, 0.08) if along_x else (0.08, 0.3)
    box("bs", w, x - lx, y - ly, 0.12, x + lx, y + ly, 0.15)
    if along_x: box("bb", w, x - lx, y - ly, 0.15, x + lx, y - ly + 0.03, 0.32)
    else: box("bb", w, x - lx, y - ly, 0.15, x - lx + 0.03, y + ly, 0.32)
    for s in (-1, 1):
        if along_x: box("bl", m, x + s * (lx - 0.03) - 0.015, y - ly, 0, x + s * (lx - 0.03) + 0.015, y + ly, 0.12)
        else: box("bl", m, x - lx, y + s * (ly - 0.03) - 0.015, 0, x + lx, y + s * (ly - 0.03) + 0.015, 0.12)

def flower_bed(x0, y0, x1, y1):
    box("bed", mat("soil", "#6b4a2e", 0.95), x0, y0, 0, x1, y1, 0.06); box("bedrim", mat("stone", "#cdbb9c", 0.9), x0 - 0.03, y0 - 0.03, 0, x1 + 0.03, y1 + 0.03, 0.04)
    cols = ["#ff5d8f", "#ffd23f", "#ff8a3d", "#c77dff", "#ffffff"]
    n = int((x1 - x0) * (y1 - y0) * 40)
    for k in range(n):
        c = cols[k % 5]; ball("fl", mat("fl" + c, c, 0.5), rnd.uniform(x0 + 0.05, x1 - 0.05), rnd.uniform(y0 + 0.05, y1 - 0.05), 0.09, 0.035)

def shop(x0, y0, x1, y1, storeys, col, night, face):
    m = {"core": mat("core", "#3a3a40", 0.9), "glass": mat("glass", "#4f7fae", 0.06, 0.2), "lit": mat("lit", "#ffd98a", 0.3, 0, "#ffcf70"),
         "shopglass": mat("shopglass", "#f6dca6", 0.2, 0, "#f3c879"), "pier": mat("pier" + col, shade_hex(col, 1.0) if False else "#f4e4cc", 0.55),
         "spandrel": mat("sp" + col, shade_hex(col, 0.95), 0.6), "ledge": mat("ledge", "#dcc29c", 0.5), "frame": mat("frame", "#e9dcc6", 0.4),
         "door": mat("door", "#5a3a1e", 0.6), "accent": mat("acc" + col, col, 0.45), "awn2": mat("awn2", "#fff4e2", 0.6), "parapet": mat("parapet", "#efdcc0", 0.6),
         "roofdeck": mat("roofdeck", "#b9ab98", 0.95), "metal": mat("metal", "#cfd3d6", 0.35, 0.6), "dark": mat("dark", "#2e3236", 0.5),
         "wood": mat("wood", "#a0764c", 0.8), "solar": mat("solar", "#1d2b48", 0.15, 0.3), "red": mat("red2", "#c8342a", 0.45)}
    M = {k: Mesh(k, v) for k, v in m.items()}
    lit = {1} if night and rnd.random() < 0.7 else set()
    h = 0.55 * storeys + 0.25
    facade(M, x0, y0, x1, y1, 0.03, h, storeys, True, lit); roof(M, x0, y0, x1, y1, h, rnd.random() < 0.5, 0)
    root = bpy.data.objects.new("shop", None); bpy.context.scene.collection.objects.link(root)
    for v in M.values(): v.done(root)
    # Mesh works in Blender coords as given: flip map y here
    root.scale = (1, -1, 1)
    if night: plight((x0 + x1) / 2, (y0 + y1) / 2 + (y1 - y0) / 2 + 0.4, 0.4, 10, "#ffd59a", 0.3)

def sport(x, y, night):  # a football pitch with goals and a running track
    box("track", mat("track", "#c8553d", 0.9), x, y, 0, x + 5.6, y + 3.4, 0.012)
    box("pitch", mat("pitch", "#5fb04a", 0.9), x + 0.35, y + 0.35, 0, x + 5.25, y + 3.05, 0.016)
    wl = mat("white", "#f4f2ee", 0.35)
    box("l", wl, x + 2.78, y + 0.35, 0.016, x + 2.82, y + 3.05, 0.02)
    for (a, b, c, d) in [(x + 0.35, y + 0.35, x + 5.25, y + 0.39), (x + 0.35, y + 3.01, x + 5.25, y + 3.05), (x + 0.35, y + 0.35, x + 0.39, y + 3.05), (x + 5.21, y + 0.35, x + 5.25, y + 3.05)]: box("l", wl, a, b, 0.016, c, d, 0.02)
    o = cyl("circle", wl, x + 2.8, y + 1.7, 0.016, 0.02, 0.45, 40); o2 = cyl("circlein", mat("pitch", "#5fb04a", 0.9), x + 2.8, y + 1.7, 0.016, 0.021, 0.41, 40)
    for gx in (x + 0.35, x + 5.25):
        for gy in (y + 1.4, y + 2.0): cyl("post", wl, gx, gy, 0, 0.3, 0.02, 8)
        box("bar", wl, gx - 0.02, y + 1.4, 0.28, gx + 0.02, y + 2.0, 0.31)
    for k in range(6): robot(x + 0.9 + k * 0.75, y + 1.0 + (k % 3) * 0.6, night)
    for (fx, fy) in [(x, y), (x + 5.6, y), (x, y + 3.4), (x + 5.6, y + 3.4)]:
        cyl("flood", mat("lampm", "#5e5348", 0.4, 0.5), fx, fy, 0, 1.6, 0.04, 8); box("floodh", mat("glow", "#fff1c2", 0.2, 0, "#ffe6a0"), fx - 0.12, fy - 0.05, 1.55, fx + 0.12, fy + 0.05, 1.7)
        if night: plight(fx, fy, 1.5, 60, "#f4f6ff", 0.2)

def playground(x, y, night):
    box("pg", mat("sandbox", "#e9cf94", 0.95), x, y, 0, x + 3.0, y + 2.4, 0.014)
    red, blue, yel = mat("pgr", "#e74c3c", 0.4), mat("pgb", "#3498db", 0.4), mat("pgy", "#f1c40f", 0.4)
    for gx in (x + 0.3, x + 1.3):  # swing frame
        cyl("sw", red, gx, y + 0.4, 0, 0.7, 0.025, 8)
    box("swbar", red, x + 0.3, y + 0.38, 0.68, x + 1.3, y + 0.42, 0.72)
    for k in range(2): box("seat", blue, x + 0.55 + k * 0.45, y + 0.35, 0.2, x + 0.7 + k * 0.45, y + 0.45, 0.23)
    box("slidet", yel, x + 1.9, y + 1.2, 0, x + 2.3, y + 1.6, 0.55); box("slide", blue, x + 2.3, y + 1.3, 0.1, x + 2.85, y + 1.5, 0.15)
    cyl("merry", red, x + 0.9, y + 1.6, 0, 0.08, 0.35, 24)
    for k in range(3): robot(x + 0.6 + k * 0.8, y + 2.0, night)

def plaza(x, y, night):  # an open square with a statue, paving and trees round it
    box("pz", mat("paving", "#dcc9a4", 0.85), x, y, 0, x + 7.0, y + 4.2, 0.014)
    for k in range(8): box("pzl", mat("pavingl", "#cbb68e", 0.85), x + 0.2 + k * 0.85, y + 0.2, 0.014, x + 0.25 + k * 0.85, y + 4.0, 0.016)
    cyl("stb", mat("stone2", "#b9a688", 0.9), x + 3.5, y + 2.1, 0, 0.4, 0.35, 24); cyl("st", mat("gold", "#e2b64a", 0.3, 0.8), x + 3.5, y + 2.1, 0.4, 1.0, 0.09, 16)
    ball("sth", mat("gold", "#e2b64a", 0.3, 0.8), x + 3.5, y + 2.1, 1.08, 0.1)
    for k in range(5): tree(x + 0.5 + k * 1.5, y + 0.4, 1.0, k); tree(x + 0.5 + k * 1.5, y + 3.8, 1.0, k + 1)
    for k in range(4): bench(x + 1.5 + k * 1.3, y + 1.3, True)
    for k in range(6): robot(x + rnd.uniform(0.8, 6.2), y + rnd.uniform(1.6, 3.2), night)
    for k in range(3): lamp_post(x + 1.2 + k * 2.3, y + 2.9, night)

# ---------- the scene ----------
def build(night):
    sc = reset()
    sc.render.resolution_x, sc.render.resolution_y = 2560, 1440; sc.render.film_transparent = False
    light(sc, night)
    w = sc.world.node_tree.nodes["Background"]
    # ground: grass for the whole ring
    grass = mat("grass", "#9ccc78" if not night else "#6f9a58", 0.95)
    box("ground", grass, X0, Y0, -0.3, X1, Y1, 0.0)
    road = mat("road", "#8f857b", 0.9); walk = mat("walk", "#e6d9c4", 0.85); line = mat("line", "#f4e7b0", 0.6)
    lotm = mat("lot", "#efdcbc", 0.85)
    # town roads run on through the ring; a ring road round the town
    for x in RX:
        box("rd", walk, x - 0.16, Y0, 0, x + ROAD + 0.16, Y1, 0.012); box("rd", road, x, Y0, 0, x + ROAD, Y1, 0.02)
        for k in range(int((Y1 - Y0) / 0.4)): box("ln", line, x + ROAD / 2 - 0.02, Y0 + k * 0.4, 0.02, x + ROAD / 2 + 0.02, Y0 + k * 0.4 + 0.22, 0.024)
    for y in RY:
        box("rd", walk, X0, y - 0.16, 0, X1, y + ROAD + 0.16, 0.012); box("rd", road, X0, y, 0, X1, y + ROAD, 0.02)
        for k in range(int((X1 - X0) / 0.4)): box("ln", line, X0 + k * 0.4, y + ROAD / 2 - 0.02, 0.02, X0 + k * 0.4 + 0.22, y + ROAD / 2 + 0.02, 0.024)
    for i, s in enumerate(SPEC["buildings"]):
        sx, sy = 0.9 + (i % COLS) * SPAN, 0.9 + (i // COLS) * SPAN
        box("lot", lotm, sx - PAD, sy - PAD, 0, sx + FOOTc + PAD, sy + FOOTc + PAD, 0.015)
        lot_house(s, sx + FOOTc / 2, sy + FOOTc / 2, night)
    # ---- C: river along the back-left (low x), a harbour at its far end, a lighthouse on the point ----
    water = mat("water", "#3f8fc7" if not night else "#1d3d66", 0.05, 0.2)
    rx0, rx1 = X0 + 1.0, X0 + 4.2
    box("bank", mat("sandbank", "#d9c08f", 0.95), rx0 - 0.35, Y0, 0.0, rx1 + 0.35, Y1, 0.012)
    box("river", water, rx0, Y0, 0.0, rx1, Y1, 0.03)
    for y in RY:  # bridges where the roads cross the river
        box("bridge", mat("bridge", "#c9b99f", 0.7), rx0 - 0.4, y - 0.1, 0.03, rx1 + 0.4, y + ROAD + 0.1, 0.18)
        for s in (-0.1, ROAD + 0.06): box("rail", mat("rail", "#7d6f5e", 0.5, 0.4), rx0 - 0.4, y + s, 0.18, rx1 + 0.4, y + s + 0.04, 0.32)
        for k in range(3): cyl("pier", mat("bridge", "#c9b99f", 0.7), rx0 + 0.8 + k * 0.8, y + ROAD / 2, -0.06, 0.0, 0.14)
    # harbour: docks, boats, crates, a crane
    dock = mat("dock", "#8a6844", 0.8)
    for k in range(3):
        yy = Y0 + 1.2 + k * 1.6; box("dock", dock, rx0, yy, 0.02, rx0 + 1.8, yy + 0.35, 0.1)
        for j in range(4): cyl("post", dock, rx0 + 0.2 + j * 0.5, yy + 0.02, -0.06, 0.16, 0.035, 8)
        bx, by = rx0 + 1.2, yy + 0.75; hull = mat("hull" + str(k), ["#e8eef3", "#c0392b", "#2c6e9e"][k], 0.35)
        box("hull", hull, bx - 0.55, by - 0.18, 0.02, bx + 0.45, by + 0.18, 0.18); o = cyl("bow", hull, bx + 0.45, by, 0.02, 0.18, 0.18, 3); o.rotation_euler = (0, 0, math.radians(90))
        box("cabin", mat("white", "#f4f2ee", 0.35), bx - 0.35, by - 0.12, 0.16, bx + 0.05, by + 0.12, 0.34)
        if k == 0: cyl("mast", mat("rail", "#7d6f5e", 0.5, 0.4), bx + 0.15, by, 0.16, 1.1, 0.015, 8)
    for k in range(6):
        c = ["#c0392b", "#2c6e9e", "#e67e22", "#16a085"][k % 4]; box("crate", mat("crate" + c, c, 0.6, 0.2), rx1 + 0.5 + (k % 3) * 0.32, Y0 + 1.1 + (k // 3) * 0.3, 0, rx1 + 0.78 + (k % 3) * 0.32, Y0 + 1.36 + (k // 3) * 0.3, 0.26)
    cm = mat("crane", "#f1c40f", 0.4, 0.3)
    box("crane", cm, rx1 + 0.4, Y0 + 2.4, 0, rx1 + 0.55, Y0 + 2.55, 1.9); box("jib", cm, rx0 + 0.6, Y0 + 2.42, 1.8, rx1 + 0.6, Y0 + 2.53, 1.9)
    lx, ly = X0 + 1.0, Y0 + 0.6
    cyl("lhbase", mat("stone2", "#b9a688", 0.9), lx, ly, -0.05, 0.15, 0.45)
    for k in range(6): cyl("lh", mat("lh" + str(k % 2), "#f4f2ee" if k % 2 == 0 else "#d0342c", 0.4), lx, ly, 0.15 + k * 0.32, 0.47 + k * 0.32, 0.26 - k * 0.018, 24, 0.26 - (k + 1) * 0.018)
    cyl("lhlamp", mat("lhlamp", "#fff2c0", 0.1, 0, "#fff0b0"), lx, ly, 2.07, 2.32, 0.15); cyl("lhcap", mat("red2", "#c8342a", 0.45), lx, ly, 2.32, 2.55, 0.18, 24, 0.02)
    if night: plight(lx, ly, 2.2, 160, "#fff0b0", 0.2)
    # ---- A: park along the back-right (low y): pond with a bridge, fountain plaza, trees, benches, flower beds ----
    px0, px1, py0, py1 = 0.0, GX - 0.6, Y0 + 0.6, -0.9
    path = mat("path", "#e3cfa8", 0.9)
    pcx, pcy = (px0 + px1) / 2, (py0 + py1) / 2
    cyl("plaza", path, pcx, pcy, 0, 0.02, 1.3, 48)
    cyl("basin", mat("stone", "#cdbb9c", 0.9), pcx, pcy, 0.0, 0.16, 0.6, 40); cyl("fw", water, pcx, pcy, 0.0, 0.15, 0.53, 40)
    cyl("fc", mat("stone", "#cdbb9c", 0.9), pcx, pcy, 0.15, 0.45, 0.07, 16); cyl("fb", mat("stone", "#cdbb9c", 0.9), pcx, pcy, 0.45, 0.5, 0.22, 24)
    ball("spray", mat("spray", "#d8f1ff", 0.1, 0, "#bfe8ff" if night else None), pcx, pcy, 0.62, 0.12, 1, 1, 1.4)
    box("pathx", path, px0, pcy - 0.22, 0, px1, pcy + 0.22, 0.015); box("pathy", path, pcx - 0.22, py0, 0, pcx + 0.22, py1 + 0.5, 0.015)
    # pond with a wooden arch bridge and ducks
    ox, oy = px0 + 2.4, pcy
    cyl("pondrim", mat("stone", "#cdbb9c", 0.9), ox, oy, -0.02, 0.03, 1.55, 48).scale = (1.25, 0.8, 1)
    o = cyl("pond", water, ox, oy, -0.02, 0.035, 1.45, 48); o.scale = (1.25, 0.8, 1)
    for k in range(7):
        a = k / 6; box("brd", mat("benchw", "#a0764c", 0.7), ox - 0.3 + a * 0.0 - 0.18, oy - 1.0 + k * 0.3, 0.04 + 0.22 * math.sin(math.pi * a), ox + 0.18, oy - 0.72 + k * 0.3, 0.09 + 0.22 * math.sin(math.pi * a))
    for k in range(4):
        dx, dy = ox + 0.6 + k * 0.22, oy + 0.3 - k * 0.15
        ball("duck", mat("duck", "#fdfdfd", 0.5), dx, dy, 0.07, 0.06, 1.3, 1, 0.8); ball("dh", mat("duckh", "#2f7d4a", 0.5), dx + 0.06, dy, 0.13, 0.035)
    flower_bed(pcx + 1.6, pcy - 0.9, pcx + 2.6, pcy - 0.4); flower_bed(pcx + 1.6, pcy + 0.4, pcx + 2.6, pcy + 0.9); flower_bed(pcx - 0.5, py0 + 0.3, pcx + 0.5, py0 + 0.9)
    for k in range(6): bench(pcx - 1.0 + k * 0.4 if k < 3 else pcx + 0.9, pcy + 1.0 if k < 3 else pcy - 1.2 + (k - 3) * 0.5, k < 3)
    for k in range(26):
        x, y = rnd.uniform(px0 + 0.2, px1 - 0.2), rnd.uniform(py0 + 0.1, py1 - 0.1)
        if abs(x - pcx) < 1.6 and abs(y - pcy) < 1.6: continue
        if abs(x - ox) < 2.0 and abs(y - oy) < 1.3: continue
        tree(x, y, rnd.uniform(0.9, 1.4), k)
    for k in range(4): lamp_post(pcx - 1.4 + k * 0.95, pcy + 0.35, night)
    for k in range(5): robot(rnd.uniform(px0 + 1, px1 - 1), pcy + rnd.uniform(-0.15, 0.15), night)
    # ---- B: city ring on the two front sides (high x, high y): shops and cafes, parking, cars, buses, lights, a bus stop ----
    cols = ["#e74c3c", "#3498db", "#f39c12", "#9b59b6", "#1abc9c", "#e84393", "#2ecc71", "#fd7e14"]
    # B (the owner, 2026-12-17: "I need more space, not more houses, no unused house"): no shops; open city space instead
    sport(GX + 1.0, RY[1] + ROAD + 0.5, night)
    playground(GX + 1.0, RY[0] + ROAD + 0.6, night)
    plaza(RX[1] + ROAD + 0.6, GY + 0.9, night)
    for x in RX[:-1]:   # tree avenue along the south walk
        for k2 in range(4): tree(x + ROAD + 0.5 + k2 * 0.9, GY + 0.35, 0.9, k2)
    for y in RY[:-1]:   # tree avenue along the east walk
        for k2 in range(4): tree(GX + 0.35, y + ROAD + 0.5 + k2 * 0.9, 0.9, k2 + 1)
    # parking lot in the far corner with parked cars
    qx, qy = GX + 0.8, GY + 0.8
    box("park", mat("asph", "#6f6a66", 0.9), qx, qy, 0, qx + 3.6, qy + 3.6, 0.018)
    for j in range(5):
        box("pl", mat("white", "#f4f2ee", 0.35), qx + 0.2 + j * 0.7, qy + 0.2, 0.018, qx + 0.23 + j * 0.7, qy + 1.2, 0.022)
        if j < 4 and rnd.random() < 0.8: car(qx + 0.55 + j * 0.7, qy + 0.7, False, cols[(j * 3) % 8], False)
    # cars and buses on the roads, inner town and ring
    for n in range(34):
        if n % 2 == 0:
            x = rnd.choice(RX); y = rnd.uniform(Y0 + 0.5, Y1 - 0.5); lane = ROAD * (0.28 if n % 4 == 0 else 0.72)
            if rx0 - 0.5 < x < rx1 + 0.5: continue
            car(x + lane, y, False, cols[n % 8], night, bus=(n % 9 == 0))
        else:
            y = rnd.choice(RY); x = rnd.uniform(X0 + 0.5, X1 - 0.5); lane = ROAD * (0.28 if n % 3 == 0 else 0.72)
            car(x, y + lane, True, cols[n % 8], night, bus=(n % 7 == 0))
    # traffic lights at every crossing, lamps and trees along the walks, a bus stop
    for i, x in enumerate(RX):
        for j, y in enumerate(RY):
            traffic_light(x - 0.12, y - 0.12, night, (i + j) % 3); lamp_post(x + ROAD + 0.12, y + ROAD + 0.12, night)
            if (i + j) % 2 == 0: tree(x - 0.3, y + ROAD + 0.35, 1.0, i + j)
    bs = mat("busstop", "#2c3e50", 0.4, 0.5)
    sx, sy = GX + 0.25, RY[1] + ROAD + 1.0
    box("bsroof", mat("bsglass", "#9fd2f0", 0.05, 0.1), sx - 0.1, sy - 0.5, 0.7, sx + 0.3, sy + 0.5, 0.74); box("bsback", mat("bsglass", "#9fd2f0", 0.05, 0.1), sx + 0.26, sy - 0.5, 0.05, sx + 0.3, sy + 0.5, 0.7)
    for s in (-0.48, 0.48): box("bsp", bs, sx + 0.25, sy + s - 0.02, 0, sx + 0.3, sy + s + 0.02, 0.72)
    for k in range(8): robot(rnd.choice([GX + 0.3, GY + 0.3]) if k % 2 else rnd.uniform(0, GX), rnd.uniform(0, GY) if k % 2 else GY + 0.3, night)
    # the corner east of the park: a meadow with a grove and a picnic lawn
    for k in range(14): tree(GX + 1.0 + rnd.uniform(0, RING - 2), Y0 + 0.8 + rnd.uniform(0, RING - 2.5), rnd.uniform(0.9, 1.4), k)
    for k in range(3): bench(GX + 2.0 + k * 1.4, Y0 + RING - 1.6, True)
    # trees in the outer corners
    for k in range(70):
        x, y = rnd.uniform(X0 + 0.3, X1 - 0.3), rnd.uniform(Y0 + 0.3, Y1 - 0.3)
        inside_town = -1 < x < GX + 0.2 and -1 < y < GY + 0.2
        if inside_town or (rx0 - 0.6 < x < rx1 + 0.6) or (x > GX + 0.5 and y > GY + 0.5 and x < GX + 4.6 and y < GY + 4.6): continue
        if py0 < y < py1 and px0 < x < px1: continue
        busy = [(GX + 0.7, RY[1] + ROAD + 0.2, GX + 6.9, RY[1] + ROAD + 4.2), (GX + 0.7, RY[0] + ROAD + 0.3, GX + 4.3, RY[0] + ROAD + 3.3),
                (RX[1] + ROAD + 0.3, GY + 0.6, RX[1] + ROAD + 7.9, GY + 5.4), (GX + 0.5, Y0, X1, -0.4)]
        if any(a0 < x < a1 and b0 < y < b1 for a0, b0, a1, b1 in busy): continue
        if any(abs(x - (r + ROAD / 2)) < 0.8 for r in RX) or any(abs(y - (r + ROAD / 2)) < 0.8 for r in RY): continue
        tree(x, y, rnd.uniform(0.9, 1.3), k)
    return sc

def shoot(sc, name, cx, cy, scale):
    cam = sc.camera; cam.data.ortho_scale = scale; cam.data.shift_y = 0
    t = Vector((*B(cx, cy), 0)); cam.location = t + Vector((30, -30, 30))
    cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUTDIR, name); bpy.ops.render.render(write_still=True)

for night in (False, True):
    sc = build(night); tag = "night" if night else "noon"
    mid = (GX - 0.6) / 2
    shoot(sc, f"ring-whole-{tag}.png", (X0 + X1) / 2, (Y0 + Y1) / 2, 54)          # Whole town, zoomed out: the town and its ring
    shoot(sc, f"ring-close-{tag}.png", mid, mid, 15)          # the first view: houses and some streets
print("DONE ring preview")
