# High-detail town buildings (the owner, 2026-12-16: "i don't want low poly anymore, change high poly style").
# Each project tower is modelled in real 3D (recessed glass, piers, spandrels, ledges, shop front with awning, setback
# crown, parapet, roof gear) and rendered from 16 turns on a true isometric camera, transparent background, so the 2D
# town can stack them and turn in 22.5 degree steps (the owner's pick: "A. 4 fixed angles (turn 90°)").
# Run: blender -b -P build_town.py -- <out_dir> <spec.json>
import bpy, bmesh, json, math, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
OUT, SPEC = argv[0], json.load(open(argv[1], encoding="utf-8"))
os.makedirs(OUT, exist_ok=True)
FOOT, TURNS, PX = SPEC["foot"], SPEC["turns"], SPEC["px_per_unit"]  # PX: pixels per map unit on screen (T)

def hexc(h, a=1.0):
    h = h.lstrip("#"); r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(r), lin(g), lin(b), a)

def mat(name, col, rough=0.6, metal=0.0, emit=None, spec=0.5):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hexc(col) if isinstance(col, str) else col
    bsdf.inputs["Roughness"].default_value = rough; bsdf.inputs["Metallic"].default_value = metal
    if emit:
        bsdf.inputs["Emission Color"].default_value = hexc(emit); bsdf.inputs["Emission Strength"].default_value = 2.0
    return m

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = SPEC["res"]
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "Standard"
    try:
        sc.eevee.taa_render_samples = 32; sc.eevee.use_shadows = True; sc.eevee.use_raytracing = True
        sc.eevee.fast_gi_method = "GLOBAL_ILLUMINATION"; sc.eevee.use_fast_gi = True
    except Exception: pass
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes["Background"]
    sky = nt.nodes.new("ShaderNodeTexGradient"); ramp = nt.nodes.new("ShaderNodeValToRGB"); tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    ramp.color_ramp.elements[0].color = hexc("#f3d2a8"); ramp.color_ramp.elements[1].color = hexc("#9cc4ee")
    nt.links.new(sep.outputs["Z"], ramp.inputs[0]); nt.links.new(ramp.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.7
    sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 4.6; sun.angle = math.radians(3); sun.color = hexc("#fff1dc")[:3]
    so = bpy.data.objects.new("sun", sun); sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(48), 0, math.radians(-62))
    fill = bpy.data.lights.new("fill", "SUN"); fill.energy = 0.35; fill.color = hexc("#cfe0ff")[:3]
    fo = bpy.data.objects.new("fill", fill); sc.collection.objects.link(fo); fo.rotation_euler = (math.radians(60), 0, math.radians(150))
    # true isometric camera: map (x, y) -> Blender (x, -y); camera on (1, -1, 1)
    cam = bpy.data.cameras.new("cam"); cam.type = "ORTHO"; cam.ortho_scale = SPEC["res"] / (PX / 0.81650)
    co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
    co.location = (20, -20, 20); co.rotation_euler = (Vector((0, 0, 0)) - co.location).to_track_quat("-Z", "Y").to_euler()
    cam.shift_y = SPEC["shift_y"]
    return sc

class Mesh:
    """One mesh per material; boxes are added with bmesh (fast for thousands of parts)."""
    def __init__(self, name, material):
        self.bm = bmesh.new(); self.name = name; self.mat = material
    def box(self, x0, y0, z0, x1, y1, z1):
        vs = [self.bm.verts.new(v) for v in [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]]
        for f in [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]:
            self.bm.faces.new([vs[i] for i in f])
    def slab(self, pts, th):
        """A thin sloped slab from 4 top corners (an awning stripe), th thick."""
        top = [self.bm.verts.new(v) for v in pts]; bot = [self.bm.verts.new((v[0], v[1], v[2] - th)) for v in pts]
        self.bm.faces.new(top); self.bm.faces.new(list(reversed(bot)))
        for i in range(4):
            j = (i + 1) % 4; self.bm.faces.new([top[i], bot[i], bot[j], top[j]])
    def cyl(self, cx, cy, z0, z1, r, seg=20):
        bmesh.ops.create_cone(self.bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=z1 - z0,
                              matrix=__import__("mathutils").Matrix.Translation((cx, cy, (z0 + z1) / 2)))
    def done(self, parent):
        me = bpy.data.meshes.new(self.name); self.bm.to_mesh(me); self.bm.free()
        ob = bpy.data.objects.new(self.name, me); ob.data.materials.append(self.mat); bpy.context.scene.collection.objects.link(ob)
        ob.parent = parent
        for p in me.polygons: p.use_smooth = False
        return ob

