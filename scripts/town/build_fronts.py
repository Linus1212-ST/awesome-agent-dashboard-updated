# High-detail house fronts for the floors map (the owner, 2026-12-17, question 21d4a043: "look ok but I want high poly
# style with very detail building, not just blank like this, redo all building with more details and better effect").
# Each house front is modelled in 3D (bevelled parts, real frames, stone, bricks, tiles, rooms behind the glass, lamps)
# and rendered straight from the front (orthographic), noon and night, in three pieces the page stacks:
#   crown  : the roof of the house                     (one picture, scaled to the house width)
#   storey : one floor = outer piers + 3 bays          (sliced into 9 parts; the bay tiles, the piers tile up and down)
#            three states: idle (glass, room dark), work (light on, robots at the desks), closed (blinds down)
#   base   : the ground floor with the door, sign plates, lamps and the street
# Run: blender -b -P build_fronts.py -- <out_dir> [house ...]
import bpy, bmesh, math, sys, os, json, random
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0]
ONLY = set(argv[1:])
os.makedirs(OUT, exist_ok=True)
PPU = 200                       # pixels per unit in the render (the page shows it at half: 100 px per unit)
B = 2.8                         # bay width
Z_SILL, Z_HEAD, H = 0.35, 1.55, 1.8   # storey: slab + sill below 0.35, glass 0.35..1.55, head band to 1.8
SAMPLES = int(os.environ.get("FM_SAMPLES", "96"))

# ------------------------------------------------------------------ materials
def lin(c): return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def hexc(h, a=1.0):
    h = h.lstrip("#"); h = "".join(c * 2 for c in h) if len(h) == 3 else h
    return (*(lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)), a)

MATS = {}
def mat(name, col, rough=0.6, metal=0.0, emit=None, es=3.0, kind=None, col2=None, scale=1.0, bump=0.0):
    """A principled material; kind adds a procedural pattern: brick, block, noise, corr (corrugated), flute, tile."""
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    b.inputs["Base Color"].default_value = hexc(col)
    if emit: b.inputs["Emission Color"].default_value = hexc(emit); b.inputs["Emission Strength"].default_value = es
    if kind:
        tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); L.new(tc.outputs["Object"], mp.inputs[0])
        mp.inputs["Scale"].default_value = (scale, scale, scale)
        c2 = hexc(col2 or col)
        if kind == "brick":
            t = N.new("ShaderNodeTexBrick"); L.new(mp.outputs[0], t.inputs[0]); t.offset = 0.5
            # a brick course is 0.075 high, 0.225 wide: 16 courses make one glass height, so piers tile up and down
            mp.inputs["Rotation"].default_value = (math.pi / 2, 0, 0)
            t.inputs["Scale"].default_value = 1.0; t.inputs["Brick Width"].default_value = 0.225; t.inputs["Row Height"].default_value = 0.075
            t.inputs["Mortar Size"].default_value = 0.008; t.inputs["Color1"].default_value = hexc(col); t.inputs["Color2"].default_value = c2
            t.inputs["Mortar"].default_value = hexc("#d9cbb5"); L.new(t.outputs["Color"], b.inputs["Base Color"])
            bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; L.new(t.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs[0], b.inputs["Normal"])
        elif kind in ("noise", "block", "tile", "corr", "flute"):
            nz = N.new("ShaderNodeTexNoise"); L.new(mp.outputs[0], nz.inputs[0]); nz.inputs["Scale"].default_value = 6.0
            nz.inputs["Detail"].default_value = 6.0
            mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(nz.outputs["Fac"], mx.inputs[0])
            mx.inputs[6].default_value = hexc(col); mx.inputs[7].default_value = c2; L.new(mx.outputs[2], b.inputs["Base Color"])
            bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump or 0.15
            if kind == "corr":
                w = N.new("ShaderNodeTexWave"); L.new(mp.outputs[0], w.inputs[0]); w.wave_type = "BANDS"; w.bands_direction = "X"
                w.inputs["Scale"].default_value = 3.0; L.new(w.outputs["Fac"], bp.inputs["Height"]); bp.inputs["Strength"].default_value = 0.9
            else:
                L.new(nz.outputs["Fac"], bp.inputs["Height"])
            L.new(bp.outputs[0], b.inputs["Normal"])
    MATS[name] = m; return m

def glass_mat(name, tint="#cfe3f2", refl=0.32):
    """Window glass: mostly see-through, part mirror (shows the sky and the city across the street)."""
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links
    N.remove(N["Principled BSDF"]); out = N["Material Output"]
    tr = N.new("ShaderNodeBsdfTransparent"); tr.inputs[0].default_value = hexc(tint)
    gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.03
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = 0.2
    ad = N.new("ShaderNodeMath"); ad.operation = "ADD"; ad.inputs[1].default_value = refl; L.new(lw.outputs["Fresnel"], ad.inputs[0])
    mx = N.new("ShaderNodeMixShader"); L.new(ad.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(gl.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs[0]); MATS[name] = m; return m

# ------------------------------------------------------------------ geometry (x across, z up, d = out from the wall, toward the camera)
class Part:
    def __init__(self, m, bevel=0.012):
        self.bm = bmesh.new(); self.m = m; self.bevel = bevel
    def box(self, x0, x1, z0, z1, d0, d1):
        if x1 < x0: x0, x1 = x1, x0
        if z1 < z0: z0, z1 = z1, z0
        if d1 < d0: d0, d1 = d1, d0
        y0, y1 = -d1, -d0
        vs = [self.bm.verts.new(v) for v in [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]]
        for f in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]: self.bm.faces.new([vs[i] for i in f])
    def cyl(self, x, d, z0, z1, r, seg=32, r2=None):  # upright; r2 makes a cone
        g = bmesh.ops.create_cone(self.bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=z1 - z0,
                              matrix=Matrix.Translation((x, -d, (z0 + z1) / 2)))
        self._smooth(g)
    def _smooth(self, g):
        for v in g["verts"]:
            for f in v.link_faces:
                if len(f.verts) == 4: f.smooth = True
    def cylx(self, x0, x1, d, z, r, seg=24):  # lying along x
        self._smooth(bmesh.ops.create_cone(self.bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=x1 - x0,
                              matrix=Matrix.Translation(((x0 + x1) / 2, -d, z)) @ Matrix.Rotation(math.pi / 2, 4, "Y")))
    def ball(self, x, d, z, r, sx=1, sy=1, sz=1, seg=24):
        g = bmesh.ops.create_uvsphere(self.bm, u_segments=seg, v_segments=seg // 2, radius=r,
                                  matrix=Matrix.Translation((x, -d, z)) @ Matrix.Diagonal((sx, sy, sz, 1)))
        for v in g["verts"]:
            for f in v.link_faces: f.smooth = True
    def prism(self, pts, d0, d1):  # a flat shape in x,z pushed out between d0 and d1
        a = [self.bm.verts.new((x, -d0, z)) for x, z in pts]; b = [self.bm.verts.new((x, -d1, z)) for x, z in pts]
        self.bm.faces.new(a); self.bm.faces.new(list(reversed(b))); n = len(pts)
        for i in range(n):
            j = (i + 1) % n; self.bm.faces.new([a[i], a[j], b[j], b[i]])
    def poly(self, vs, fs):
        v = [self.bm.verts.new(p) for p in vs]
        for f in fs: self.bm.faces.new([v[i] for i in f])
    def done(self, name):
        me = bpy.data.meshes.new(name); self.bm.to_mesh(me); self.bm.free()
        if not me.polygons: return None
        ob = bpy.data.objects.new(name, me); ob.data.materials.append(self.m); bpy.context.scene.collection.objects.link(ob)
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        if self.bevel:
            mod = ob.modifiers.new("bv", "BEVEL"); mod.width = self.bevel; mod.segments = 2; mod.limit_method = "ANGLE"
            mod.harden_normals = False
        return ob

class Kit(dict):
    """One Part per material; P('name') returns it."""
    def __call__(self, key, bevel=0.012):
        if key not in self: self[key] = Part(MATS[key], bevel)
        return self[key]
    def finish(self):
        for k, p in self.items(): p.done(k)

def stadium(a, b, z0, z1, r, seg=8):
    """A rectangle with round corners (radius r), counter-clockwise."""
    c = [(b - r, z0 + r, -math.pi / 2), (b - r, z1 - r, 0), (a + r, z1 - r, math.pi / 2), (a + r, z0 + r, math.pi)]
    return [(cx + r * math.cos(t0 + math.pi / 2 * i / seg), cz + r * math.sin(t0 + math.pi / 2 * i / seg)) for cx, cz, t0 in c for i in range(seg + 1)]

def inside(h, x, z, grow):
    """h = (a, b, z0, zs): an arched opening; is (x, z) inside it, grown by grow?"""
    a, b, z0, zs = h; r = (b - a) / 2 + grow; c = (a + b) / 2
    if z < z0 or abs(x - c) > r: return False
    return z <= zs or (x - c) ** 2 + (z - zs) ** 2 <= r * r

def arch_pts(x0, x1, z0, zs, seg=16):
    """An arched opening: straight sides up to zs, a half circle on top."""
    r = (x1 - x0) / 2; cx = (x0 + x1) / 2
    return [(x0, z0), (x1, z0)] + [(cx + r * math.cos(math.pi * i / seg), zs + r * math.sin(math.pi * i / seg)) for i in range(seg + 1)]

# ------------------------------------------------------------------ scene, light, camera
def scene(night):
    bpy.ops.wm.read_factory_settings(use_empty=True); MATS.clear()
    sc = bpy.context.scene; sc.render.engine = "CYCLES"
    pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "CUDA"; pr.get_devices()
    for d in pr.devices: d.use = d.type == "CUDA"
    sc.cycles.device = "GPU"; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6; sc.cycles.transparent_max_bounces = 12
    sc.render.film_transparent = True; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = hexc("#0d1424" if night else "#b9d4ee"); bg.inputs[1].default_value = 0.08 if night else 0.9
    sun = bpy.data.lights.new("sun", "SUN"); so = bpy.data.objects.new("sun", sun); sc.collection.objects.link(so)
    sun.energy = 0.5 if night else 4.2; sun.angle = math.radians(2.5); sun.color = hexc("#9fb6ff" if night else "#fff0d8")[:3]
    so.rotation_euler = (Vector((0, 0, 0)) - Vector((-0.7, -0.55, 1.0))).to_track_quat("-Z", "Y").to_euler()
    # the street across: sky card + far buildings behind the camera, seen only in the glass
    k = Kit(); mat("card", "#000000", emit="#16213c" if night else "#cfe6fb", es=1.0 if night else 1.4)
    mat("cloud", "#000000", emit="#ffffff", es=1.6); mat("far", "#2a3346" if night else "#8aa3bd", 0.8)
    mat("farwin", "#000000", emit="#ffcf7a", es=1.2)
    k("card", 0).box(-60, 60, -20, 40, 40, 40.1)
    rnd = random.Random(7)
    if not night:
        for i in range(40): k("cloud", 0).ball(rnd.uniform(-20, 20), 39, rnd.uniform(1.8, 6), rnd.uniform(0.3, 0.8), 2.4, 0.2, 0.7, 12)
    x = -22.0
    while x < 22:
        wdt = rnd.uniform(1.2, 2.6); h = rnd.uniform(0.6, 2.4); k("far", 0).box(x, x + wdt, -5, h, 30, 31)
        if night:
            for zz in [z / 10 for z in range(-2, int(h * 10) - 1, 3)]:
                for xx in [x + 0.15 + 0.3 * j for j in range(int((wdt - 0.2) / 0.3))]:
                    if rnd.random() < 0.12: k("farwin", 0).box(xx, xx + 0.12, zz, zz + 0.14, 29.9, 30)
        x += wdt + rnd.uniform(0.1, 0.6)
    k.finish()
    for o in sc.objects:
        if o.type == "MESH": o.visible_camera = False; o.visible_shadow = False
    return sc

def camera(sc, x0, x1, z0, z1):
    cam = bpy.data.cameras.new("cam"); cam.type = "ORTHO"; co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
    w, h = x1 - x0, z1 - z0; cam.ortho_scale = max(w, h); co.location = ((x0 + x1) / 2, -20, (z0 + z1) / 2)
    co.rotation_euler = (math.pi / 2, 0, 0); cam.clip_end = 100
    sc.render.resolution_x = round(w * PPU); sc.render.resolution_y = round(h * PPU); sc.render.resolution_percentage = 100

def lamp(sc, x, d, z, energy, col="#ffcf8a", size=0.15, kind="POINT"):
    L = bpy.data.lights.new("l", kind); L.energy = energy; L.color = hexc(col)[:3]; L.shadow_soft_size = size
    o = bpy.data.objects.new("l", L); sc.collection.objects.link(o); o.location = (x, -d, z); return o

def area(sc, x, d, z, sx, sy, energy, col="#ffd9a0", down=True):
    L = bpy.data.lights.new("a", "AREA"); L.shape = "RECTANGLE"; L.size = sx; L.size_y = sy; L.energy = energy; L.color = hexc(col)[:3]
    o = bpy.data.objects.new("a", L); sc.collection.objects.link(o); o.location = (x, -d, z)
    o.rotation_euler = (0, 0, 0) if down else (math.pi / 2, 0, 0)
    return o

