# One house style per project (the owner, 2026-12-16: "give me multiple house style, blocks only is suck.") and two
# lights (the owner: "at least day noon and night for preview"). Our own designs, picked from what each project is.
# Reuses reset / mat / Mesh / facade / roof from build_town.py. Run: blender -b -P build_styles.py -- <out> <spec.json>
import os, math
HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, "build_town.py"), encoding="utf-8").read().split('for s in SPEC["buildings"]:')[0])
import bpy, bmesh
from mathutils import Matrix

def add(self, verts, faces):
    vs = [self.bm.verts.new(v) for v in verts]
    for f in faces: self.bm.faces.new([vs[i] for i in f])
Mesh.add = add

def gable(m, x0, y0, x1, y1, z, h, along_x=True, over=0.12):
    """A pitched roof with eaves that stick out."""
    x0, y0, x1, y1 = x0 - over, y0 - over, x1 + over, y1 + over
    if along_x:
        ym = (y0 + y1) / 2; v = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), (x0, ym, z + h), (x1, ym, z + h)]
        m.add(v, [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)])
    else:
        xm = (x0 + x1) / 2; v = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), (xm, y0, z + h), (xm, y1, z + h)]
        m.add(v, [(1, 2, 5, 4), (3, 0, 4, 5), (0, 1, 4), (2, 3, 5), (0, 3, 2, 1)])

def hip(m, x0, y0, x1, y1, z, h, over=0.15, lift=0.0):
    """A hip roof; lift turns the eave corners up (temple roofs)."""
    x0, y0, x1, y1 = x0 - over, y0 - over, x1 + over, y1 + over; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    r = 0.25 * min(x1 - x0, y1 - y0)
    v = [(x0, y0, z + lift), (x1, y0, z + lift), (x1, y1, z + lift), (x0, y1, z + lift), (cx - r, cy, z + h), (cx + r, cy, z + h)]
    m.add(v, [(0, 1, 5, 4), (2, 3, 4, 5), (3, 0, 4), (1, 2, 5), (0, 3, 2, 1)])

def ring_windows(M, cx, cy, r, z0, z1, n, mat_glass, mat_frame):
    for k in range(n):
        a = 2 * math.pi * k / n; x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        M[mat_glass].box(x - 0.06, y - 0.06, z0, x + 0.06, y + 0.06, z1)
        M[mat_frame].box(x - 0.075, y - 0.075, z1, x + 0.075, y + 0.075, z1 + 0.025)

F2 = FOOT / 2

def style_tower(M, n, H, col, lit):  # core: the company tower, setback crown
    # wider than the other houses and a tall top storey, so the office on the top floor shows at full size (the owner,
    # 2026-12-18: "B. Taller top storey", "make the building wider and if the office is small then zoom bigger to display
    # the office with full size"): body +-1.45 (was +-1.2), crown set in 0.15 (was 0.32), top storey 0.45 (was 0.15)
    W = F2 + 0.25; x0, y0, x1, y1 = -W, -W, W, W; cut = round(n * 0.65); h1 = H * cut / n; ins = 0.15; TOPH = 0.45
    fh = (H - h1 - 0.05) / (n - cut); hs = H - fh                      # the crown's storeys keep their height, the last is tall
    facade(M, x0, y0, x1, y1, 0.03, h1, cut, True, lit); roof(M, x0, y0, x1, y1, h1, False, 0)
    up = {r - cut for r in lit}
    facade(M, x0 + ins, y0 + ins, x1 - ins, y1 - ins, h1 + 0.05, hs, n - cut - 1, False, up)
    facade(M, x0 + ins, y0 + ins, x1 - ins, y1 - ins, hs, hs + TOPH, 1, False, {0} if (n - cut - 1) in up else set())
    roof(M, x0 + ins, y0 + ins, x1 - ins, y1 - ins, hs + TOPH, True, 1)
    return hs + TOPH