def facade(M, x0, y0, x1, y1, z0, z1, storeys, shop, lit):
    """Walls as real parts: piers between windows, spandrel bands, recessed glass, sills, a ledge per floor."""
    fh = (z1 - z0) / storeys
    sides = [((x0, y0), (x1, y0), (0, -1)), ((x1, y0), (x1, y1), (1, 0)), ((x1, y1), (x0, y1), (0, 1)), ((x0, y1), (x0, y0), (-1, 0))]
    M["core"].box(x0 + 0.04, y0 + 0.04, z0, x1 - 0.04, y1 - 0.04, z1)  # the inner block behind the glass
    for (a, b, n) in sides:
        L = math.hypot(b[0] - a[0], b[1] - a[1]); ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        cols = max(3, round(L * 2.6)); gw = L / cols
        def P(u, d):  # point u along the side, d out from the wall
            return a[0] + ux * u + n[0] * d, a[1] + uy * u + n[1] * d
        def bx(m, u0, u1, d0, d1, za, zb):
            p0, p1 = P(u0, d0), P(u1, d1); m.box(min(p0[0], p1[0]), min(p0[1], p1[1]), za, max(p0[0], p1[0]), max(p0[1], p1[1]), zb)
        for r in range(storeys):
            za = z0 + r * fh
            if shop and r == 0:
                bx(M["shopglass"], 0.05, L - 0.05, 0.0, 0.02, za, za + fh * 0.8)
                for k in range(7):
                    u = 0.05 + k * (L - 0.1) / 6; bx(M["accent"], u - 0.02, u + 0.02, 0.0, 0.05, za, za + fh * 0.8)
                bx(M["door"], L / 2 - 0.16, L / 2 + 0.16, 0.0, 0.05, za, za + fh * 0.66)
                bx(M["accent"], -0.02, L + 0.02, 0.0, 0.09, za + fh * 0.8, za + fh * 0.97)  # sign band
                # awning: a sloped canopy over the shop windows, one stripe per slab, two tones
                zt, zb, d = za + fh * 0.79, za + fh * 0.66, 0.26
                for k in range(10):
                    u0 = 0.1 + k * (L - 0.2) / 10; u1 = u0 + (L - 0.2) / 10; mm = M["accent"] if k % 2 == 0 else M["awn2"]
                    p = lambda u, dd, z: (*P(u, dd), z)
                    M_ = mm; M_.slab([p(u0, 0.03, zt), p(u1, 0.03, zt), p(u1, d, zb), p(u0, d, zb)], 0.015)
                continue
            bx(M["spandrel"], -0.01, L + 0.01, 0.0, 0.06, za, za + fh * 0.2)          # band below the windows
            bx(M["ledge"], -0.03, L + 0.03, 0.0, 0.1, za + fh * 0.17, za + fh * 0.22)  # sill ledge
            bx(M["spandrel"], -0.01, L + 0.01, 0.0, 0.06, za + fh * 0.9, za + fh)     # head band
            for k in range(cols + 1):
                u = k * gw; w = 0.05 if 0 < k < cols else 0.08
                bx(M["pier"], u - w, u + w, 0.0, 0.07, za + fh * 0.2, za + fh * 0.9)
            for k in range(cols):
                u0, u1 = k * gw + 0.05, (k + 1) * gw - 0.05
                bx(M["lit"] if lit and r in lit else M["glass"], u0, u1, 0.0, 0.015, za + fh * 0.22, za + fh * 0.9)
                bx(M["frame"], (u0 + u1) / 2 - 0.008, (u0 + u1) / 2 + 0.008, 0.0, 0.03, za + fh * 0.22, za + fh * 0.9)  # mullion
                bx(M["frame"], u0, u1, 0.0, 0.03, za + fh * 0.6, za + fh * 0.62)  # transom