# ------------------------------------------------------------------ the room behind each window
def room(sc, k, x0, x1, z0, z1, state, accent, night):
    """A small office behind the glass. work: lights on, robots at desks with lit screens; idle: lights off; closed: blinds."""
    mat("rwall", "#d8d2c6", 0.8); mat("rfloor", "#6b5a4a", 0.5); mat("rdesk", "#a7835e", 0.5); mat("rleg", "#3a3d42", 0.4, 0.6)
    mat("rscr", "#10151c", 0.2, emit=accent if state == "work" else None, es=2.5); mat("robot", "#f4f6f8", 0.25)
    mat("reye", "#000000", emit="#5fd0ff", es=6.0); mat("rplant", "#3f8a4a", 0.7); mat("rpot", "#c0703f", 0.6)
    mat("rlight", "#ffffff", 0.3, emit="#ffe2b0" if state == "work" else None, es=8.0 if state == "work" else 0)
    mat("blind", "#efe6d6", 0.7)
    D0, D1 = -0.02, -1.1   # room depth behind the wall plane
    k("rwall", 0).box(x0, x1, z0, z1, D1 - 0.05, D1)
    k("rfloor", 0).box(x0, x1, z0 - 0.05, z0, D0, D1)
    k("rwall", 0).box(x0, x1, z1, z1 + 0.05, D0, D1)
    w = x1 - x0
    for i in range(max(1, int(w / 0.9))):
        cx = x0 + (i + 0.5) * w / max(1, int(w / 0.9))
        k("rlight", 0.004).box(cx - 0.3, cx + 0.3, z1 - 0.03, z1, -0.4, -0.6)
        if state == "closed": continue
        # a desk, a screen and a white floating robot (EVE style)
        k("rdesk").box(cx - 0.32, cx + 0.32, z0 + 0.42, z0 + 0.46, -0.45, -0.8)
        for lx in (cx - 0.29, cx + 0.29): k("rleg", 0.004).box(lx - 0.015, lx + 0.015, z0, z0 + 0.42, -0.5, -0.53)
        k("rscr", 0.006).box(cx - 0.2, cx + 0.2, z0 + 0.5, z0 + 0.74, -0.75, -0.77)
        k("rleg", 0.003).box(cx - 0.02, cx + 0.02, z0 + 0.46, z0 + 0.5, -0.75, -0.77)
        if state == "work":
            rx = cx + (0.18 if i % 2 else -0.18)
            k("robot", 0).ball(rx, -0.35, z0 + 0.62, 0.11, 1, 1, 1.45)
            k("robot", 0).ball(rx, -0.35, z0 + 0.84, 0.085, 1.25, 1, 0.8)
            k("reye", 0).box(rx - 0.05, rx + 0.05, z0 + 0.83, z0 + 0.86, 0.22, 0.225) if False else None
            k("reye", 0).ball(rx - 0.035, -0.268, z0 + 0.845, 0.016, 1.4, 0.5, 1); k("reye", 0).ball(rx + 0.035, -0.268, z0 + 0.845, 0.016, 1.4, 0.5, 1)
        if i % 2 == 0:
            px = x0 + 0.12 if i == 0 else cx - 0.42
            k("rpot", 0.005).cyl(px, -0.4, z0, z0 + 0.16, 0.07, 16); k("rplant", 0).ball(px, -0.4, z0 + 0.3, 0.13, 1, 1, 1.2, 14)
    if state == "closed":
        n = int((z1 - z0) / 0.045)
        for j in range(n): k("blind", 0.004).box(x0, x1, z0 + j * 0.045, z0 + j * 0.045 + 0.036, -0.05, -0.07)
    if state == "work":
        area(sc, (x0 + x1) / 2, -0.5, z1 - 0.06, w * 0.9, 0.5, (90 if night else 60) * w, "#ffd59a")
    elif night:
        area(sc, (x0 + x1) / 2, -0.5, z1 - 0.06, w * 0.9, 0.5, 2.0 * w, "#7d8fb8")

# ------------------------------------------------------------------ house styles
# every style gives: P (outer pier width), mats(night), pier(k, x0, x1, z0, z1, side), bay(k, x0, x1) glass frame,
# head(k, x0, x1) band 1.55..1.8, slab(k, x0, x1) 0..0.35, crown(k, sc, W) above z=0, base(k, sc, W) below z=0.
STY = {}
def style(name):
    def f(c): STY[name] = c(); return c
    return f

def frame_grid(k, fm, x0, x1, z0, z1, cols=3, tr=0.7, t=0.05, depth=0.06):
    """A window frame with mullions and a transom, set in the opening."""
    k(fm, 0.006).box(x0, x1, z0, z0 + t, -0.0, depth); k(fm, 0.006).box(x0, x1, z1 - t, z1, 0, depth)
    k(fm, 0.006).box(x0, x0 + t, z0, z1, 0, depth); k(fm, 0.006).box(x1 - t, x1, z0, z1, 0, depth)
    for i in range(1, cols):
        x = x0 + (x1 - x0) * i / cols; k(fm, 0.005).box(x - t * 0.4, x + t * 0.4, z0, z1, 0, depth * 0.8)
    if tr: zt = z0 + (z1 - z0) * tr; k(fm, 0.005).box(x0, x1, zt - t * 0.35, zt + t * 0.35, 0, depth * 0.8)

class Style:
    P = 0.5; accent = "#1e7be0"; glass = "#cfe3f2"; nb = 4; nb_base = None; back = "#d9c09a"
    def mats(self, night): pass
    def opening(self, x0, x1): return (x0 + 0.1, x1 - 0.1)   # glass span inside one bay
    def interior(self): return True

@style("core")
class Core(Style):
    # the company tower: tan stone piers with fluted pilasters, bronze window frames, concrete slab with a nosing,
    # spandrel with a sunk panel; crown: cornice with dentils, parapet, roof gear; base: lobby with a canopy
    P = 0.5; accent = "#1e7be0"; nb = 3; nb_base = 4   # the crown sits on the narrower upper block (setback)
    def mats(self, night):
        mat("stone", "#e8cfa6", 0.75, kind="noise", col2="#d9bc8f", scale=1.0); mat("stone2", "#d7b98b", 0.8, kind="noise", col2="#c7a676")
        mat("conc", "#d9d2c4", 0.85, kind="noise", col2="#bfb6a5", scale=2); mat("bronze", "#5b4a39", 0.35, 0.8)
        mat("spand", "#cdb48c", 0.7, kind="noise", col2="#bba175"); mat("accent", self.accent, 0.4); mat("metal", "#c4c8cc", 0.35, 0.8)
        mat("dark", "#2b2e33", 0.6); mat("tank", "#a86c3b", 0.6, kind="noise", col2="#8a5530")
    def pier(self, k, x0, x1, z0, z1, outer):
        k("stone").box(x0, x1, z0, z1, 0, 0.16 if outer else 0.1)
        w = x1 - x0; n = 3 if outer else 1
        for i in range(n):  # flutes: thin raised strips
            x = x0 + w * (i + 1) / (n + 1); k("stone2", 0.006).box(x - 0.025, x + 0.025, z0, z1, 0.16 if outer else 0.1, 0.18 if outer else 0.12)
    def bay(self, k, x0, x1):
        k("spand").box(x0, x1, Z_SILL - 0.0, Z_SILL + 0.02, 0, 0.04)
        k("stone2", 0.006).box(x0, x0 + 0.09, Z_SILL, Z_HEAD, 0, 0.05); k("stone2", 0.006).box(x1 - 0.09, x1, Z_SILL, Z_HEAD, 0, 0.05)
        frame_grid(k, "bronze", x0 + 0.08, x1 - 0.08, Z_SILL + 0.02, Z_HEAD, 3, 0.74)
    def head(self, k, x0, x1):
        k("spand").box(x0, x1, Z_HEAD, H, 0, 0.08)
        k("stone2", 0.006).box(x0 + 0.1, x1 - 0.1, Z_HEAD + 0.06, H - 0.06, 0.08, 0.1)
        k("stone", 0.006).box(x0 + 0.16, x1 - 0.16, Z_HEAD + 0.09, H - 0.09, 0.07, 0.085)
    def slab(self, k, x0, x1):
        k("conc").box(x0, x1, 0, 0.2, 0, 0.22); k("conc", 0.02).box(x0, x1, 0.17, 0.22, 0.0, 0.25)   # nosing
        k("stone2").box(x0, x1, 0.2, Z_SILL, 0, 0.07); k("stone", 0.008).box(x0, x1, Z_SILL - 0.04, Z_SILL, 0, 0.13)  # sill
    def crown(self, k, sc, W, night, gear=True):
        x0, x1 = -W / 2, W / 2
        k("conc").box(x0 - 0.1, x1 + 0.1, 0, 0.14, 0, 0.3)
        for i in range(int(W / 0.16)):  # dentils
            x = x0 + 0.04 + i * 0.16; k("stone2", 0.005).box(x, x + 0.08, 0.14, 0.22, 0.12, 0.26)
        k("stone").box(x0 - 0.15, x1 + 0.15, 0.22, 0.42, 0, 0.36); k("stone2", 0.01).box(x0 - 0.2, x1 + 0.2, 0.42, 0.48, 0, 0.4)
        k("stone").box(x0, x1, 0.48, 0.95, 0, 0.12)   # parapet
        k("accent", 0.01).box(x0, x1, 0.95, 1.02, 0, 0.16)
        if not gear:   # setback terrace: the upper block's wall rises behind the parapet
            k("stone", 0).box(-W / 2 + 1.4, W / 2 - 1.4, 0.95, 1.25, -1.0, -0.6); return
        for i in range(3):  # air units with grills
            x = -2.2 + i * 1.0; k("metal").box(x, x + 0.8, 1.02, 1.5, -0.6, -0.1)
            for j in range(7): k("dark", 0.003).box(x + 0.06 + j * 0.1, x + 0.1 + j * 0.1, 1.1, 1.42, -0.1, -0.08)
            k("dark", 0.01).cyl(x + 0.4, -0.35, 1.5, 1.56, 0.25, 32)
        k("tank").cyl(2.3, -0.4, 1.4, 2.4, 0.45, 40); k("tank", 0.02).cyl(2.3, -0.4, 2.4, 2.65, 0.47, 40, 0.05)
        for dx in (-0.35, 0.35): k("metal", 0.005).box(2.3 + dx - 0.03, 2.3 + dx + 0.03, 1.02, 1.4, 0.0, 0.06)
        k("metal", 0.004).cyl(-3.4, -0.3, 1.02, 3.0, 0.025, 12); k("accent", 0).ball(-3.4, -0.3, 3.0, 0.06)
        if night: mat("lamp", "#000", emit="#ff3b2f", es=25); k("lamp", 0).ball(-3.4, -0.3, 3.0, 0.05)
    def base(self, k, sc, W, night):
        x0, x1 = -W / 2, W / 2; top = 0.0; g = -2.6
        k("stone2").box(x0, x1, -0.8, top, 0, 0.12)
        for x in (x0, x1 - 0.5): self.pier(k, x, x + 0.5, g + 0.3, top, True)
        k("conc").box(x0, x1, -0.3, 0, 0, 0.24)
        # sign band across the front (the page writes the name and level on the two plates)
        k("accent", 0.01).box(x0 + 0.5, x1 - 0.5, -0.75, -0.3, 0, 0.2)
        mat("plate", "#fbf4e6", 0.5); k("plate", 0.01).box(x0 + 0.9, -1.4, -0.68, -0.37, 0.2, 0.22); k("plate", 0.01).box(1.4, x1 - 0.9, -0.68, -0.37, 0.2, 0.22)
        SIGNS.extend([(x0 + 0.9, -1.4, -0.68, -0.37), (1.4, x1 - 0.9, -0.68, -0.37)])
        # glass lobby with a revolving door and a canopy
        frame_grid(k, "bronze", x0 + 0.6, x1 - 0.6, g + 0.35, -0.8, 8, 0.8)
        k("glassL", 0).box(x0 + 0.6, x1 - 0.6, g + 0.35, -0.8, -0.01, 0.0)
        k("bronze", 0.01).cyl(0, 0.1, g + 0.35, g + 0.42, 0.55, 48); k("bronze", 0.01).cyl(0, 0.1, -1.05, -0.95, 0.55, 48); k("glassL", 0).cyl(0, 0.1, g + 0.42, -1.05, 0.53, 48)
        for i in range(4): a = math.pi * i / 4; k("bronze", 0.004).box(0.52 * math.cos(a) - 0.02, 0.52 * math.cos(a) + 0.02, g + 0.42, -1.05, 0.1 - 0.52 * math.sin(a) - 0.02, 0.1 - 0.52 * math.sin(a) + 0.02)
        k("conc", 0.02).box(-1.3, 1.3, -0.95, -0.82, 0, 1.0); k("metal", 0.005).cyl(-1.2, 0.95, g + 0.3, -0.95, 0.03, 12); k("metal", 0.005).cyl(1.2, 0.95, g + 0.3, -0.95, 0.03, 12)
        lobby(k, sc, x0 + 0.6, x1 - 0.6, g + 0.35, -0.8, night)
        street(k, sc, W, g, night, self.accent)

