# Town v3 preview (the owner, 2026-12-17: "spacing the building apart with each other, the the garden the pond and other
# amusement to full fill the emptiness"; "this is a city design, make a fun and spacing good city, maybe can add the globe
# in the middle for more fun"). A ring city: the globe plaza in the middle (the owner's idea), the 9 project houses on a
# ring round it, each in its own wedge between avenues, gardens and ponds in front, trees behind; an outer ring road;
# round it a river with a harbour, an amusement park, a park with a pond, a sports field, a playground, a picnic meadow.
# No houses but the 9 projects (the owner: "no unused house"). Renders: whole + close (3 turns, the drag preview), noon, night.
# Run: blender -b -P city_v3.py -- <town scripts dir> <spec.json> <out dir>
import sys, os, math
argv = sys.argv[sys.argv.index("--") + 1:]
HERE = os.path.dirname(os.path.abspath(__file__)); HALL_SRC = open(os.path.join(HERE, "free_hall.py"), encoding="utf-8").read()   # read before ring_preview resets HERE
src = open(os.path.join(HERE, "ring_preview.py"), encoding="utf-8").read().split("# ---------- the scene ----------")[0]
exec(src)
import bpy
exec(HALL_SRC)   # the Free work hall (sessions with no plan)
from mathutils import Vector

R_PLAZA, R_IN, R_HOUSE, R_OUT, H = 4.0, 4.8, 9.6, 14.6, 19.0
ANG = [math.radians(-90 + 40 * k) for k in range(N)]                      # house k sits at angle ANG[k], core at the top
pol = lambda r, a: (r * math.cos(a), r * math.sin(a))

def group(fn, x, y, ang):
    before = set(bpy.context.scene.collection.objects); fn(0, 0)
    root = bpy.data.objects.new("g", None); bpy.context.scene.collection.objects.link(root)
    for o in set(bpy.context.scene.collection.objects) - before:
        if o is not root and o.parent is None: o.parent = root
    root.location = (*B(x, y), 0); root.rotation_euler = (0, 0, -ang)
def rbox(name, m, cx, cy, L, W, z0, z1, ang):
    o = obj(name, lambda: bpy.ops.mesh.primitive_cube_add(size=1), m, (*B(cx, cy), (z0 + z1) / 2), rot=(0, 0, -ang), scale=(L, W, z1 - z0)); return o
def disk(name, m, r, z0, z1, x=0, y=0, seg=96): return cyl(name, m, x, y, z0, z1, r, seg)
def torus(name, m, x, y, z, R, r, rot):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=96, minor_segments=12, location=(*B(x, y), z), rotation=rot)
    o = bpy.context.object; o.name = name; o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o

def globe(night):
    gold = mat("gold", "#e2b64a", 0.25, 0.9); ocean = mat("ocean", "#2f86d6", 0.15, 0.1, "#4aa8ff" if night else None)
    land = mat("land", "#6cc070", 0.5, 0.0, "#7fe08a" if night else None)
    disk("pool", mat("stone", "#cdbb9c", 0.9), 2.4, 0.02, 0.2); disk("poolw", mat("water", "#3f8fc7" if not night else "#1d3d66", 0.05, 0.2), 2.25, 0.02, 0.19)
    cyl("ped", mat("stone2", "#b9a688", 0.9), 0, 0, 0.19, 0.9, 0.35, 32, 0.22)
    ball("globe", ocean, 0, 0, 2.2, 1.25)
    for k in range(7):   # continents: raised patches on the sphere
        a, b = k * 0.9, (k % 3 - 1) * 0.45
        d = Vector((math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b)))
        o = ball("land", land, 0, 0, 0, 0.42 + 0.12 * (k % 2), 1.3, 1.0, 0.35); o.location = Vector((0, 0, 2.2)) + d * 1.12
        o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    for k in range(6): torus("mer", gold, 0, 0, 2.2, 1.34, 0.025, (math.radians(90), 0, math.radians(30 * k)))
    for z, R in [(0, 1.34), (0.6, 1.2), (-0.6, 1.2)]: torus("lat", gold, 0, 0, 2.2 + z, R, 0.025, (0, 0, 0))
    for k, t in enumerate([20, -35, 60]): torus("orbit", gold, 0, 0, 2.2, 1.75 + 0.12 * k, 0.03, (math.radians(t), math.radians(15 * k), 0))
    for k in range(12):  # fountain jets round the globe
        x, y = pol(1.9, k * math.pi / 6); cyl("jet", mat("spray", "#d8f1ff", 0.1, 0, "#bfe8ff" if night else None), x, y, 0.19, 0.75, 0.03, 8, 0.01)
    if night:
        plight(0, 0, 4.2, 400, "#bfe0ff", 0.5)
        for k in range(4): x, y = pol(2.8, k * math.pi / 2 + 0.4); plight(x, y, 0.4, 40, "#9fd0ff", 0.2)