def style_lab(M, n, H, col, lit):  # hayaku: robot lab, white walls, round windows, glass dome, dish
    M["white"].cyl(0, 0, 0.03, 0.9, 1.05, 48); M["accent"].cyl(0, 0, 0.9, 0.96, 1.1, 48)
    ring_windows(M, 0, 0, 1.03, 0.4, 0.7, 14, "glass", "frame")
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, radius=0.8, location=(0, 0, 0.96))
    d = bpy.context.object; d.scale.z = 0.7; d.data.materials.append(M["domeglass"].mat)
    bm = bmesh.new(); bm.from_mesh(d.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.01], context="VERTS"); bm.to_mesh(d.data); bm.free()
    for k in range(8):  # dome ribs
        a = math.pi * k / 8; M["frame"].box(-0.8 * abs(math.cos(a)) - 0.01, -0.01, 0.96, 0.8 * abs(math.cos(a)) + 0.01, 0.01, 0.98) if False else None
    M["metal"].cyl(0.55, -0.55, 0.96, 1.5, 0.03, 8); M["metal"].cyl(0.55, -0.55, 1.5, 1.53, 0.22, 24)  # dish
    M["door"].box(-0.2, -1.12, 0.03, 0.2, -1.0, 0.5); M["accent"].box(-0.32, -1.25, 0.5, 0.32, -0.95, 0.55)
    return 1.7

def style_temple(M, n, H, col, lit):  # ChoiNao: a hall with tiered upturned roofs, red columns, stone base
    M["stone"].box(-F2, -F2, 0, F2, F2, 0.18); M["stone"].box(-0.4, -F2 - 0.3, 0, 0.4, -F2, 0.12)
    s = F2 - 0.35
    for k in range(-3, 4):
        for (x, y) in [(k * s / 3, -s), (k * s / 3, s), (-s, k * s / 3), (s, k * s / 3)]:
            M["red"].cyl(x, y, 0.18, 0.75, 0.05, 12)
    M["paper"].box(-s + 0.12, -s + 0.12, 0.18, s - 0.12, s - 0.12, 0.75)
    hip(M["tile"], -s, -s, s, s, 0.75, 0.38, 0.32, 0.08); M["red"].box(-s + 0.25, -s + 0.25, 0.95, s - 0.25, s - 0.25, 1.25)
    hip(M["tile"], -s + 0.25, -s + 0.25, s - 0.25, s - 0.25, 1.25, 0.45, 0.28, 0.07)
    M["gold"].cyl(0, 0, 1.68, 1.9, 0.04, 10)
    return 1.9

def style_fort(M, n, H, col, lit):  # Phế Thổ Tactics: a wasteland keep, stone walls, battlements, corner towers, a flag
    M["stone"].box(-F2 + 0.15, -F2 + 0.15, 0, F2 - 0.15, F2 - 0.15, 0.9)
    for k in range(9):
        u = -F2 + 0.2 + k * (FOOT - 0.4) / 8
        for (x, y) in [(u, -F2 + 0.15), (u, F2 - 0.25), (-F2 + 0.15, u), (F2 - 0.25, u)]:
            M["stone"].box(x, y, 0.9, x + 0.1, y + 0.1, 1.02)
    for (x, y) in [(-F2 + 0.2, -F2 + 0.2), (F2 - 0.2, -F2 + 0.2), (F2 - 0.2, F2 - 0.2), (-F2 + 0.2, F2 - 0.2)]:
        M["stone2"].cyl(x, y, 0, 1.25, 0.26, 20); M["tile"].add([(x + 0.3 * math.cos(a), y + 0.3 * math.sin(a), 1.25) for a in [i * math.pi / 4 for i in range(8)]] + [(x, y, 1.6)],
                                                              [(i, (i + 1) % 8, 8) for i in range(8)])
    M["wood"].box(-0.25, -F2 + 0.05, 0, 0.25, -F2 + 0.16, 0.55)  # gate
    M["metal"].cyl(0, 0, 0.9, 1.8, 0.02, 8); M["accent"].box(0.02, -0.005, 1.55, 0.42, 0.005, 1.78)  # flag
    for k in range(3): M["glass"].box(-0.7 + k * 0.6, -F2 + 0.13, 0.5, -0.62 + k * 0.6, -F2 + 0.16, 0.7)
    return 1.8