def lobby(k, sc, x0, x1, z0, z1, night):
    mat("lfloor", "#c9b79a", 0.3); mat("lwall", "#efe2c8", 0.7); mat("ldesk", "#5b4a39", 0.4)
    k("lwall", 0).box(x0, x1, z0, z1, -1.4, -1.5); k("lfloor", 0).box(x0, x1, z0 - 0.05, z0, 0.0, -1.5)
    k("ldesk").box(-2.6, -1.2, z0, z0 + 0.55, -0.7, -1.0)
    area(sc, (x0 + x1) / 2, -0.7, z1 - 0.05, x1 - x0, 0.8, 260 if night else 120, "#ffe0aa")

def street(k, sc, W, g, night, accent):
    """Sidewalk with a curb, two street lamps, planters, then the road."""
    mat("walk", "#cfc6b6", 0.9, kind="noise", col2="#b8ae9c", scale=3); mat("curb", "#a39a8c", 0.8)
    mat("road", "#4a4d52", 0.95, kind="noise", col2="#3c3f44", scale=4); mat("paint", "#f1ead8", 0.7)
    mat("pole", "#2f3338", 0.35, 0.7); mat("bulb", "#000", emit="#ffd28a", es=30 if night else 2)
    mat("leaf", "#4f8f46", 0.8, kind="noise", col2="#3b7436"); mat("pot", "#8d7d6a", 0.8)
    x0, x1 = -W / 2 - 1.0, W / 2 + 1.0
    k("walk").box(x0, x1, g, g + 0.3, 0, 1.6); k("curb").box(x0, x1, g - 0.05, g + 0.32, 1.6, 1.7)
    for i in range(int((x1 - x0) / 0.6)): k("curb", 0.004).box(x0 + i * 0.6, x0 + i * 0.6 + 0.02, g + 0.3, g + 0.305, 0, 1.6)
    k("road").box(x0, x1, g - 0.6, g - 0.05, 1.7, 5)
    for i in range(int((x1 - x0) / 1.2)): k("paint", 0.003).box(x0 + i * 1.2, x0 + i * 1.2 + 0.6, g - 0.06, g - 0.05, 2.0, 2.06)
    for x in (-W / 2 + 0.2, W / 2 - 0.2):
        k("pole", 0.006).cyl(x, 1.3, g + 0.3, g + 2.3, 0.04, 16); k("pole", 0.006).cyl(x, 1.3, g + 0.3, g + 0.45, 0.08, 16)
        k("pole", 0.01).cyl(x, 1.3, g + 2.3, g + 2.42, 0.13, 24, 0.05); k("bulb", 0).ball(x, 1.3, g + 2.25, 0.07, 1, 1, 0.8)
        LAMPS.append((x, g + 2.25))
        if night: lamp(sc, x, 1.3, g + 2.15, 60, "#ffcf8a", 0.1)
    for x in (-W / 2 + 1.2, W / 2 - 1.2):
        k("pot").box(x - 0.35, x + 0.35, g + 0.3, g + 0.65, 0.5, 1.0)
        for j in range(5): k("leaf", 0).ball(x - 0.25 + j * 0.125, 0.75, g + 0.72 + 0.05 * (j % 2), 0.13, 1, 1, 0.9, 14)

@style("hayaku")
class Hayaku(Style):
    back = "#e4e8ec"
    # robot lab: white composite panels with seams, rounded windows, orange rim bands with an LED line, glass dome
    P = 0.45; accent = "#ff6a1f"; nb = 3
    def mats(self, night):
        mat("white", "#f2f4f6", 0.28); mat("whiteW", "#f2f4f6", 0.28); mat("seam", "#b9c0c7", 0.5); mat("orange", self.accent, 0.35)
        mat("led", "#000", emit="#9fe8ff", es=8 if night else 1.5); mat("frameW", "#dfe4ea", 0.25, 0.2)
        glass_mat("dome", "#d6efff", 0.4); mat("rib", "#e9eef3", 0.25, 0.3); mat("metal", "#c4c8cc", 0.35, 0.8); mat("dark", "#2b2e33", 0.6)
    def pier(self, k, x0, x1, z0, z1, outer):
        k("white").box(x0, x1, z0, z1, 0, 0.14 if outer else 0.08)
        k("seam", 0.003).box((x0 + x1) / 2 - 0.006, (x0 + x1) / 2 + 0.006, z0, z1, 0.0, (0.14 if outer else 0.08) + 0.002)
    def bay(self, k, x0, x1):
        # a white wall with two rounded windows (stadium holes), a light frame ring around each
        k("whiteW").box(x0, x1, Z_SILL, Z_HEAD, 0, 0.06)
        for a, b in ((x0 + 0.14, (x0 + x1) / 2 - 0.07), ((x0 + x1) / 2 + 0.07, x1 - 0.14)):
            hole = stadium(a, b, Z_SILL + 0.06, Z_HEAD - 0.06, 0.2)
            HOLES.append((hole, ("whiteW", "frameW")))
            k("frameW", 0.006).prism(stadium(a - 0.05, b + 0.05, Z_SILL + 0.01, Z_HEAD - 0.01, 0.25), 0.0, 0.1)
    def head(self, k, x0, x1):
        k("white").box(x0, x1, Z_HEAD, H, 0, 0.08); k("seam", 0.002).box(x0, x1, H - 0.08, H - 0.07, 0, 0.082)
    def slab(self, k, x0, x1):
        k("orange", 0.03).box(x0, x1, 0.02, 0.24, 0, 0.26); k("led", 0.0).box(x0, x1, 0.11, 0.14, 0.26, 0.265)
        k("white").box(x0, x1, 0.24, Z_SILL, 0, 0.08)
    def crown(self, k, sc, W, night):
        k("orange", 0.03).box(-W / 2 - 0.1, W / 2 + 0.1, 0, 0.24, 0, 0.3); k("led", 0).box(-W / 2 - 0.1, W / 2 + 0.1, 0.1, 0.13, 0.3, 0.305)
        R = W * 0.36
        d = Part(MATS["dome"], 0); d.ball(0, -0.6, 0.24, R, 1, 0.9, 0.62, 64); d.done("dome")
        for i in range(9):
            a = math.pi * (i + 0.5) / 9; x = R * math.cos(a); z = 0.24 + 0.62 * R * math.sin(a)
            k("rib", 0.005).box(x - 0.03, x + 0.03, 0.24, z, 0.0, 0.06) if False else None
        for i in range(1, 12):  # dome ribs as thin tubes following the arc
            a0 = math.pi * i / 12
            pts = [(R * math.cos(a0) * math.cos(b), 0.24 + 0.62 * R * math.sin(b)) for b in [math.pi / 2 * j / 10 for j in range(11)]]
        for j in range(1, 6):  # horizontal rings of the dome
            b = math.pi / 2 * j / 6; r = R * math.cos(b); z = 0.24 + 0.62 * R * math.sin(b)
            k("rib", 0.004).box(-r, r, z - 0.012, z + 0.012, 0.6 - 0.9 * 0.0, 0.62)
        for i in range(1, 10):
            x = -R + 2 * R * i / 10; zt = 0.24 + 0.62 * R * math.sqrt(max(0, 1 - (x / R) ** 2))
            k("rib", 0.004).box(x - 0.012, x + 0.012, 0.24, zt, 0.6, 0.62)
        k("metal", 0.006).cyl(W / 2 - 0.8, -0.3, 0.24, 1.1, 0.04, 12); k("white", 0.02).ball(W / 2 - 0.8, -0.3, 1.25, 0.3, 1, 0.4, 1)
        k("dark", 0.0).ball(W / 2 - 0.8, -0.18, 1.25, 0.06)
        # EVE style robot floating by the dome
        k("white", 0).ball(-W / 2 + 0.9, 0.3, 1.1, 0.17, 1, 1, 1.45); k("white", 0).ball(-W / 2 + 0.9, 0.3, 1.43, 0.13, 1.25, 1, 0.8)
        mat("eye", "#000", emit="#5fd0ff", es=8); k("eye", 0).ball(-W / 2 + 0.86, 0.43, 1.43, 0.022, 1.4, 0.5, 1); k("eye", 0).ball(-W / 2 + 0.94, 0.43, 1.43, 0.022, 1.4, 0.5, 1)
    def base(self, k, sc, W, night):
        x0, x1 = -W / 2, W / 2; g = -2.4
        k("orange", 0.03).box(x0 - 0.1, x1 + 0.1, -0.24, 0, 0, 0.3)
        k("white").box(x0, x1, g + 0.3, -0.24, 0, 0.1)
        for x in (x0, x1 - self.P): self.pier(k, x, x + self.P, g + 0.3, -0.24, True)
        mat("plate", "#fbfdff", 0.4); k("seam", 0.01).box(x0 + 0.6, -0.9, -0.85, -0.42, 0.1, 0.14); k("seam", 0.01).box(0.9, x1 - 0.6, -0.85, -0.42, 0.1, 0.14)
        k("plate", 0.01).box(x0 + 0.65, -0.95, -0.8, -0.47, 0.14, 0.16); k("plate", 0.01).box(0.95, x1 - 0.65, -0.8, -0.47, 0.14, 0.16)
        SIGNS.extend([(x0 + 0.65, -0.95, -0.8, -0.47), (0.95, x1 - 0.65, -0.8, -0.47)])
        # round airlock door in an orange ring
        k("orange", 0.02).cyl(0, 0.08, g + 0.3, g + 1.75, 0.0, 8) if False else None
        ring = [(0.62 * math.cos(math.pi * i / 24), g + 1.1 + 0.62 * math.sin(math.pi * i / 24)) for i in range(25)]
        k("orange", 0.01).prism(ring + [(-0.62, g + 0.3), (0.62, g + 0.3)], 0.1, 0.16)
        inner = [(0.5 * math.cos(math.pi * i / 24), g + 1.1 + 0.5 * math.sin(math.pi * i / 24)) for i in range(25)]
        mat("door", "#3d4a57", 0.3, 0.6); k("door", 0.006).prism(inner + [(-0.5, g + 0.3), (0.5, g + 0.3)], 0.16, 0.18)
        k("led", 0).box(-0.01, 0.01, g + 0.32, g + 1.58, 0.18, 0.185)
        street(k, sc, W, g, night, self.accent)