def ferris(x, y, night):
    steel = mat("ferris", "#e8eef3", 0.3, 0.6); cab = [mat("cab" + c, c, 0.4) for c in ["#e74c3c", "#f1c40f", "#3498db", "#2ecc71"]]
    cz, R = 2.6, 2.0
    for s in (-0.25, 0.25):
        torus("rim", steel, x, y + s, cz, R, 0.04, (math.radians(90), 0, 0))
        for k in range(2):
            o = rbox("leg", steel, x + (k - 0.5) * 1.2, y + s, 0.06, 0.08, 0, cz, 0); o.rotation_euler = (0, math.radians(18 if k else -18), 0)
    for k in range(12):
        a = k * math.pi / 6; o = rbox("spoke", steel, x + math.cos(a) * R / 2, y, 0.03, 0.03, 0, 1, 0)
        o.scale = (R, 0.03, 0.03); o.location = (*B(x + math.cos(a) * R / 2, y), cz + math.sin(a) * R / 2); o.rotation_euler = (0, -a, 0)
        box("cab", cab[k % 4], x + math.cos(a) * R - 0.14, y - 0.18, cz + math.sin(a) * R - 0.32, x + math.cos(a) * R + 0.14, y + 0.18, cz + math.sin(a) * R - 0.05)
        if night: ball("bulb", mat("bulb", "#fff1c2", 0.2, 0, "#ffd27a"), x + math.cos(a) * R, y - 0.27, cz + math.sin(a) * R, 0.05)
    cyl("hub", steel, x, y - 0.3, cz - 0.15, cz + 0.15, 0.15, 16)
    if night: plight(x, y - 1.0, cz, 120, "#ffcf7a", 0.6)

def carousel(x, y, night):
    disk("cbase", mat("cbase", "#f4e4cc", 0.5), 1.1, 0, 0.15, x, y, 48)
    for k in range(12):
        x2, y2 = x + math.cos(k * math.pi / 6) * 0.85, y + math.sin(k * math.pi / 6) * 0.85
        cyl("cpole", mat("gold", "#e2b64a", 0.25, 0.9), x2, y2, 0.15, 1.0, 0.025, 8)
        ball("horse", mat("horse" + str(k % 3), ["#fdfdfd", "#ff8fb1", "#8fd3ff"][k % 3], 0.4), x2, y2, 0.5, 0.14, 1.6, 0.7, 0.8)
    for k in range(12):
        c = "#e74c3c" if k % 2 == 0 else "#fff4e2"; a0 = k * math.pi / 6
        o = cyl("croof", mat("cr" + c, c, 0.5), x, y, 1.0, 1.6, 1.25, 3, 0.05); o.rotation_euler = (0, 0, -a0); o.scale = (1, 0.5, 1)
    cyl("croofc", mat("cr#e74c3c", "#e74c3c", 0.5), x, y, 1.0, 1.65, 1.2, 24, 0.05); ball("ctop", mat("gold", "#e2b64a", 0.25, 0.9), x, y, 1.72, 0.1)
    if night: plight(x, y, 0.8, 80, "#ffd27a", 0.4)