def style_station(M, n, H, col, lit):  # Đoàn tàu: a railway hall with a barrel roof, a clock tower and a platform
    M["stone"].box(-F2, -F2, 0, F2, F2, 0.08)
    M["brick"].box(-F2 + 0.2, -0.7, 0.08, F2 - 0.2, 0.7, 0.75)
    for k in range(6):
        x = -F2 + 0.35 + k * 0.36; M["glass"].box(x, -0.72, 0.3, x + 0.2, -0.7, 0.62); M["glass"].box(x, 0.7, 0.3, x + 0.2, 0.72, 0.62)
    seg = 16; v = []; f = []
    for i in range(seg + 1):
        a = math.pi * i / seg; y = -0.85 * math.cos(a); z = 0.75 + 0.5 * math.sin(a)
        v += [(-F2 + 0.1, y, z), (F2 - 0.1, y, z)]
    for i in range(seg): f.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    M["roofglass"].add(v, f)
    for k in range(7):
        x = -F2 + 0.15 + k * (FOOT - 0.3) / 6
        for i in range(seg): a0, a1 = math.pi * i / seg, math.pi * (i + 1) / seg; M["metal"].box(x - 0.02, min(-0.85 * math.cos(a0), -0.85 * math.cos(a1)), 0.75 + 0.5 * min(math.sin(a0), math.sin(a1)), x + 0.02, max(-0.85 * math.cos(a0), -0.85 * math.cos(a1)), 0.77 + 0.5 * max(math.sin(a0), math.sin(a1)))
    M["brick"].box(-F2 + 0.05, -F2 + 0.05, 0.08, -F2 + 0.55, -F2 + 0.55, 1.7); hip(M["tile"], -F2 + 0.05, -F2 + 0.05, -F2 + 0.55, -F2 + 0.55, 1.7, 0.35, 0.06)
    M["white"].cyl(-F2 + 0.3, -F2 + 0.04, 1.3, 1.31, 0.17, 24) if False else M["white"].box(-F2 + 0.15, -F2 + 0.03, 1.2, -F2 + 0.45, -F2 + 0.05, 1.5)
    M["dark"].box(-F2 + 0.29, -F2 + 0.02, 1.35, -F2 + 0.31, -F2 + 0.03, 1.47)
    for y in (0.95, 1.05): M["metal"].box(-F2, y, 0.08, F2, y + 0.03, 0.11)  # rails
    for k in range(12): M["wood"].box(-F2 + k * 0.2, 0.9, 0.06, -F2 + k * 0.2 + 0.08, 1.12, 0.08)
    return 1.9

def style_warehouse(M, n, H, col, lit):  # ToangTown: a fortified warehouse, sawtooth roof, roller doors, sandbags
    M["metalwall"].box(-F2 + 0.1, -F2 + 0.1, 0, F2 - 0.1, F2 - 0.1, 0.8)
    for k in range(4):
        x = -F2 + 0.1 + k * (FOOT - 0.2) / 4; w = (FOOT - 0.2) / 4
        M["metalroof"].add([(x, -F2 + 0.1, 0.8), (x, F2 - 0.1, 0.8), (x + w, F2 - 0.1, 1.15), (x + w, -F2 + 0.1, 1.15)], [(0, 1, 2, 3)])
        M["roofglass"].add([(x + w, -F2 + 0.1, 0.8), (x + w, F2 - 0.1, 0.8), (x + w, F2 - 0.1, 1.15), (x + w, -F2 + 0.1, 1.15)], [(0, 1, 2, 3)])
    for k in range(3): M["door"].box(-0.9 + k * 0.65, -F2 + 0.06, 0, -0.45 + k * 0.65, -F2 + 0.1, 0.5); M["accent"].box(-0.92 + k * 0.65, -F2 + 0.05, 0.5, -0.43 + k * 0.65, -F2 + 0.1, 0.55)
    for k in range(10): M["sand"].box(-F2 + 0.05 + k * 0.23, -F2 - 0.18, 0, -F2 + 0.25 + k * 0.23, -F2 - 0.02, 0.09); M["sand"].box(-F2 + 0.15 + k * 0.23, -F2 - 0.17, 0.09, -F2 + 0.33 + k * 0.23, -F2 - 0.03, 0.17)
    M["metal"].cyl(F2 - 0.4, F2 - 0.4, 1.15, 1.9, 0.025, 8); M["red"].cyl(F2 - 0.4, F2 - 0.4, 1.9, 1.95, 0.05, 10)
    return 1.95