@style("choinao")
class ChoiNao(Style):
    back = "#e8d9bb"
    # temple hall: red lacquer columns with gold caps, wood brackets under each beam, lattice windows (paper screens when
    # closed), a green glazed-tile roof with upturned eaves and a ridge with dragon ends, stone platform and stairs
    P = 0.5; accent = "#00b58f"; nb = 4
    def mats(self, night):
        mat("red", "#b3261e", 0.35, kind="noise", col2="#9c2019"); mat("gold", "#e2b64a", 0.3, 0.85); mat("wood", "#6e3b21", 0.6, kind="noise", col2="#5a2e18")
        mat("lattice", "#7a2a1c", 0.5); mat("tile", "#2f9b78", 0.35, kind="noise", col2="#257f62", scale=3); mat("tile2", "#22745a", 0.4)
        mat("plaster", "#f1e4c9", 0.8, kind="noise", col2="#e3d2b0"); mat("stone", "#cfc6b2", 0.85, kind="noise", col2="#b9ae98", scale=2)
        mat("lantern", "#c4291d", 0.5, emit="#ff7a3a", es=12 if night else 0.5)
    def pier(self, k, x0, x1, z0, z1, outer):
        c = (x0 + x1) / 2; r = (x1 - x0) * (0.34 if outer else 0.5)
        k("plaster").box(x0, x1, z0, z1, 0, 0.04)
        k("red", 0).cyl(c, 0.2 if outer else 0.12, z0, z1, r if outer else min(r, 0.08), 40)
    def bay(self, k, x0, x1):
        a, b = x0 + 0.12, x1 - 0.12; z0, z1 = Z_SILL + 0.04, Z_HEAD - 0.02
        k("lattice", 0.004).box(a, b, z0, z0 + 0.06, 0, 0.06); k("lattice", 0.004).box(a, b, z1 - 0.06, z1, 0, 0.06)
        for i in range(5): x = a + (b - a) * i / 4; k("lattice", 0.004).box(x - 0.035, x + 0.035, z0, z1, 0, 0.06)
        for i in range(4):   # lattice: a grid of thin bars in each panel
            pa, pb = a + (b - a) * i / 4, a + (b - a) * (i + 1) / 4
            for j in range(1, 4): x = pa + (pb - pa) * j / 4; k("lattice", 0.002).box(x - 0.008, x + 0.008, z0, z1, 0.01, 0.035)
            for j in range(1, 9): z = z0 + (z1 - z0) * j / 9; k("lattice", 0.002).box(pa, pb, z - 0.008, z + 0.008, 0.01, 0.035)
        k("plaster", 0).box(x0, a, Z_SILL, Z_HEAD, 0, 0.03); k("plaster", 0).box(b, x1, Z_SILL, Z_HEAD, 0, 0.03)
    def head(self, k, x0, x1):
        k("red").box(x0, x1, Z_HEAD, Z_HEAD + 0.1, 0, 0.12); k("gold", 0.004).box(x0, x1, Z_HEAD + 0.1, Z_HEAD + 0.12, 0, 0.13)
        k("wood").box(x0, x1, Z_HEAD + 0.12, H, 0, 0.1)
        n = int((x1 - x0) / 0.35)
        for i in range(n):  # brackets: stacked blocks
            x = x0 + (i + 0.5) * (x1 - x0) / n
            k("wood", 0.006).box(x - 0.05, x + 0.05, Z_HEAD + 0.12, Z_HEAD + 0.18, 0.1, 0.2); k("wood", 0.006).box(x - 0.09, x + 0.09, Z_HEAD + 0.18, H - 0.02, 0.1, 0.24)
            k("gold", 0.004).box(x - 0.02, x + 0.02, Z_HEAD + 0.2, Z_HEAD + 0.22, 0.24, 0.245)
    def slab(self, k, x0, x1):
        k("red").box(x0, x1, 0, 0.12, 0, 0.16); k("gold", 0.004).box(x0, x1, 0.12, 0.14, 0, 0.17)
        k("wood").box(x0, x1, 0.14, Z_SILL, 0, 0.08)
        for i in range(int((x1 - x0) / 0.14)): x = x0 + i * 0.14; k("lattice", 0.003).box(x, x + 0.03, 0.17, Z_SILL - 0.03, 0.08, 0.11)  # balustrade
        k("red", 0.006).box(x0, x1, Z_SILL - 0.04, Z_SILL, 0.0, 0.13)
    def crown(self, k, sc, W, night):
        # tiled roof with upturned eaves: rows of rounded tiles following the eave curve
        w = W / 2 + 0.6; zb, zt = 0.15, 1.6
        def eave(x): u = abs(x) / w; return zb + 0.45 * u ** 4
        prof = [(-w - 0.15, eave(-w) + 0.1)] + [(x / 20 * w, eave(x / 20 * w)) for x in range(-20, 21)] + [(w + 0.15, eave(w) + 0.1)]
        top = [(W * 0.32, zt), (-W * 0.32, zt)]
        k("tile2", 0.01).prism(prof + top, 0.0, 0.5)
        for i in range(-int(w / 0.12), int(w / 0.12) + 1):   # tile ridges, each a thin cylinder from eave to ridge
            x = i * 0.12; xt = x * 0.32 * W / w / W * 2 if False else x * (W * 0.32) / w
            z0 = eave(x); k("tile", 0.0).poly([(x - 0.045, -0.5, z0), (x + 0.045, -0.5, z0), (xt + 0.03, -0.5, zt), (xt - 0.03, -0.5, zt),
                                              (x - 0.045, -0.56, z0 + 0.02), (x + 0.045, -0.56, z0 + 0.02), (xt + 0.03, -0.53, zt), (xt - 0.03, -0.53, zt)],
                                             [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (3, 2, 6, 7), (0, 3, 7, 4)])
        k("tile2", 0.02).box(-W * 0.36, W * 0.36, zt, zt + 0.16, 0.0, 0.5)
        for s in (-1, 1):  # ridge ends curling up and gold balls on the corners
            k("tile2", 0.02).prism([(s * W * 0.36, zt), (s * (W * 0.36 + 0.3), zt + 0.35), (s * (W * 0.36 + 0.2), zt + 0.42), (s * (W * 0.36 - 0.05), zt + 0.16)][::s], 0.05, 0.45)
            k("gold", 0).ball(s * (w + 0.1), 0.55, eave(w) + 0.16, 0.06)
        k("gold", 0).ball(0, 0.25, zt + 0.32, 0.16, 1, 1, 1.2); k("gold", 0.004).cyl(0, 0.25, zt + 0.16, zt + 0.22, 0.12, 24)
        k("red").box(-W / 2, W / 2, 0, 0.18, 0, 0.2); k("gold", 0.004).box(-W / 2, W / 2, 0.06, 0.09, 0, 0.21)
        for s in (-1, 1): k("lantern", 0).cyl(s * (W / 2 - 0.2), 0.6, -0.15, 0.1, 0.12, 24); k("gold", 0.004).cyl(s * (W / 2 - 0.2), 0.6, 0.1, 0.16, 0.08, 16)
        if night:
            for s in (-1, 1): lamp(sc, s * (W / 2 - 0.2), 0.8, -0.05, 25, "#ff8a4a", 0.1)
    def base(self, k, sc, W, night):
        x0, x1 = -W / 2, W / 2; g = -2.6
        k("plaster").box(x0, x1, g + 0.7, 0, 0, 0.04)
        for x in (x0, x1 - self.P): self.pier(k, x, x + self.P, g + 0.7, 0, True)
        k("red").box(x0, x1, -0.15, 0, 0, 0.16)
        # stone platform with stairs
        k("stone").box(x0 - 0.3, x1 + 0.3, g + 0.3, g + 0.7, 0, 0.6)
        for i in range(4): k("stone", 0.01).box(-1.0 - i * 0.12, 1.0 + i * 0.12, g + 0.3 + 0.1 * (3 - i), g + 0.4 + 0.1 * (3 - i), 0.6, 0.75 + i * 0.15)
        # big red doors with gold studs
        mat("door", "#9c2019", 0.4); k("door", 0.01).box(-0.85, 0.85, g + 0.7, -0.5, 0, 0.05)
        for s in (-1, 1):
            for i in range(5):
                for j in range(5): k("gold", 0).ball(s * (0.18 + i * 0.13), 0.06, g + 0.9 + j * 0.24, 0.022)
        k("gold", 0.004).box(-0.02, 0.02, g + 0.7, -0.5, 0.05, 0.07)
        k("wood").box(-1.0, 1.0, -0.5, -0.3, 0, 0.12)
        mat("plate", "#1d2a24", 0.4); k("gold", 0.01).box(x0 + 0.65, -1.25, -1.15, -0.55, 0.05, 0.09); k("gold", 0.01).box(1.25, x1 - 0.65, -1.15, -0.55, 0.05, 0.09)
        k("plate", 0.005).box(x0 + 0.7, -1.3, -1.1, -0.6, 0.09, 0.1); k("plate", 0.005).box(1.3, x1 - 0.7, -1.1, -0.6, 0.09, 0.1)
        SIGNS.extend([(x0 + 0.7, -1.3, -1.1, -0.6), (1.3, x1 - 0.7, -1.1, -0.6)])
        # stone lions by the stairs
        for s in (-1, 1):
            x = s * 1.5; k("stone", 0.01).box(x - 0.2, x + 0.2, g + 0.7, g + 0.85, 0.7, 1.0); k("stone", 0).ball(x, 0.85, g + 1.05, 0.17, 1, 1, 1.2); k("stone", 0).ball(x, 0.88, g + 1.3, 0.13)
        street(k, sc, W, g, night, self.accent)

@style("phetho")
class PheTho(Style):
    back = "#a88b62"
    # stone keep: walls of single bevelled stone blocks, round towers as the outer piers, arched windows with voussoirs,
    # stone corbel course between floors, battlements and cone roofs on top, an iron studded gate with torches
    P = 0.95; accent = "#f5a300"; nb = 3
    def mats(self, night):
        mat("stone", "#d9b98a", 0.85, kind="noise", col2="#c4a271", scale=3, bump=0.3); mat("stone2", "#c9a673", 0.9, kind="noise", col2="#b08d5c", scale=3, bump=0.3)
        mat("stone3", "#e6caa0", 0.85, kind="noise", col2="#d2b282", scale=3, bump=0.3)
        mat("mortar", "#a88b62", 0.95); mat("vous", "#e6caa0", 0.85, kind="noise", col2="#d2b282", scale=3, bump=0.3)
        mat("cone", "#e8962a", 0.5, kind="noise", col2="#cf7d18", scale=4); mat("iron", "#3a3634", 0.5, 0.7); mat("wood", "#6e4a2c", 0.7, kind="noise", col2="#5a3b22")
        mat("fire", "#000", emit="#ff9a3c", es=25 if night else 4)
    def blocks(self, k, x0, x1, z0, z1, d, ch=0.15, bw=0.36, seed=1, holes=()):
        """Stone courses: rows of bevelled blocks, every other row shifted by half a block (period 2 rows)."""
        rnd = random.Random(seed); j = 0; z = z0
        while z < z1 - 1e-6:
            zt = min(z + ch, z1); off = (bw / 2) * (j % 2); x = x0 - off
            while x < x1 - 1e-6:
                xa, xb = max(x, x0), min(x + bw, x1)
                skip = any(inside(h, (xa + xb) / 2, (z + zt) / 2, 0.12) or any(inside(h, px, pz, 0) for px in (xa + 0.01, xb - 0.01) for pz in (z + 0.01, zt - 0.01)) for h in holes)
                if xb - xa > 0.02 and not skip:
                    k(("stone", "stone2", "stone3")[rnd.randrange(3)], 0.018).box(xa + 0.006, xb - 0.006, z + 0.006, zt - 0.006, 0, d + rnd.uniform(-0.01, 0.012))
                    k("mortar", 0).box(xa, xb, z, zt, -0.03, -0.004)
                x += bw
            z = zt; j += 1
    def pier(self, k, x0, x1, z0, z1, outer):
        if not outer: self.blocks(k, x0, x1, z0, z1, 0.1, seed=int(x0 * 100)); return
        c = (x0 + x1) / 2; r = (x1 - x0) / 2 + 0.05
        # round tower: rings of stone blocks around a cylinder (8 courses per glass height, so it tiles up and down)
        nz = round((z1 - z0) / 0.15)
        for j in range(nz):
            za = z0 + j * 0.15; n = 10
            for i in range(n):
                a0 = math.pi * (i + 0.5 * (j % 2)) / n; a1 = a0 + math.pi / n - 0.02
                if a1 > math.pi: continue
                pts = []
                for a in (a0, a1): pts.append((c + r * math.cos(a), r * math.sin(a)))
                m = ("stone", "stone2", "stone3")[(i * 7 + j * 3) % 3]
                xa, da = c + r * math.cos(a0), r * math.sin(a0) + 0.2; xb, db = c + r * math.cos(a1), r * math.sin(a1) + 0.2
                k(m, 0.012).poly([(xa, -da, za + 0.006), (xb, -db, za + 0.006), (xb, -db, za + 0.144), (xa, -da, za + 0.144),
                                  (xa * 0.0 + c + (r - 0.08) * math.cos(a0), -(r - 0.08) * math.sin(a0) - 0.2, za + 0.006),
                                  (c + (r - 0.08) * math.cos(a1), -(r - 0.08) * math.sin(a1) - 0.2, za + 0.006),
                                  (c + (r - 0.08) * math.cos(a1), -(r - 0.08) * math.sin(a1) - 0.2, za + 0.144),
                                  (c + (r - 0.08) * math.cos(a0), -(r - 0.08) * math.sin(a0) - 0.2, za + 0.144)],
                                 [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (3, 2, 6, 7), (0, 3, 7, 4), (1, 5, 6, 2)])
        k("stone2", 0).cyl(c, 0.2, z0, z1, r - 0.02, 40)
        mat("slit", "#1a1512", 0.9); k("slit", 0).box(c - 0.03, c + 0.03, z0 + 0.3, z0 + 0.9, r + 0.19, r + 0.21) if False else None
    def bay(self, k, x0, x1):
        # two arched windows per bay with voussoirs; wall blocks around them
        wins = [(x0 + 0.25, (x0 + x1) / 2 - 0.15), ((x0 + x1) / 2 + 0.15, x1 - 0.25)]
        self.blocks(k, x0, x1, Z_SILL, Z_HEAD, 0.08, seed=3, holes=[(a - 0.1, b + 0.1, Z_SILL + 0.04, Z_HEAD - 0.06 - (b - a) / 2) for a, b in wins])
        for a, b in ((x0 + 0.25, (x0 + x1) / 2 - 0.15), ((x0 + x1) / 2 + 0.15, x1 - 0.25)):
            r = (b - a) / 2; zs = Z_HEAD - 0.06 - r
            pts = arch_pts(a, b, Z_SILL + 0.04, zs, 16)
            for xa in (a - 0.1, b): k("vous", 0.01).box(xa, xa + 0.1, Z_SILL + 0.05, zs, 0, 0.12)
            for i in range(9):   # voussoirs
                t0, t1 = math.pi * i / 9, math.pi * (i + 1) / 9 - 0.03
                p = [((a + b) / 2 + rr * math.cos(t), zs + rr * math.sin(t)) for rr, t in ((r, t0), (r + 0.1, t0), (r + 0.1, t1), (r, t1))]
                k("vous", 0.01).prism(p, 0.0, 0.12)
            mat("sill", "#e6caa0", 0.85); k("sill", 0.01).box(a - 0.06, b + 0.06, Z_SILL, Z_SILL + 0.05, 0, 0.14)
            k("iron", 0.003).box((a + b) / 2 - 0.012, (a + b) / 2 + 0.012, Z_SILL + 0.04, zs + r, 0.02, 0.04)
            for z in (Z_SILL + 0.35, Z_SILL + 0.7): k("iron", 0.003).box(a, b, z - 0.01, z + 0.01, 0.02, 0.04)
    def head(self, k, x0, x1): self.blocks(k, x0, x1, Z_HEAD, H, 0.1, ch=0.125, seed=5)
    def slab(self, k, x0, x1):
        k("stone3", 0.02).box(x0, x1, 0.12, 0.22, 0, 0.2)
        for i in range(int((x1 - x0) / 0.3)): x = x0 + 0.15 + i * 0.3; k("stone2", 0.015).box(x - 0.07, x + 0.07, 0.0, 0.12, 0, 0.16)  # corbels
        k("stone2", 0).box(x0, x1, 0, 0.12, 0, 0.06); self.blocks(k, x0, x1, 0.22, Z_SILL, 0.1, ch=0.13, seed=9)
    def crown(self, k, sc, W, night):
        x0, x1 = -W / 2 + self.P, W / 2 - self.P
        k("stone3", 0.02).box(x0, x1, 0, 0.12, 0, 0.2)
        self.blocks(k, x0, x1, 0.12, 0.42, 0.12, seed=11)
        n = int((x1 - x0) / 0.4)
        for i in range(n):  # merlons
            x = x0 + i * (x1 - x0) / n
            if i % 2 == 0: self.blocks(k, x + 0.02, x + (x1 - x0) / n - 0.02, 0.42, 0.75, 0.14, ch=0.165, bw=0.2, seed=20 + i)
        mat("flag", self.accent, 0.6); k("iron", 0.004).cyl(0, -0.2, 0.42, 2.2, 0.025, 12)
        k("flag", 0.004).prism([(0.03, 2.15), (0.75, 2.02), (0.6, 1.9), (0.75, 1.78), (0.03, 1.72)], -0.21, -0.19)
        for s in (-1, 1):  # towers: battlements and a tall cone
            c = s * (W / 2 - self.P / 2); r = self.P / 2 + 0.05
            k("stone3", 0.02).cyl(c, 0.2, 0, 0.12, r + 0.08, 40)
            for i in range(10):
                if i % 2: continue
                a = math.pi * i / 10; k("stone", 0.015).box(c + (r - 0.05) * math.cos(a) - 0.07, c + (r - 0.05) * math.cos(a) + 0.07, 0.12, 0.38, 0.2 + (r - 0.05) * math.sin(a) - 0.06, 0.2 + (r - 0.05) * math.sin(a) + 0.06)
            k("stone2", 0).cyl(c, 0.2, 0.12, 0.3, r - 0.02, 40)
            k("cone", 0.0).cyl(c, 0.2, 0.3, 1.9, r + 0.12, 48, 0.0)
            for j in range(6): k("cone", 0.0).cyl(c, 0.2, 0.3 + j * 0.24, 0.33 + j * 0.24, (r + 0.13) * (1 - j * 0.24 / 1.6), 48)
            k("iron", 0.003).cyl(c, 0.2, 1.9, 2.3, 0.015, 8); k("flag", 0.002).prism([(c, 2.28), (c + 0.3 * s, 2.22), (c, 2.15)], 0.19, 0.21)
    def base(self, k, sc, W, night):
        x0, x1 = -W / 2, W / 2; g = -2.6
        for x in (x0, x1 - self.P): self.pier(k, x, x + self.P, g + 0.3, g + 0.3 + 0.15 * round((0 - g - 0.3) / 0.15), True)
        self.blocks(k, x0 + self.P, x1 - self.P, g + 0.3, 0, 0.1, seed=31)
        k("stone3", 0.02).box(x0 + self.P, x1 - self.P, -0.12, 0, 0, 0.16)
        # arched gate with voussoirs, wooden door with iron bands and studs
        a, b = -0.8, 0.8; zs = g + 1.3
        for i in range(11):
            t0, t1 = math.pi * i / 11, math.pi * (i + 1) / 11 - 0.025
            p = [(0.8 * math.cos(t0), zs + 0.8 * math.sin(t0)), (0.98 * math.cos(t0), zs + 0.98 * math.sin(t0)), (0.98 * math.cos(t1), zs + 0.98 * math.sin(t1)), (0.8 * math.cos(t1), zs + 0.8 * math.sin(t1))]
            k("stone3", 0.012).prism(p, 0.0, 0.16)
        k("wood", 0.006).prism(arch_pts(-0.8, 0.8, g + 0.3, zs, 20), 0.12, 0.14)
        for z in (g + 0.6, g + 1.1, g + 1.6): k("iron", 0.004).box(-0.8, 0.8, z - 0.03, z + 0.03, 0.14, 0.16)
        for i in range(9):
            for z in (g + 0.6, g + 1.1, g + 1.6): k("iron", 0).ball(-0.7 + i * 0.175, 0.165, z, 0.018)
        mat("plate", "#efe0c4", 0.7);
        for sx in (-1, 1):
            xa, xb = (x0 + self.P + 0.2, -1.2) if sx < 0 else (1.2, x1 - self.P - 0.2)
            k("wood", 0.01).box(xa - 0.06, xb + 0.06, -1.15, -0.5, 0.1, 0.14); k("plate", 0.005).box(xa, xb, -1.09, -0.56, 0.14, 0.15)
            SIGNS.append((xa, xb, -1.09, -0.56))
            # torch on an iron bracket
            tx = sx * 1.0; k("iron", 0.004).box(tx - 0.03, tx + 0.03, g + 1.5, g + 1.9, 0.1, 0.3); k("iron", 0.006).cyl(tx, 0.3, g + 1.9, g + 2.05, 0.06, 16, 0.08)
            k("fire", 0).ball(tx, 0.3, g + 2.13, 0.08, 1, 1, 1.6)
            LAMPS.append((tx, g + 2.13))
            if night: lamp(sc, tx, 0.45, g + 2.2, 40, "#ff9a3c", 0.08)
        street(k, sc, W, g, night, self.accent)