def balloon_stand(x, y):
    for k in range(5): ball("bal", mat("bal" + str(k), ["#e74c3c", "#f1c40f", "#3498db", "#2ecc71", "#e84393"][k], 0.3), x + (k % 3) * 0.12, y + (k // 3) * 0.12, 0.9 + 0.08 * k, 0.09, 1, 1, 1.2)
    box("cart", mat("cart", "#fff4e2", 0.5), x - 0.15, y - 0.1, 0, x + 0.25, y + 0.2, 0.3)

def pond(x, y, rx, ry, night):
    o = disk("pondrim", mat("stone", "#cdbb9c", 0.9), 1.0, -0.01, 0.04, x, y); o.scale = (rx + 0.1, ry + 0.1, 1)
    o = disk("pond", mat("water", "#3f8fc7" if not night else "#1d3d66", 0.05, 0.2), 1.0, -0.01, 0.05, x, y); o.scale = (rx, ry, 1)
    for k in range(3):
        dx, dy = x + (k - 1) * rx * 0.4, y + (k % 2) * 0.2 * ry
        ball("duck", mat("duck", "#fdfdfd", 0.5), dx, dy, 0.08, 0.06, 1.3, 1, 0.8); ball("dh", mat("duckh", "#2f7d4a", 0.5), dx + 0.06, dy, 0.14, 0.035)
    ball("lily", mat("lily", "#3f9e4a", 0.6), x + rx * 0.5, y - ry * 0.3, 0.05, 0.12, 1, 1, 0.1)

def build_v3(night):
    sc = reset()
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; sc.render.film_transparent = False
    light(sc, night)
    grass = mat("grass", "#9ccc78" if not night else "#6f9a58", 0.95); road = mat("road", "#8f857b", 0.9); line = mat("line", "#f4e7b0", 0.6)
    paving = mat("paving", "#e6d6b4", 0.85); walk = mat("walk", "#e6d9c4", 0.85)
    box("ground", grass, -H, -H, -0.3, H, H, 0.0)
    # roads: outer ring, avenues between the houses, inner ring round the globe plaza; 4 roads out to the edges
    disk("outerwalk", walk, R_OUT + 0.95, 0, 0.008); disk("outer", road, R_OUT + 0.8, 0, 0.01); disk("innergrass", grass, R_OUT, 0, 0.012)
    for k in range(N):
        a = ANG[k] + math.radians(20); mx, my = pol((R_IN + R_OUT) / 2, a)
        rbox("ave", walk, mx, my, R_OUT - R_IN + 0.2, 1.12, 0, 0.014, a); rbox("ave", road, mx, my, R_OUT - R_IN + 0.2, 0.8, 0, 0.016, a)
        for d in range(int((R_OUT - R_IN) / 0.45)):
            px, py = pol(R_IN + 0.2 + d * 0.45, a); rbox("ln", line, px, py, 0.22, 0.04, 0, 0.018, a)
    for a in [0, math.pi / 2, math.pi, 3 * math.pi / 2]:
        mx, my = pol((R_OUT + H) / 2 + 0.4, a); rbox("out", walk, mx, my, H - R_OUT + 0.4, 1.12, 0, 0.008, a); rbox("out", road, mx, my, H - R_OUT + 0.4, 0.8, 0, 0.01, a)
    disk("innerwalk", walk, R_IN + 0.15, 0, 0.017); disk("inner", road, R_IN, 0, 0.018); disk("plaza", paving, R_PLAZA, 0, 0.02)
    for k in range(24):
        a = k * math.pi / 12; px, py = pol(R_PLAZA - 0.6, a); rbox("pv", mat("pavingl", "#cbb68e", 0.85), px, py, 1.0, 0.05, 0, 0.022, a)
    globe(night)
    for k in range(6): a = k * math.pi / 3 + 0.3; px, py = pol(3.3, a); bench(px, py, k % 2 == 0)
    for k in range(8): a = k * math.pi / 4; px, py = pol(3.7, a); lamp_post(px, py, night)
    for k in range(10): a = k * 0.63; px, py = pol(3.0 + (k % 3) * 0.2, a); robot(px, py, night)
    # the 9 houses on their ring, each on its lot; a garden or a pond in front, trees behind, a traffic light at its avenue
    lotm = mat("lot", "#efdcbc", 0.85)
    for k, s in enumerate(SPEC["buildings"]):
        hx, hy = pol(R_HOUSE, ANG[k])
        box("lot", lotm, hx - 1.75, hy - 1.75, 0, hx + 1.75, hy + 1.75, 0.02)
        lot_house(s, hx, hy, night)
        gx, gy = pol(R_IN + 1.55, ANG[k])
        if k % 2 == 0: pond(gx, gy, 0.75, 0.5, night)
        else: flower_bed(gx - 0.5, gy - 0.35, gx + 0.5, gy + 0.35)
        for j in (-1, 1): tx, ty = pol(R_IN + 1.6, ANG[k] + j * 0.2); tree(tx, ty, 0.8, k + j)
        for j in range(3): tx, ty = pol(R_OUT - 1.1, ANG[k] + (j - 1) * 0.22); tree(tx, ty, rnd.uniform(0.9, 1.3), k + j)
        for j in (-1, 1): bx, by = pol(R_HOUSE + 2.3, ANG[k] + j * 0.12); bench(bx, by, True)
        lx, ly = pol(R_IN + 0.9, ANG[k] + math.radians(20) + 0.16); traffic_light(lx, ly, night, k % 3)
        lx, ly = pol(R_OUT - 0.3, ANG[k] + math.radians(20) - 0.06); lamp_post(lx, ly, night)
        rx_, ry_ = pol(R_HOUSE - 1.0, ANG[k] + 0.3); robot(rx_, ry_, night)
    # cars on the rings and avenues
    cols = ["#e74c3c", "#3498db", "#f39c12", "#9b59b6", "#1abc9c", "#e84393", "#2ecc71", "#fd7e14"]
    for n in range(16):
        a = n * 2 * math.pi / 16 + 0.1; x, y = pol(R_OUT + 0.4 + (0.18 if n % 2 else -0.18), a)
        group(lambda X, Y, n=n: car(X, Y, True, cols[n % 8], night, bus=(n % 5 == 0)), x, y, a + math.pi / 2)
    for n in range(8):
        a = n * 2 * math.pi / 8 + 0.4; x, y = pol(R_IN - 0.4, a)
        group(lambda X, Y, n=n: car(X, Y, True, cols[(n + 3) % 8], night), x, y, a + math.pi / 2)
    for k in range(N):
        a = ANG[k] + math.radians(20); x, y = pol(R_IN + 2.5 + (k % 3) * 2.5, a)
        group(lambda X, Y, k=k: car(X, Y, True, cols[(k + 5) % 8], night), x, y, a)
    # outside the ring: river with harbour (west), amusement park (north-east), park with pond (south-west), sports (south-east),
    # playground (north), picnic meadow (east)
    water = mat("water", "#3f8fc7" if not night else "#1d3d66", 0.05, 0.2)
    box("bank", mat("sandbank", "#d9c08f", 0.95), -H, -H, 0, -H + 3.9, H, 0.012); box("river", water, -H, -H, 0, -H + 3.4, H, 0.03)
    box("bridge", mat("bridge", "#c9b99f", 0.7), -H - 0.1, -0.5, 0.03, -H + 4.1, 0.5, 0.2)
    for s in (-0.5, 0.46): box("rail", mat("rail", "#7d6f5e", 0.5, 0.4), -H - 0.1, s, 0.2, -H + 4.1, s + 0.04, 0.34)
    for k in range(3):
        yy = -H + 1.4 + k * 1.7; box("dock", mat("dock", "#8a6844", 0.8), -H + 1.6, yy, 0.03, -H + 3.9, yy + 0.35, 0.12)
        bx, by = -H + 0.9, yy + 0.75; hull = mat("hull" + str(k), ["#e8eef3", "#c0392b", "#2c6e9e"][k], 0.35)
        box("hull", hull, bx - 0.55, by - 0.18, 0.03, bx + 0.45, by + 0.18, 0.2); box("cabin", mat("white", "#f4f2ee", 0.35), bx - 0.35, by - 0.12, 0.2, bx + 0.05, by + 0.12, 0.38)
        if k == 0: cyl("mast", mat("rail", "#7d6f5e", 0.5, 0.4), bx + 0.15, by, 0.2, 1.2, 0.015, 8)
    lx, ly = -H + 1.0, -H + 0.8
    cyl("lhbase", mat("stone2", "#b9a688", 0.9), lx, ly, -0.05, 0.15, 0.45)
    for k in range(6): cyl("lh", mat("lh" + str(k % 2), "#f4f2ee" if k % 2 == 0 else "#d0342c", 0.4), lx, ly, 0.15 + k * 0.32, 0.47 + k * 0.32, 0.26 - k * 0.018, 24, 0.26 - (k + 1) * 0.018)
    cyl("lhlamp", mat("lhlamp", "#fff2c0", 0.1, 0, "#fff0b0"), lx, ly, 2.07, 2.32, 0.15); cyl("lhcap", mat("red2", "#c8342a", 0.45), lx, ly, 2.32, 2.55, 0.18, 24, 0.02)
    if night: plight(lx, ly, 2.2, 160, "#fff0b0", 0.2)
    ferris(13.6, -14.8, night); carousel(16.6, -11.2, night); balloon_stand(11.0, -16.6, ); balloon_stand(17.2, -15.5)
    box("amz", paving, 9.6, -H + 0.3, 0, H - 0.3, -9.9, 0.006)
    pond(-12.6, 13.2, 2.0, 1.3, night); flower_bed(-15.8, 9.6, -14.6, 10.4); flower_bed(-11.0, 16.4, -9.8, 17.4)
    for k in range(10): tree(rnd.uniform(-14.4, -9.0), rnd.uniform(15.6, 18.4), rnd.uniform(0.9, 1.3), k)
    sport(10.0, 12.2, night)
    playground(-1.5, -18.2, night)
    for k in range(4): bench(15.6 + (k % 2) * 1.2, 1.5 + k * 0.9, False)
    for k in range(70):   # trees on the open grass outside the ring, clear of roads, water and the parks' pieces
        x, y = rnd.uniform(-H + 4.2, H - 0.4), rnd.uniform(-H + 0.4, H - 0.4)
        if math.hypot(x, y) < R_OUT + 1.6: continue
        if any(abs(c) < 1.0 for c in (x, y)): continue
        busy = [(9.3, -H, H, -9.6), (9.6, 11.9, 15.9, 15.9), (-2.0, -H, 1.8, -15.4), (-15.2, 11.4, -10.2, 15.0)]
        if any(a0 < x < a1 and b0 < y < b1 for a0, b0, a1, b1 in busy): continue
        tree(x, y, rnd.uniform(0.9, 1.4), k)
    clear_lot(); free_hall(night, mat)   # after the meadow trees: the hall's lot is cleared, the other trees keep their sizes
    if night: hx, hy = HALL_TOWN; plight(hx, hy, 0.6, 40, "#ffd88a")
    return sc

def shoot_at(sc, name, scale, turn_deg):
    cam = sc.camera; cam.data.ortho_scale = scale; cam.data.shift_y = 0
    a = math.radians(-45 + turn_deg); off = Vector((30 * math.cos(a) * 1.4142, 30 * math.sin(a) * 1.4142, 30))
    cam.location = Vector((0, 0, 0.6)) + off; cam.rotation_euler = (Vector((0, 0, 0.6)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUTDIR, name); bpy.ops.render.render(write_still=True)

for night in (False, True):
    sc = build_v3(night); tag = "night" if night else "noon"
    shoot_at(sc, f"v3-whole-{tag}.png", 50, 0)
    shoot_at(sc, f"v3-close-{tag}.png", 22, 0)
    if not night:
        for t in (30, 60): shoot_at(sc, f"v3-close-turn{t}-{tag}.png", 22, t)
print("DONE v3")