def style_arcade(M, n, H, col, lit):  # Falling-block puzzle: an arcade hall, block-pattern front, a big marquee
    M["dark"].box(-F2 + 0.1, -F2 + 0.1, 0, F2 - 0.1, F2 - 0.1, 1.0)
    cols = ["#ff4d6d", "#ffd166", "#06d6a0", "#118ab2", "#9b5de5", "#f15bb5"]
    for k in range(48):
        i, j = k % 8, k // 8; c = cols[(i * 3 + j * 5) % 6]; m = mat("blk" + c, c, 0.35, 0, c)
        if "blk" + c not in M: M["blk" + c] = Mesh("blk" + c, m)
        if (i + j) % 3:
            M["blk" + c].box(-F2 + 0.18 + i * 0.27, -F2 + 0.06, 0.15 + j * 0.13, -F2 + 0.42 + i * 0.27, -F2 + 0.1, 0.26 + j * 0.13)
            M["blk" + c].box(F2 - 0.1, -F2 + 0.18 + i * 0.27, 0.15 + j * 0.13, F2 - 0.06, -F2 + 0.42 + i * 0.27, 0.26 + j * 0.13)
            M["blk" + c].box(-F2 + 0.18 + i * 0.27, F2 - 0.1, 0.15 + j * 0.13, -F2 + 0.42 + i * 0.27, F2 - 0.06, 0.26 + j * 0.13)
            M["blk" + c].box(-F2 + 0.06, -F2 + 0.18 + i * 0.27, 0.15 + j * 0.13, -F2 + 0.1, -F2 + 0.42 + i * 0.27, 0.26 + j * 0.13)
    M["accent"].box(-F2 + 0.05, -F2 - 0.05, 1.0, F2 - 0.05, -F2 + 0.15, 1.35); M["neon"].box(-F2 + 0.2, -F2 - 0.07, 1.08, F2 - 0.2, -F2 - 0.05, 1.27)
    M["shopglass"].box(-0.4, -F2 + 0.05, 0, 0.4, -F2 + 0.1, 0.13)
    roof(M, -F2 + 0.1, -F2 + 0.1, F2 - 0.1, F2 - 0.1, 1.0, True, 2)
    return 1.6

def style_bank(M, n, H, col, lit):  # KPI PWA: a counting house with columns, a pediment and steps
    for k in range(3): M["stone"].box(-F2 + k * 0.07, -F2 + k * 0.07, k * 0.06, F2 - k * 0.07, F2 - k * 0.07, (k + 1) * 0.06)
    M["stone2"].box(-F2 + 0.35, -F2 + 0.6, 0.18, F2 - 0.35, F2 - 0.3, 0.95)
    for k in range(6): M["white"].cyl(-F2 + 0.45 + k * 0.3, -F2 + 0.35, 0.18, 0.9, 0.065, 16)
    M["white"].box(-F2 + 0.3, -F2 + 0.22, 0.9, F2 - 0.3, F2 - 0.25, 1.0)
    gable(M["white"], -F2 + 0.3, -F2 + 0.22, F2 - 0.3, F2 - 0.25, 1.0, 0.35, along_x=False, over=0.05)
    M["accent"].box(-0.5, -F2 + 0.2, 0.92, 0.5, -F2 + 0.22, 0.98)
    M["door"].box(-0.18, -F2 + 0.58, 0.18, 0.18, -F2 + 0.6, 0.7)
    return 1.45

def style_ctower(M, n, H, col, lit):  # IVSS: an airfield control tower, round shaft, glass cab, radar
    M["stone"].box(-F2 + 0.2, -F2 + 0.2, 0, F2 - 0.2, F2 - 0.2, 0.45); facade(M, -F2 + 0.2, -F2 + 0.2, F2 - 0.2, F2 - 0.2, 0.0, 0.45, 1, True, set())
    M["white"].cyl(0, 0, 0.45, 2.0, 0.32, 32)
    for k in range(6): M["glass"].box(-0.05, -0.33, 0.6 + k * 0.23, 0.05, -0.31, 0.72 + k * 0.23)
    M["white"].cyl(0, 0, 2.0, 2.08, 0.62, 40); M["cabglass"].cyl(0, 0, 2.08, 2.38, 0.58, 40); M["accent"].cyl(0, 0, 2.38, 2.48, 0.66, 40)
    for k in range(12):
        a = 2 * math.pi * k / 12; M["frame"].box(0.58 * math.cos(a) - 0.015, 0.58 * math.sin(a) - 0.015, 2.08, 0.58 * math.cos(a) + 0.015, 0.58 * math.sin(a) + 0.015, 2.38)
    M["metal"].cyl(0, 0, 2.48, 2.7, 0.03, 8); M["metal"].box(-0.3, -0.04, 2.7, 0.3, 0.04, 2.76); M["red"].cyl(0, 0, 2.76, 2.82, 0.04, 10)
    return 2.85

STYLES = {"core": style_tower, "hayaku": style_lab, "choinao": style_temple, "phetho": style_fort, "doantau": style_station,
          "toangtown": style_warehouse, "falling": style_arcade, "kpi": style_bank, "ivss": style_ctower}