@style("doantau")
class DoanTau(Style):
    back = "#9c4a33"
    # railway station: brick piers (single bricks), arched windows with stone keystones, cast-iron frames, a cornice
    # with dentils between floors; crown: glass barrel vault on iron ribs and a clock tower; base: platform and rails
    P = 0.5; accent = "#ff7aa8"; nb = 4
    def mats(self, night):
        mat("brick", "#b45a3f", 0.85, kind="brick", col2="#9c4a33"); mat("brickW", "#b45a3f", 0.85, kind="brick", col2="#9c4a33"); mat("stone", "#efe4d0", 0.7, kind="noise", col2="#ddd0b8")
        mat("iron", "#2e3a40", 0.4, 0.75); glass_mat("vault", "#a9c8e0", 0.6)
        mat("roof", self.accent, 0.5, kind="noise", col2="#e5608e"); mat("clock", "#fbf7ee", 0.4, emit="#fff2c8", es=6 if night else 0.2)
        mat("hand", "#1b1b1b", 0.4)
    def pier(self, k, x0, x1, z0, z1, outer):
        k("brick", 0.004).box(x0, x1, z0, z1, 0, 0.14 if outer else 0.08)
        if outer: k("stone", 0.008).box(x0 - 0.02, x0 + 0.08, z0, z1, 0.14, 0.17) if x0 < 0 else k("stone", 0.008).box(x1 - 0.08, x1 + 0.02, z0, z1, 0.14, 0.17)
    def bay(self, k, x0, x1):
        a, b = x0 + 0.18, x1 - 0.18; r = (b - a) / 2; zs = Z_HEAD - r * 0.45
        # segmental arch: wall above the window follows a flat arc
        k("brick", 0.004).box(x0, a, Z_SILL, Z_HEAD, 0, 0.08); k("brick", 0.004).box(b, x1, Z_SILL, Z_HEAD, 0, 0.08)
        arc = [((a + b) / 2 + r * math.cos(t), zs - r * 0.55 + r * 0.55 * math.sin(t) + r * 0.0) for t in [math.pi * (1 - i / 20) for i in range(21)]]
        arc = [(x, min(z, Z_HEAD - 0.02)) for x, z in arc]
        k("brick", 0.004).prism([(a, Z_HEAD)] + arc[:1] + arc + [(b, Z_HEAD)], 0, 0.08) if False else None
        k("brick", 0.004).prism([(b, Z_HEAD), (a, Z_HEAD)] + [(a, Z_HEAD - 0.28)] + [((a + b) / 2 + r * math.cos(t), Z_HEAD - 0.28 + 0.18 * math.sin(t)) for t in [math.pi * (1 - i / 20) for i in range(21)]][1:-1] + [(b, Z_HEAD - 0.28)], 0, 0.08)
        for i in range(13):  # rubbed brick arch ring and keystone
            t0, t1 = math.pi * i / 13, math.pi * (i + 1) / 13 - 0.02
            p = [((a + b) / 2 + rr * math.cos(t), Z_HEAD - 0.28 + 0.18 * rr / r * math.sin(t)) for rr, t in ((r, t0), (r + 0.0, t1))]
            p = p + [((a + b) / 2 + (r + 0.1) * math.cos(t1), Z_HEAD - 0.28 + 0.18 * math.sin(t1) + 0.1), ((a + b) / 2 + (r + 0.1) * math.cos(t0), Z_HEAD - 0.28 + 0.18 * math.sin(t0) + 0.1)]
            k("stone" if i == 6 else "brick", 0.006).prism(p, 0, 0.11 if i == 6 else 0.1)
        frame_grid(k, "iron", a, b, Z_SILL + 0.04, Z_HEAD - 0.1, 6, 0.5, 0.035, 0.04)
        for j in range(1, 4): z = Z_SILL + 0.04 + (Z_HEAD - 0.14 - Z_SILL) * j / 4; k("iron", 0.002).box(a, b, z - 0.01, z + 0.01, 0, 0.03)
        k("stone", 0.01).box(a - 0.08, b + 0.08, Z_SILL, Z_SILL + 0.05, 0, 0.14)
    def head(self, k, x0, x1):
        k("brick", 0.004).box(x0, x1, Z_HEAD, H, 0, 0.08)
        for i in range(int((x1 - x0) / 0.15)): x = x0 + i * 0.15 + 0.03; k("stone", 0.004).box(x, x + 0.08, H - 0.1, H - 0.03, 0.08, 0.14)  # dentils
        k("stone", 0.008).box(x0, x1, H - 0.03, H, 0, 0.16)
    def slab(self, k, x0, x1):
        k("stone", 0.015).box(x0, x1, 0, 0.18, 0, 0.2); k("stone", 0.01).box(x0, x1, 0.18, 0.22, 0, 0.14)
        k("brick", 0.004).box(x0, x1, 0.22, Z_SILL, 0, 0.08)
    def crown(self, k, sc, W, night):
        k("stone", 0.015).box(-W / 2 - 0.1, W / 2 + 0.1, 0, 0.18, 0, 0.24)
        R = W / 2 - 0.3; vd = Part(MATS["vault"], 0)
        seg = 40; vs = []; fs = []
        for i in range(seg + 1):
            t = math.pi * i / seg; vs += [(R * math.cos(t), 0.2, 0.18 + 0.55 * R * math.sin(t)), (R * math.cos(t), 1.6, 0.18 + 0.55 * R * math.sin(t))]
        for i in range(seg): fs.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
        vd.poly(vs, fs); vd.done("vault")
        for i in range(1, 12):  # iron ribs on the end arch
            x = -R + 2 * R * i / 12; zt = 0.18 + 0.55 * R * math.sqrt(max(0, 1 - (x / R) ** 2)); k("iron", 0.003).box(x - 0.015, x + 0.015, 0.18, zt, 0.0, 0.03)
        arcp = [(R * math.cos(math.pi * i / 40), 0.18 + 0.55 * R * math.sin(math.pi * i / 40)) for i in range(41)]
        inner = [((R - 0.08) * math.cos(math.pi * i / 40), 0.18 + 0.55 * (R - 0.08) * math.sin(math.pi * i / 40)) for i in range(41)]
        k("iron", 0.004).prism(arcp + list(reversed(inner)), -0.02, 0.05)
        for j in range(1, 5):
            z = 0.18 + 0.55 * R * j / 5; xr = R * math.sqrt(1 - (j / 5) ** 2); k("iron", 0.003).box(-xr, xr, z - 0.012, z + 0.012, 0.0, 0.03)
        # clock tower on the left
        cx = -W / 2 + 0.45; k("brick", 0.004).box(cx - 0.4, cx + 0.4, 0.18, 2.8, 0, 0.2)
        k("stone", 0.01).box(cx - 0.45, cx + 0.45, 2.8, 2.9, 0, 0.25)
        k("stone", 0.01).cyl(cx, 0.21, 1.9, 1.93, 0.3, 48) if False else None
        cf = Part(MATS["stone"], 0.005); cf.cylx = None
        disc = [(cx + 0.3 * math.cos(2 * math.pi * i / 48), 2.2 + 0.3 * math.sin(2 * math.pi * i / 48)) for i in range(48)]
        k("stone", 0.008).prism(disc, 0.2, 0.24); k("clock", 0).prism([(cx + 0.25 * math.cos(2 * math.pi * i / 48), 2.2 + 0.25 * math.sin(2 * math.pi * i / 48)) for i in range(48)], 0.24, 0.25)
        for i in range(12): a = 2 * math.pi * i / 12; k("hand", 0).box(cx + 0.21 * math.cos(a) - 0.01, cx + 0.21 * math.cos(a) + 0.01, 2.2 + 0.21 * math.sin(a) - 0.01, 2.2 + 0.21 * math.sin(a) + 0.01, 0.25, 0.26)
        k("hand", 0).prism([(cx - 0.012, 2.2), (cx + 0.012, 2.2), (cx + 0.1, 2.34), (cx + 0.09, 2.35)], 0.25, 0.262)
        k("hand", 0).prism([(cx, 2.212), (cx, 2.188), (cx - 0.18, 2.17), (cx - 0.18, 2.18)], 0.262, 0.27)
        k("roof", 0.0).poly([(cx - 0.5, -0.3, 2.9), (cx + 0.5, -0.3, 2.9), (cx + 0.5, 0.5, 2.9), (cx - 0.5, 0.5, 2.9), (cx, 0.1, 3.6)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)])
        k("iron", 0.003).cyl(cx, -0.1, 3.55, 3.9, 0.015, 8)
        for j in range(3): k("stone", 0.004).box(cx - 0.12, cx + 0.12, 0.6 + j * 0.42, 0.85 + j * 0.42, 0.2, 0.22); k("brick", 0).box(cx - 0.09, cx + 0.09, 0.63 + j * 0.42, 0.82 + j * 0.42, 0.22, 0.225)
    def base(self, k, sc, W, night):
        x0, x1 = -W / 2, W / 2; g = -2.6
        for x in (x0, x1 - self.P): self.pier(k, x, x + self.P, g + 0.3, 0, True)
        k("brickW", 0.0).box(x0 + self.P, x1 - self.P, g + 0.3, 0, 0, 0.08); k("stone", 0.015).box(x0, x1, -0.2, 0, 0, 0.2)
        # three tall arches: the middle one is the entrance, the side ones hold the sign plates
        for cx, wd in ((0, 1.6),):
            a, b = cx - wd / 2, cx + wd / 2; zs = g + 1.4
            k("glassL", 0).prism(arch_pts(a, b, g + 0.3, zs, 24), -0.01, 0.0); HOLES.append((arch_pts(a, b, g + 0.3, zs, 24), ("brickW",)))
            ring = arch_pts(a - 0.12, b + 0.12, g + 0.3, zs, 24); inner = arch_pts(a, b, g + 0.3, zs, 24)
            for i in range(15):
                t0, t1 = math.pi * i / 15, math.pi * (i + 1) / 15 - 0.02; r = wd / 2
                p = [(cx + rr * math.cos(t), zs + rr * math.sin(t)) for rr, t in ((r, t0), (r + 0.14, t0), (r + 0.14, t1), (r, t1))]
                k("stone", 0.008).prism(p, 0, 0.14)
            frame_grid(k, "iron", a, b, g + 0.3, zs, 4, 0.75, 0.035, 0.04)
            for i in range(1, 6): t = math.pi * i / 6; k("iron", 0.002).box(cx + 0.0 - 0.01, cx + 0.01, zs, zs + wd / 2 - 0.02, 0, 0.03) if i == 3 else None
        lobby(k, sc, -0.8, 0.8, g + 0.3, g + 2.2, night)
        mat("plate", "#fbf7ee", 0.5)
        for xa, xb in ((x0 + 0.65, -1.2), (1.2, x1 - 0.65)):
            k("iron", 0.008).box(xa - 0.06, xb + 0.06, -1.25, -0.55, 0.08, 0.12); k("plate", 0.005).box(xa, xb, -1.19, -0.61, 0.12, 0.13); SIGNS.append((xa, xb, -1.19, -0.61))
            # a hanging station lamp
            lx = (xa + xb) / 2; k("iron", 0.003).cyl(lx, 0.3, -0.5, -0.2, 0.012, 8); mat("globe", "#fff6e0", 0.2, emit="#ffd99a", es=20 if night else 1.5)
            k("globe", 0).ball(lx, 0.3, -1.5, 0.0001) if False else None
        street(k, sc, W, g, night, self.accent)
        mat("rail", "#9aa3a8", 0.3, 0.9)
        for d in (2.6, 3.3): k("rail", 0.004).box(-W / 2 - 1, W / 2 + 1, g - 0.06, g - 0.01, d, d + 0.06)