def roof(M, x0, y0, x1, y1, z, gear, seed):
    M["roofdeck"].box(x0 + 0.04, y0 + 0.04, z, x1 - 0.04, y1 - 0.04, z + 0.05)
    t, h = 0.07, 0.16
    for (a0, b0, a1, b1) in [(x0, y0, x1, y0 + t), (x0, y1 - t, x1, y1), (x0, y0, x0 + t, y1), (x1 - t, y0, x1, y1)]:
        M["parapet"].box(a0, b0, z, a1, b1, z + h); M["accent"].box(a0 - 0.015, b0 - 0.015, z + h, a1 + 0.015, b1 + 0.015, z + h + 0.035)
    if not gear: return
    w = x1 - x0
    # stair house with a door
    M["parapet"].box(x0 + w * 0.12, y0 + w * 0.6, z, x0 + w * 0.36, y0 + w * 0.86, z + 0.32); M["accent"].box(x0 + w * 0.11, y0 + w * 0.59, z + 0.32, x0 + w * 0.37, y0 + w * 0.87, z + 0.35)
    M["door"].box(x0 + w * 0.18, y0 + w * 0.585, z, x0 + w * 0.3, y0 + w * 0.6, z + 0.24)
    # air units with fan drums
    for k in range(3):
        ax = x0 + w * (0.5 + k * 0.14); ay = y0 + w * 0.16
        M["metal"].box(ax, ay, z + 0.05, ax + w * 0.11, ay + w * 0.18, z + 0.16); M["dark"].cyl(ax + w * 0.055, ay + w * 0.09, z + 0.16, z + 0.17, w * 0.04)
    # water tank on legs with a cone top
    tx, ty = x0 + w * 0.72, y0 + w * 0.66
    for dx, dy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
        M["wood"].box(tx + dx * w * 0.06 - 0.012, ty + dy * w * 0.06 - 0.012, z + 0.05, tx + dx * w * 0.06 + 0.012, ty + dy * w * 0.06 + 0.012, z + 0.3)
    M["wood"].cyl(tx, ty, z + 0.3, z + 0.55, w * 0.09); M["metal"].cyl(tx, ty, z + 0.55, z + 0.57, w * 0.095)
    # solar panels, tilted rows
    for k in range(3):
        px0 = x0 + w * 0.45 + k * w * 0.0; py0 = y0 + w * (0.42 + k * 0.08)
        M["solar"].box(px0, py0, z + 0.08, px0 + w * 0.2, py0 + w * 0.05, z + 0.1 + k * 0.0)
    # antenna mast with a red tip
    M["metal"].cyl(x0 + w * 0.2, y0 + w * 0.25, z + 0.05, z + min(1.2, w * 0.55), 0.015, 8)
    M["red"].cyl(x0 + w * 0.2, y0 + w * 0.25, z + min(1.2, w * 0.55), z + min(1.2, w * 0.55) + 0.04, 0.03, 10)

def building(spec):
    sc = reset()
    col = spec["colour"]
    root = bpy.data.objects.new("root", None); sc.collection.objects.link(root)
    M = {k: Mesh(k, m) for k, m in {
        "core": mat("core", "#3a3a40", 0.9), "glass": mat("glass", "#4f7fae", 0.06, 0.2), "lit": mat("lit", "#ffd98a", 0.3, 0, "#ffcf70"),
        "shopglass": mat("shopglass", "#f6dca6", 0.2, 0, "#f3c879"), "pier": mat("pier", "#f4e4cc", 0.55), "spandrel": mat("spandrel", "#ead5b6", 0.6),
        "ledge": mat("ledge", "#dcc29c", 0.5), "frame": mat("frame", "#e9dcc6", 0.4), "door": mat("door", "#5a3a1e", 0.6),
        "accent": mat("accent", col, 0.45), "awn2": mat("awn2", "#fff4e2", 0.6), "parapet": mat("parapet", "#efdcc0", 0.6),
        "roofdeck": mat("roofdeck", "#b9ab98", 0.95), "metal": mat("metal", "#cfd3d6", 0.35, 0.6), "dark": mat("dark", "#2e3236", 0.5),
        "wood": mat("wood", "#a0764c", 0.8), "solar": mat("solar", "#1d2b48", 0.15, 0.3), "red": mat("red", "#ff3b2f", 0.3, 0, "#ff2a1a"),
        "plinth": mat("plinth", "#d8c3a2", 0.8)}.items()}
    f, H, n = FOOT, spec["height"], spec["floors"]
    x0, y0, x1, y1 = -f / 2, -f / 2, f / 2, f / 2
    M["plinth"].box(x0 - 0.06, y0 - 0.06, 0, x1 + 0.06, y1 + 0.06, 0.03)
    lit = set(spec.get("lit", []))
    if n >= 6:
        cut = round(n * 0.65); h1 = H * cut / n; ins = 0.32
        facade(M, x0, y0, x1, y1, 0.03, h1, cut, True, lit); roof(M, x0, y0, x1, y1, h1, False, 0)
        facade(M, x0 + ins, y0 + ins, x1 - ins, y1 - ins, h1 + 0.05, H, n - cut, False, {r - cut for r in lit})
        roof(M, x0 + ins, y0 + ins, x1 - ins, y1 - ins, H, True, 1)
    else:
        facade(M, x0, y0, x1, y1, 0.03, H, max(2, n + 1), True, {r + 1 for r in lit}); roof(M, x0, y0, x1, y1, H, True, 0)
    for m in M.values(): m.done(root)
    for k in range(TURNS):
        th = 2 * math.pi * k / TURNS
        root.rotation_euler = (0, 0, -th)  # the 2D town turns map points by +th; in Blender (x, -y) that is -th
        sc.render.filepath = os.path.join(OUT, f"{spec['id']}_{k:02d}.png")
        bpy.ops.render.render(write_still=True)

for s in SPEC["buildings"]:
    building(s)
print("DONE", len(SPEC["buildings"]) * TURNS)