def light(sc, night):
    sun = bpy.data.objects["sun"].data; fill = bpy.data.objects["fill"].data; bg = sc.world.node_tree.nodes["Background"]
    if night:
        sun.energy = 0.35; sun.color = hexc("#9fb6ff")[:3]; fill.energy = 0.12; bg.inputs[1].default_value = 0.12
        for m in bpy.data.materials:
            b = m.node_tree.nodes.get("Principled BSDF") if m.use_nodes else None
            if b and b.inputs["Emission Strength"].default_value > 0: b.inputs["Emission Strength"].default_value = 6.0
        # porch lights at the foot of every building
        for k, (x, y) in enumerate([(0, -F2 - 0.3), (F2 + 0.3, 0), (0, F2 + 0.3), (-F2 - 0.3, 0)]):
            L = bpy.data.lights.new(f"p{k}", "POINT"); L.energy = 18; L.color = hexc("#ffd08a")[:3]; L.shadow_soft_size = 0.3
            o = bpy.data.objects.new(f"p{k}", L); sc.collection.objects.link(o); o.location = (x, y, 0.7)

def build(spec, night):
    sc = reset(); col = spec["colour"]
    root = bpy.data.objects.new("root", None); sc.collection.objects.link(root)
    mats = {"core": mat("core", "#3a3a40", 0.9), "glass": mat("glass", "#4f7fae", 0.06, 0.2), "lit": mat("lit", "#ffd98a", 0.3, 0, "#ffcf70"),
            "shopglass": mat("shopglass", "#f6dca6", 0.2, 0, "#f3c879"), "pier": mat("pier", "#f4e4cc", 0.55), "spandrel": mat("spandrel", "#ead5b6", 0.6),
            "ledge": mat("ledge", "#dcc29c", 0.5), "frame": mat("frame", "#e9dcc6", 0.4), "door": mat("door", "#5a3a1e", 0.6),
            "accent": mat("accent", col, 0.45), "awn2": mat("awn2", "#fff4e2", 0.6), "parapet": mat("parapet", "#efdcc0", 0.6),
            "roofdeck": mat("roofdeck", "#b9ab98", 0.95), "metal": mat("metal", "#cfd3d6", 0.35, 0.6), "dark": mat("dark", "#2e3236", 0.5),
            "wood": mat("wood", "#a0764c", 0.8), "solar": mat("solar", "#1d2b48", 0.15, 0.3), "red": mat("red", "#c8342a", 0.45, 0, "#ff2a1a" if False else None),
            "plinth": mat("plinth", "#d8c3a2", 0.8), "white": mat("white", "#f4f2ee", 0.35), "domeglass": mat("domeglass", "#9fd2f0", 0.05, 0.1),
            "stone": mat("stone", "#cdbb9c", 0.9), "stone2": mat("stone2", "#b9a688", 0.9), "tile": mat("tile", shade_hex(col, 0.75), 0.6),
            "paper": mat("paper", "#fbeed2", 0.7, 0, "#ffd99a"), "gold": mat("gold", "#e2b64a", 0.3, 0.8), "brick": mat("brick", "#b5624a", 0.85),
            "roofglass": mat("roofglass", "#8fb8d8", 0.1, 0.2), "metalwall": mat("metalwall", "#8d9590", 0.5, 0.5), "metalroof": mat("metalroof", "#6f7772", 0.45, 0.6),
            "sand": mat("sand", "#c9b083", 0.95), "neon": mat("neon", col, 0.3, 0, col), "cabglass": mat("cabglass", "#5f9fcf", 0.05, 0.3, "#bfe6ff" if night else None)}
    M = {k: Mesh(k, m) for k, m in mats.items()}
    M["plinth"].box(-F2 - 0.06, -F2 - 0.06, 0, F2 + 0.06, F2 + 0.06, 0.03)
    STYLES[spec["id"]](M, spec["floors"], spec["height"], col, set(spec.get("lit", [])))
    for m in M.values(): m.done(root)
    for o in list(sc.collection.objects):
        if o.type == "MESH" and o.parent is None: o.parent = root
    light(sc, night)
    tag = "night" if night else "noon"
    for k in range(TURNS):
        root.rotation_euler = (0, 0, -2 * math.pi * k / TURNS)
        sc.render.filepath = os.path.join(OUT, f"{spec['id']}-{tag}_{k:02d}.png"); bpy.ops.render.render(write_still=True)

def shade_hex(h, k):
    h = h.lstrip("#"); return "#" + "".join(f"{max(0, min(255, round(int(h[i:i + 2], 16) * k))):02x}" for i in (0, 2, 4))

only = SPEC.get("only")
for s in SPEC["buildings"]:
    if only and s["id"] not in only: continue
    for night in (False, True): build(s, night)
print("DONE styles")