@style("toangtown")
class ToangTown(Style):
    back = "#6f7774"
    # fortified warehouse: corrugated steel walls, riveted I-beams between floors, steel window grids, hazard stripes,
    # sawtooth roof with north-light glass, floodlights; base: green roller doors, sandbags, barbed wire
    P = 0.5; accent = "#0a8a14"; nb = 4
    def mats(self, night):
        mat("corr", "#8d9590", 0.45, 0.6, kind="corr", col2="#7a8380", scale=10); mat("beam", "#4e5552", 0.4, 0.8, kind="noise", col2="#3f4542")
        mat("rivet", "#6b716e", 0.35, 0.9); mat("steel", "#2f3533", 0.4, 0.8); mat("yel", "#f2b705", 0.5); mat("blk", "#1c1c1c", 0.6)
        mat("rust", "#8a5a3a", 0.8, kind="noise", col2="#6e3f26", scale=6); mat("green", "#2f7d34", 0.5, 0.3, kind="noise", col2="#286b2c")
        mat("sand", "#bfa57a", 0.95, kind="noise", col2="#a88f66", scale=8, bump=0.4); glass_mat("roofg", "#a9c8e0", 0.6)
        mat("flood", "#000", emit="#fff4d6", es=40 if night else 1)
    def pier(self, k, x0, x1, z0, z1, outer):
        k("corr", 0.0).box(x0, x1, z0, z1, 0, 0.1 if outer else 0.06)
        if outer:  # an H column
            c = (x0 + x1) / 2; k("beam", 0.004).box(c - 0.16, c + 0.16, z0, z1, 0.1, 0.13); k("beam", 0.004).box(c - 0.03, c + 0.03, z0, z1, 0.13, 0.26); k("beam", 0.004).box(c - 0.16, c + 0.16, z0, z1, 0.26, 0.29)
    def bay(self, k, x0, x1):
        a, b = x0 + 0.1, x1 - 0.1; z0, z1 = Z_SILL + 0.03, Z_HEAD - 0.03
        k("steel", 0.004).box(a - 0.04, b + 0.04, z0 - 0.04, z0, 0, 0.07); k("steel", 0.004).box(a - 0.04, b + 0.04, z1, z1 + 0.04, 0, 0.07)
        for i in range(9): x = a + (b - a) * i / 8; k("steel", 0.003).box(x - 0.018, x + 0.018, z0, z1, 0, 0.05)
        for j in range(1, 6): z = z0 + (z1 - z0) * j / 6; k("steel", 0.003).box(a, b, z - 0.014, z + 0.014, 0, 0.05)
        k("corr", 0).box(x0, a, Z_SILL, Z_HEAD, 0, 0.06); k("corr", 0).box(b, x1, Z_SILL, Z_HEAD, 0, 0.06)
    def head(self, k, x0, x1):
        k("corr", 0).box(x0, x1, Z_HEAD, H, 0, 0.06)
        n = int((x1 - x0) / 0.2)
        for i in range(n):  # hazard stripes
            x = x0 + i * 0.2; k("yel" if i % 2 else "blk", 0.0).prism([(x, H - 0.12), (x + 0.1, H - 0.12), (x + 0.2, H - 0.03), (x + 0.1, H - 0.03)], 0.06, 0.07)
    def slab(self, k, x0, x1):
        # riveted I-beam: two flanges and a web, rivets along both flanges
        k("beam", 0.006).box(x0, x1, 0.0, 0.05, 0, 0.26); k("beam", 0.006).box(x0, x1, 0.22, 0.27, 0, 0.26); k("beam", 0.004).box(x0, x1, 0.05, 0.22, 0, 0.18)
        n = int((x1 - x0) / 0.14)
        for i in range(n):
            x = x0 + 0.07 + i * 0.14
            for z in (0.025, 0.245): k("rivet", 0).ball(x, 0.265, z, 0.014, 1, 0.6, 1, 10)
            if i % 4 == 0: k("beam", 0.003).box(x - 0.01, x + 0.01, 0.05, 0.22, 0.18, 0.25)  # stiffeners
        k("rust", 0).box(x0, x1, 0.27, Z_SILL, 0, 0.07)
    def crown(self, k, sc, W, night):
        self.slab(k, -W / 2, W / 2)
        n = 5; w = W / n
        for i in range(n):   # sawtooth: a slope of corrugated steel and an upright of glass, seen from the front as teeth
            x = -W / 2 + i * w
            k("corr", 0.004).prism([(x, 0.27), (x + w, 0.27), (x + w, 1.2), (x + w * 0.0, 0.27)], 0.0, 0.2)
            k("roofg", 0).prism([(x + w - 0.03, 0.27), (x + w, 0.27), (x + w, 1.2), (x + w - 0.03, 1.2)], 0.0, 0.2)
            k("steel", 0.004).box(x + w - 0.06, x + w, 0.27, 1.22, 0.0, 0.24)
        for s in (-1, 1):  # floodlights on poles
            x = s * (W / 2 - 0.6); k("steel", 0.004).cyl(x, -0.1, 1.0, 2.0, 0.03, 12)
            k("steel", 0.006).box(x - 0.2, x + 0.2, 1.95, 2.15, -0.15, 0.1); k("flood", 0).box(x - 0.17, x + 0.17, 1.97, 2.13, 0.1, 0.11)
        # barbed wire along the roof edge
        for i in range(int(W / 0.08)):
            x = -W / 2 + i * 0.08; k("steel", 0).ball(x, 0.1, 1.24 + 0.03 * math.sin(i), 0.03, 1, 1, 1, 8)
    def base(self, k, sc, W, night):
        x0, x1 = -W / 2, W / 2; g = -2.6
        for x in (x0, x1 - self.P): self.pier(k, x, x + self.P, g + 0.3, 0, True)
        k("corr", 0).box(x0 + self.P, x1 - self.P, g + 0.3, 0, 0, 0.06)
        for cx in (-1.6, 1.6):  # green roller doors with slats
            a, b = cx - 1.1, cx + 1.1
            k("steel", 0.006).box(a - 0.08, a, g + 0.3, g + 2.0, 0.06, 0.12); k("steel", 0.006).box(b, b + 0.08, g + 0.3, g + 2.0, 0.06, 0.12)
            for j in range(int(1.5 / 0.07)): k("green", 0.006).box(a, b, g + 0.3 + j * 0.07, g + 0.3 + j * 0.07 + 0.06, 0.06, 0.1)
            k("steel", 0.006).box(a - 0.1, b + 0.1, g + 1.82, g + 2.05, 0.06, 0.2)
        mat("plate", "#f2f2ec", 0.6)
        for xa, xb in ((x0 + 0.7, -2.8), (2.8, x1 - 0.7)) if W > 6 else ((x0 + 0.7, -0.5), (0.5, x1 - 0.7)):
            pass
        for xa, xb in ((-1.25, -0.1), (0.1, 1.25)) if False else ():
            pass
        for xa, xb in ((x0 + 0.65, -2.85), (2.85, x1 - 0.65)):
            k("steel", 0.006).box(xa - 0.06, xb + 0.06, -0.9, -0.3, 0.06, 0.1); k("plate", 0.004).box(xa, xb, -0.84, -0.36, 0.1, 0.11); SIGNS.append((xa, xb, -0.84, -0.36))
        rnd = random.Random(4)
        for row in range(3):  # sandbags
            for i in range(int((W + 1.6) / 0.42)):
                x = -W / 2 - 0.8 + i * 0.42 + 0.21 * (row % 2)
                if abs(x) < 3.0 and row < 3 and -2.8 < x < 2.8: continue
                k("sand", 0).ball(x, 0.55 + rnd.uniform(-0.03, 0.03), g + 0.38 + row * 0.15, 0.2, 1.05, 0.7, 0.38, 16)
        street(k, sc, W, g, night, self.accent)

@style("falling")
class Falling(Style):
    back = "#1d1a2e"
    # arcade: dark glossy panels, bevelled coloured block tiles in falling-piece shapes on the piers, a neon strip on every
    # floor, a marquee with chasing bulbs on top
    P = 0.6; accent = "#6a45e0"; nb = 4
    COLS = ["#ff4d6d", "#ffd166", "#06d6a0", "#118ab2", "#9b5de5", "#f15bb5"]
    def mats(self, night):
        mat("panel", "#1d1a2e", 0.3, 0.2); mat("panel2", "#2a2540", 0.35); mat("purple", self.accent, 0.35)
        for c in self.COLS: mat("b" + c, c, 0.25, 0.0, emit=c, es=1.5 if night else 0.15)
        mat("neon", "#000", emit="#ff4fd8", es=14 if night else 3); mat("neon2", "#000", emit="#4fe8ff", es=14 if night else 3)
        mat("bulb", "#fff6d8", 0.2, emit="#ffe9a8", es=18 if night else 2); mat("frameA", "#3a3456", 0.3, 0.6)
    def pier(self, k, x0, x1, z0, z1, outer):
        k("panel", 0.0).box(x0, x1, z0, z1, 0, 0.12 if outer else 0.07)
        if not outer: return
        cell = 0.15; nx = int((x1 - x0) / cell); nz = round((z1 - z0) / cell)   # 8 rows: tiles up and down
        for j in range(nz):
            for i in range(nx):
                if (i + 2 * j) % 3 == 0: continue
                c = self.COLS[(i + j // 2 * 2 + j) % 6]; x = x0 + (x1 - x0 - nx * cell) / 2 + i * cell
                k("b" + c, 0.02).box(x + 0.008, x + cell - 0.008, z0 + j * cell + 0.008, z0 + (j + 1) * cell - 0.008, 0.12, 0.17)
    def bay(self, k, x0, x1):
        a, b = x0 + 0.1, x1 - 0.1; r = 0.12
        frame_grid(k, "frameA", a, b, Z_SILL + 0.03, Z_HEAD - 0.03, 2, 0, 0.05, 0.06)
        k("panel", 0).box(x0, a, Z_SILL, Z_HEAD, 0, 0.07); k("panel", 0).box(b, x1, Z_SILL, Z_HEAD, 0, 0.07)
    def head(self, k, x0, x1):
        k("panel2", 0).box(x0, x1, Z_HEAD, H, 0, 0.08)
        n = int((x1 - x0) / 0.15)
        for i in range(n):
            c = self.COLS[i % 6]; x = x0 + i * 0.15
            if i % 4 != 3: k("b" + c, 0.015).box(x + 0.01, x + 0.14, Z_HEAD + 0.06, Z_HEAD + 0.19, 0.08, 0.12)
    def slab(self, k, x0, x1):
        k("purple", 0.02).box(x0, x1, 0.02, 0.22, 0, 0.2); k("neon", 0).cylx(x0, x1, 0.22, 0.12, 0.02, 12)
        k("panel", 0).box(x0, x1, 0.22, Z_SILL, 0, 0.08); k("neon2", 0).cylx(x0, x1, 0.1, Z_SILL - 0.04, 0.012, 10)
    def crown(self, k, sc, W, night):
        k("purple", 0.02).box(-W / 2, W / 2, 0, 0.2, 0, 0.24)
        # marquee: a framed board with chasing bulbs around it; the page leaves it as art (no text)
        a, b, z0, z1 = -W / 2 + 0.4, W / 2 - 0.4, 0.3, 1.5
        k("purple", 0.03).box(a, b, z0, z1, 0, 0.2); k("panel", 0.01).box(a + 0.15, b - 0.15, z0 + 0.15, z1 - 0.15, 0.2, 0.22)
        n = int((b - a) / 0.16)
        for i in range(n + 1):
            x = a + (b - a) * i / n
            for z in (z0 + 0.07, z1 - 0.07): k("bulb", 0).ball(x, 0.24, z, 0.035, 1, 1, 1, 12)
        for j in range(int((z1 - z0) / 0.16) + 1):
            z = z0 + j * 0.16
            for x in (a + 0.07, b - 0.07): k("bulb", 0).ball(x, 0.24, z, 0.035, 1, 1, 1, 12)
        # big falling pieces on the board
        shapes = [[(0, 0), (1, 0), (2, 0), (1, 1)], [(0, 0), (0, 1), (1, 1), (2, 1)], [(0, 0), (1, 0), (0, 1), (1, 1)], [(0, 0), (1, 0), (1, 1), (2, 1)], [(0, 0), (1, 0), (2, 0), (3, 0)]]
        cell = 0.2; x = a + 0.4
        for si, sh in enumerate(shapes * 2):
            c = self.COLS[si % 6]; zb = z0 + 0.3 + (si % 3) * 0.12
            for (i, j) in sh: k("b" + c, 0.025).box(x + i * cell + 0.01, x + (i + 1) * cell - 0.01, zb + j * cell + 0.01, zb + (j + 1) * cell - 0.01, 0.22, 0.29)
            x += (max(i for i, _ in sh) + 1) * cell + 0.15
            if x > b - 1.0: break
    def base(self, k, sc, W, night):
        x0, x1 = -W / 2, W / 2; g = -2.6
        for x in (x0, x1 - self.P): self.pier(k, x, x + self.P, g + 0.3, g + 0.3 + 0.15 * 15, True)
        k("panel", 0).box(x0 + self.P, x1 - self.P, g + 0.3, 0, 0, 0.07); self.slab(k, x0, x1) if False else k("purple", 0.02).box(x0, x1, -0.2, 0, 0, 0.2)
        # glass entrance with a pink neon frame
        k("neon", 0).box(-1.0, 1.0, g + 2.0, g + 2.04, 0.08, 0.1); k("neon", 0).box(-1.04, -1.0, g + 0.3, g + 2.04, 0.08, 0.1); k("neon", 0).box(1.0, 1.04, g + 0.3, g + 2.04, 0.08, 0.1)
        k("glassL", 0).box(-1.0, 1.0, g + 0.3, g + 2.0, -0.01, 0.0); HOLES.append(([(-1.0, g + 0.3), (1.0, g + 0.3), (1.0, g + 2.0), (-1.0, g + 2.0)], ("panel",))); frame_grid(k, "frameA", -1.0, 1.0, g + 0.3, g + 2.0, 2, 0.8, 0.04, 0.05)
        lobby(k, sc, -1.0, 1.0, g + 0.3, g + 2.0, night)
        mat("cab", "#2c2a4a", 0.4); mat("scr", "#000", emit="#7fe6ff", es=6)
        for cx in (-0.55, 0.55): k("cab", 0.01).box(cx - 0.2, cx + 0.2, g + 0.3, g + 1.3, -0.5, -0.9); k("scr", 0).box(cx - 0.14, cx + 0.14, g + 1.0, g + 1.24, -0.49, -0.5)
        mat("plate", "#f4f0ff", 0.4)
        for xa, xb in ((x0 + 0.85, -1.4), (1.4, x1 - 0.85)):
            k("neon2", 0).box(xa - 0.06, xb + 0.06, -1.25, -0.55, 0.06, 0.08); k("plate", 0.005).box(xa - 0.02, xb + 0.02, -1.21, -0.59, 0.08, 0.1); SIGNS.append((xa - 0.02, xb + 0.02, -1.21, -0.59))
        street(k, sc, W, g, night, self.accent)

@style("kpi")
class Kpi(Style):
    back = "#e2dccf"
    # counting house: marble, fluted columns with bases and capitals as the piers, entablature with dentils between
    # floors, a pediment with a carved coin on top, steps up to a bronze door
    P = 0.55; accent = "#2f6fb0"; nb = 4
    def mats(self, night):
        mat("marble", "#f3efe7", 0.35, kind="noise", col2="#e2dccf", scale=2); mat("marble2", "#e7e1d4", 0.4, kind="noise", col2="#d6cebd", scale=2)
        mat("bronze", "#6b5232", 0.3, 0.85); mat("gold", "#d9b04a", 0.3, 0.9); mat("navy", "#2b4a6f", 0.5)
    def column(self, k, c, d, z0, z1, r):
        k("marble", 0).cyl(c, d, z0, z1, r, 24)
        for i in range(12):  # flutes as raised fillets
            a = math.pi * i / 12; k("marble2", 0.003).box(c + r * math.cos(a) - 0.008, c + r * math.cos(a) + 0.008, z0, z1, d + r * math.sin(a) - 0.008, d + r * math.sin(a) + 0.006)
    def pier(self, k, x0, x1, z0, z1, outer):
        k("marble2", 0).box(x0, x1, z0, z1, 0, 0.05)
        c = (x0 + x1) / 2; self.column(k, c, 0.25 if outer else 0.15, z0, z1, 0.17 if outer else 0.1)
    def bay(self, k, x0, x1):
        a, b = x0 + 0.2, x1 - 0.2
        k("marble2", 0).box(x0, a, Z_SILL, Z_HEAD, 0, 0.05); k("marble2", 0).box(b, x1, Z_SILL, Z_HEAD, 0, 0.05)
        k("marble", 0.01).box(a - 0.06, b + 0.06, Z_SILL, Z_SILL + 0.04, 0, 0.12)
        for x in (a - 0.06, b - 0.02):  # moulded surround
            k("marble", 0.006).box(x, x + 0.08, Z_SILL + 0.04, Z_HEAD - 0.08, 0.0, 0.08)
        k("marble", 0.006).box(a - 0.06, b + 0.06, Z_HEAD - 0.12, Z_HEAD - 0.04, 0, 0.1)
        frame_grid(k, "navy", a + 0.04, b - 0.04, Z_SILL + 0.04, Z_HEAD - 0.12, 4, 0.72, 0.035, 0.05)
    def head(self, k, x0, x1):
        k("marble2", 0).box(x0, x1, Z_HEAD, H, 0, 0.1)
        k("marble", 0.006).box(x0, x1, Z_HEAD + 0.02, Z_HEAD + 0.06, 0, 0.14)  # capital line
        for i in range(int((x1 - x0) / 0.12)): x = x0 + i * 0.12 + 0.02; k("marble", 0.003).box(x, x + 0.06, H - 0.1, H - 0.04, 0.1, 0.15)
        k("marble", 0.008).box(x0, x1, H - 0.04, H, 0, 0.18)
    def slab(self, k, x0, x1):
        k("marble", 0.012).box(x0, x1, 0, 0.12, 0, 0.22); k("marble2", 0.008).box(x0, x1, 0.12, 0.2, 0, 0.14)
        k("marble2", 0).box(x0, x1, 0.2, Z_SILL, 0, 0.06)
        for i in range(int((x1 - x0) / 0.16)):  # balusters
            x = x0 + 0.08 + i * 0.16; k("marble", 0.0).cyl(x, 0.1, 0.2, Z_SILL - 0.02, 0.03, 12); k("marble", 0).ball(x, 0.1, 0.27, 0.04, 1, 1, 1.2, 12)
        k("marble", 0.006).box(x0, x1, Z_SILL - 0.03, Z_SILL, 0, 0.15)
    def crown(self, k, sc, W, night):
        k("marble", 0.012).box(-W / 2 - 0.15, W / 2 + 0.15, 0, 0.16, 0, 0.3)
        for i in range(int(W / 0.13)): x = -W / 2 + i * 0.13; k("marble2", 0.003).box(x, x + 0.07, 0.16, 0.24, 0.15, 0.27)
        k("marble", 0.01).box(-W / 2 - 0.2, W / 2 + 0.2, 0.24, 0.32, 0, 0.32)
        h = 1.3; w = W / 2 + 0.2
        k("marble", 0.015).prism([(-w, 0.32), (w, 0.32), (0, 0.32 + h)], 0.0, 0.3)
        k("marble2", 0.006).prism([(-w + 0.4, 0.42), (w - 0.4, 0.42), (0, 0.32 + h - 0.18)], 0.3, 0.26) if False else None
        k("marble2", 0.006).prism([(-w + 0.4, 0.42), (w - 0.4, 0.42), (0, 0.32 + h - 0.18)], 0.3, 0.32)
        # carved coin and laurels in the tympanum
        k("gold", 0.004).cyl(0, 0.0, 0.0, 0.0, 0.0, 4) if False else None
        disc = [(0.32 * math.cos(2 * math.pi * i / 48), 0.78 + 0.32 * math.sin(2 * math.pi * i / 48)) for i in range(48)]
        k("gold", 0.01).prism(disc, 0.3, 0.36); k("bronze", 0.004).prism([(0.18 * math.cos(2 * math.pi * i / 6), 0.78 + 0.18 * math.sin(2 * math.pi * i / 6)) for i in range(6)], 0.36, 0.38)
        for s in (-1, 1):
            for j in range(7): t = 0.3 + j * 0.28; k("marble", 0).ball(s * (0.42 + 0.12 * j), 0.32, 0.6 + 0.05 * math.sin(t) + j * 0.0, 0.07, 1.8, 0.5, 0.8, 12)
        for s in (-1, 0, 1): k("marble", 0.006).box(s * w - 0.12 if s else -0.12, s * w + 0.12 if s else 0.12, 0.32 + (h if s == 0 else 0), 0.62 + (h if s == 0 else 0), 0, 0.2)  # acroteria
    def base(self, k, sc, W, night):
        x0, x1 = -W / 2, W / 2; g = -2.6
        for x in (x0, x1 - self.P): self.pier(k, x, x + self.P, g + 0.75, 0, True)
        k("marble2", 0).box(x0 + self.P, x1 - self.P, g + 0.75, 0, 0, 0.05)
        for i in range(5): k("marble", 0.01).box(x0 - 0.1 - i * 0.05, x1 + 0.1 + i * 0.05, g + 0.3 + 0.09 * (4 - i), g + 0.39 + 0.09 * (4 - i), 0, 0.3 + i * 0.16)
        k("marble", 0.01).box(x0, x1, -0.16, 0, 0, 0.22)
        k("bronze", 0.008).box(-0.75, 0.75, g + 0.75, -0.55, 0.05, 0.1)
        for s in (-1, 1):
            for j in range(4): k("bronze", 0.006).box(s * 0.08 if s > 0 else -0.68, s * 0.68 if s > 0 else -0.08, g + 0.85 + j * 0.4, g + 1.17 + j * 0.4, 0.1, 0.13)
        for s in (-1, 1): k("gold", 0).ball(s * 0.12, 0.15, g + 1.45, 0.035)
        k("marble", 0.006).box(-0.95, 0.95, -0.55, -0.4, 0, 0.16)
        for s in (-1, 1): self.column(k, s * 1.15, 0.35, g + 0.75, -0.16, 0.13)
        mat("plate", "#1e3350", 0.4)
        for xa, xb in ((x0 + 0.75, -1.45), (1.45, x1 - 0.75)):
            k("gold", 0.008).box(xa - 0.05, xb + 0.05, -1.2, -0.6, 0.05, 0.08); k("plate", 0.004).box(xa, xb, -1.15, -0.65, 0.08, 0.09); SIGNS.append((xa, xb, -1.15, -0.65))
        street(k, sc, W, g, night, self.accent)

@style("ivss")
class Ivss(Style):
    back = "#dfe3e8"
    # airfield control tower: the floors are the glass cab, panes tilted out, white mullions, a catwalk with railings;
    # crown: cab roof, radar on a mast, beacon; base: the round shaft with slot windows on a low terminal building
    P = 0.4; accent = "#1aa3c9"; nb = 3
    def mats(self, night):
        mat("white", "#eef1f4", 0.3); mat("white2", "#d9dee4", 0.35); mat("rail", "#c9ced4", 0.3, 0.8); mat("dark", "#2b2e33", 0.5)
        mat("teal", self.accent, 0.4); mat("beacon", "#000", emit="#ff3b2f", es=30 if night else 4); mat("conc", "#d2ccc0", 0.85, kind="noise", col2="#bdb6a8", scale=2)
    def pier(self, k, x0, x1, z0, z1, outer):
        k("white", 0.01).box(x0, x1, z0, z1, 0, 0.1 if outer else 0.05)
        if outer: k("white2", 0.006).box(x0 + 0.08, x1 - 0.08, z0, z1, 0.1, 0.13)
    def bay(self, k, x0, x1):
        # panes tilted out at the top: thin white mullions, a sloped sill
        for i in range(4):
            x = x0 + (x1 - x0) * i / 3
            k("white", 0.004).poly([(x - 0.025, 0.0, Z_SILL), (x + 0.025, 0.0, Z_SILL), (x + 0.025, -0.22, Z_HEAD), (x - 0.025, -0.22, Z_HEAD),
                                    (x - 0.025, -0.05, Z_SILL), (x + 0.025, -0.05, Z_SILL), (x + 0.025, -0.27, Z_HEAD), (x - 0.025, -0.27, Z_HEAD)],
                                   [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (3, 2, 6, 7), (0, 3, 7, 4), (1, 5, 6, 2)])
        k("teal", 0.004).box(x0, x1, Z_HEAD - 0.04, Z_HEAD, 0, 0.28)
    def head(self, k, x0, x1):
        k("white", 0.01).box(x0, x1, Z_HEAD, H, 0, 0.3); k("teal", 0.004).box(x0, x1, H - 0.06, H - 0.03, 0.3, 0.31)
    def slab(self, k, x0, x1):
        k("white", 0.012).box(x0, x1, 0.05, 0.16, 0, 0.42)      # catwalk deck
        for i in range(int((x1 - x0) / 0.2)): x = x0 + 0.1 + i * 0.2; k("rail", 0.0).cyl(x, 0.4, 0.16, Z_SILL + 0.1, 0.008, 8)
        k("rail", 0.0).cylx(x0, x1, 0.4, Z_SILL + 0.1, 0.015, 12); k("rail", 0.0).cylx(x0, x1, 0.4, 0.27, 0.008, 8)
        for i in range(int((x1 - x0) / 0.5)): x = x0 + 0.25 + i * 0.5; k("white2", 0.004).prism([(x - 0.02, 0.05), (x + 0.02, 0.05), (x + 0.02, 0.0), (x - 0.02, -0.0)], 0.0, 0.4) if False else None
        k("white2", 0.006).box(x0, x1, 0.16, Z_SILL, 0, 0.05)
    def crown(self, k, sc, W, night):
        k("white", 0.015).box(-W / 2 - 0.2, W / 2 + 0.2, 0, 0.2, 0, 0.5); k("teal", 0.006).box(-W / 2 - 0.2, W / 2 + 0.2, 0.08, 0.12, 0.5, 0.51)
        k("white2", 0.01).prism([(-W / 2, 0.2), (W / 2, 0.2), (W / 2 - 0.6, 0.55), (-W / 2 + 0.6, 0.55)], 0.0, 0.4)
        k("dark", 0.006).cyl(0, 0.0, 0.55, 1.6, 0.05, 16); k("white", 0.01).box(-0.8, 0.8, 1.6, 1.72, -0.05, 0.08)
        for i in range(12): x = -0.75 + i * 0.136; k("white2", 0.003).box(x, x + 0.06, 1.62, 1.7, 0.08, 0.1)
        k("dark", 0.006).box(-0.1, 0.1, 1.45, 1.6, -0.1, 0.1)
        for s in (-1, 1): k("dark", 0.004).cyl(s * (W / 2 - 0.5), 0.0, 0.55, 1.2, 0.015, 8); k("beacon", 0).ball(s * (W / 2 - 0.5), 0.0, 1.22, 0.045)
        k("beacon", 0).ball(0, 0.0, 1.8, 0.05)
    def base(self, k, sc, W, night):
        g = -4.8; x0, x1 = -W / 2, W / 2
        k("white", 0.015).box(x0 - 0.2, x1 + 0.2, -0.2, 0, 0, 0.5)
        k("white2", 0.01).prism([(x0, -0.2), (x1, -0.2), (0.9, -0.9), (-0.9, -0.9)], 0.0, 0.4)
        # shaft
        k("white", 0.0).cyl(0, 0.0, g + 1.6, -0.9, 0.75, 64)
        for j in range(8): k("teal", 0.0).cyl(0, 0.0, g + 1.7 + j * 0.27, g + 1.72 + j * 0.27, 0.752, 64)
        for j in range(6): k("dark", 0.004).box(-0.06, 0.06, g + 1.9 + j * 0.33, g + 2.1 + j * 0.33, 0.74, 0.77)
        # low terminal with the door and the sign plates
        k("conc").box(x0 - 0.6, x1 + 0.6, g + 0.3, g + 1.6, 0, 0.3); k("white", 0.01).box(x0 - 0.7, x1 + 0.7, g + 1.6, g + 1.75, 0, 0.4)
        k("glassL", 0).box(-0.8, 0.8, g + 0.3, g + 1.3, 0.3, 0.31); frame_grid(k, "rail", -0.8, 0.8, g + 0.3, g + 1.3, 4, 0.8, 0.035, 0.04)
        mat("plate", "#f7fbff", 0.4)
        for xa, xb in ((x0 - 0.4, -1.0), (1.0, x1 + 0.4)):
            k("teal", 0.006).box(xa - 0.05, xb + 0.05, g + 0.85, g + 1.45, 0.3, 0.34); k("plate", 0.004).box(xa, xb, g + 0.9, g + 1.4, 0.34, 0.35); SIGNS.append((xa, xb, g + 0.9, g + 1.4))
        street(k, sc, W + 1.2, g, night, self.accent)

# ------------------------------------------------------------------ render jobs
SIGNS, LAMPS, HOLES = [], [], []

def common(night):
    MATS.pop("glassL", None); MATS["glassL"] = glass_mat("glassL", "#e9f1f6", 0.25)
    MATS["glass"] = glass_mat("glass", "#d9e8f2", 0.3)

def cut_holes(sc):
    """Boolean cut every hole through the wall parts it names."""
    for i, (pts, names) in enumerate(HOLES):
        c = Part(MATS["card"] if "card" in MATS else list(MATS.values())[0], 0); c.prism(pts, -0.6, 2.0); ob = c.done(f"cut{i}")
        ob.hide_render = True; ob.display_type = "WIRE"
        for o in list(sc.objects):
            if o.type == "MESH" and o.name.split(".")[0] in names:
                m = o.modifiers.new(f"cut{i}", "BOOLEAN"); m.operation = "DIFFERENCE"; m.object = ob; m.solver = "EXACT"
    HOLES.clear()

def render(sc, path):
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)

def job_storey(hid, night, state):
    S = STY[hid]; sc = scene(night); common(night); S.mats(night); k = Kit(); HOLES.clear()
    P = S.P; nb = 3; W = 2 * P + nb * B; x0 = -W / 2
    bays = [x0 + P + i * B for i in range(nb)]
    for i, bx in enumerate(bays):
        S.bay(k, bx + 0.07, bx + B - 0.07); S.head(k, bx, bx + B)
        S.pier(k, bx - 0.07, bx + 0.07, Z_SILL, Z_HEAD, False) if i > 0 else None
        a, b = S.opening(bx, bx + B)
        k("glass", 0).box(bx, bx + B, Z_SILL, Z_HEAD, -0.03, -0.02)
        room(sc, k, bx, bx + B, Z_SILL, Z_HEAD, state, S.accent, night)
    S.pier(k, bays[-1] + B - 0.07, bays[-1] + B + 0.0, Z_SILL, Z_HEAD, False)
    S.pier(k, bays[0] - 0.0, bays[0] + 0.07, Z_SILL, Z_HEAD, False)
    S.pier(k, x0, x0 + P, Z_SILL, Z_HEAD, True); S.pier(k, x0 + W - P, x0 + W, Z_SILL, Z_HEAD, True)
    S.slab(k, x0 - 0.3, x0 + W + 0.3)
    mat("back", S.back, 0.8)
    k("back", 0).box(x0, x0 + W, 0, Z_SILL + 0.01, -0.06, -0.01); k("back", 0).box(x0, x0 + W, Z_HEAD - 0.01, H, -0.06, -0.01)
    for xa, xb in [(x0, x0 + P + 0.07), (x0 + W - P - 0.07, x0 + W)] + [(bx - 0.07, bx + 0.07) for bx in bays[1:]]:
        k("back", 0).box(xa, xb, 0, H, -0.06, -0.01)
    for xa, xb in ((x0, x0 + P), (x0 + W - P, x0 + W)):
        S.head(k, xa, xb)
        S.pier(k, xa, xb, 0, Z_SILL, True) if False else None
    # copies above and below (outside the frame) so the shadows across the floor line are right
    kk = Kit(); S.slab(kk, x0 - 1, x0 + W + 1)
    for p in kk.values():
        ob = p.done("above")
        if ob: ob.location.z = H; ob.visible_camera = False
    k.finish(); cut_holes(sc)
    camera(sc, x0, x0 + W, 0, H)
    render(sc, os.path.join(OUT, f"{hid}-{'night' if night else 'noon'}-storey-{state}.png"))
    return dict(P=P, W=W, nb=nb)

def job_piece(hid, night, kind):
    S = STY[hid]; sc = scene(night); common(night); S.mats(night); k = Kit(); SIGNS.clear(); LAMPS.clear()
    W = 2 * S.P + ((S.nb_base or S.nb) if kind in ("base", "setback") else S.nb) * B
    if kind == "crown": S.crown(k, sc, W, night)
    elif kind == "setback": S.crown(k, sc, W, night, gear=False)
    else: S.base(k, sc, W, night)
    k.finish(); cut_holes(sc)
    # frame: the bounding box of everything the camera sees, cut at z=0 (crown from 0 up, base from 0 down)
    zs, xs = [], []
    for o in sc.objects:
        if o.type != "MESH" or not o.visible_camera: continue
        for c in o.bound_box:
            v = o.matrix_world @ Vector(c); xs.append(v.x); zs.append(v.z)
    if kind in ("crown", "setback"): z0, z1 = 0.0, max(zs) + 0.05
    else: z0, z1 = min(zs) - 0.02, 0.0
    xa, xb = min(min(xs) - 0.05, -W / 2), max(max(xs) + 0.05, W / 2)
    camera(sc, xa, xb, z0, z1)
    tag = "night" if night else "noon"
    render(sc, os.path.join(OUT, f"{hid}-{tag}-{kind}.png"))
    px = lambda x: (x - xa) * PPU; pz = lambda z: (z1 - z) * PPU
    return dict(x0=xa, x1=xb, z0=z0, z1=z1, W=W, signs=[[px(a), pz(d), px(b), pz(c)] for a, b, c, d in SIGNS], lamps=[[px(x), pz(z)] for x, z in LAMPS])

meta_path = os.path.join(OUT, "meta.json")
META = json.load(open(meta_path)) if os.path.exists(meta_path) else {}
kinds = os.environ.get("FM_KINDS", "crown,setback,base,idle,work,closed").split(",")
tods = os.environ.get("FM_TODS", "noon,night").split(",")
for hid in STY:
    if ONLY and hid not in ONLY: continue
    m = META.setdefault(hid, {})
    for tod in tods:
        night = tod == "night"
        for kd in kinds:
            if kd == "setback" and hid != "core": continue
            try:
                if kd in ("crown", "base", "setback"): m[f"{kd}"] = job_piece(hid, night, kd)
                else: m["storey"] = job_storey(hid, night, kd)
            except Exception:
                import traceback; print("JOBFAIL", hid, tod, kd); traceback.print_exc()
            json.dump(META, open(meta_path, "w"), indent=1)
print("DONE fronts")
