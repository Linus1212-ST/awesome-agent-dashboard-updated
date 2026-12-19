# The Free work hall (the owner, 2026-12-19: "the office view and galaxy view not having free style session, Add a way to
# display them"; picked "C. Walkers in the street, ships in space", note "when done it come to option A", read as "1. A
# session that ends goes to the hall"). Sessions with no plan walk the town streets while they run; one that ends walks
# into this hall. Not a project house: one shared co-working hall on the east meadow, by the road out, its front to the road.
# A glass hall under a wave timber roof, shared tables inside, a terrace with umbrellas, a lit FREE WORK sign.
# Built in the hall's own space (Blender coords, front to -y), parented to root-hall at the lot; exported as mesh "hall".
import math
import bpy, bmesh

HALL_TOWN = (17.3, -2.5)          # town coords (the ring's map); the engine's coords are (x, -y)
HALL_LOT = 1.5                    # half size of its lot
HALL_DOOR = (0.0, -0.95)          # the door in the hall's own space (front face at -0.8, the step out to -0.95)

def _wave_roof(M, x0, x1, y0, y1, z, amp, waves, th, seg=48):
    """A timber roof that rolls in waves along x: top skin, soffit, edges; seg pieces along x."""
    top, bot = [], []
    for i in range(seg + 1):
        x = x0 + (x1 - x0) * i / seg; h = z + amp * (0.5 + 0.5 * math.sin(math.pi * 2 * waves * i / seg - math.pi / 2))
        top.append((x, h)); bot.append((x, h - th))
    bm = M["roofwood"].bm
    def quad(a, b, c, d): bm.faces.new([bm.verts.new(a), bm.verts.new(b), bm.verts.new(c), bm.verts.new(d)])
    for i in range(seg):
        (xa, za), (xb, zb) = top[i], top[i + 1]; (_, wa), (_, wb) = bot[i], bot[i + 1]
        quad((xa, y0, za), (xb, y0, zb), (xb, y1, zb), (xa, y1, za))            # top skin
        quad((xa, y1, wa), (xb, y1, wb), (xb, y0, wb), (xa, y0, wa))            # soffit
        quad((xa, y0, wa), (xb, y0, wb), (xb, y0, zb), (xa, y0, za))            # front edge
        quad((xa, y1, za), (xb, y1, zb), (xb, y1, wb), (xa, y1, wa))            # back edge
    for (x, h), (_, w) in ((top[0], bot[0]), (top[-1], bot[-1])):
        quad((x, y0, w), (x, y0, h), (x, y1, h), (x, y1, w))
    # standing seams on the top skin (raised battens along y) and a dark trim on the front and back edges
    for i in range(0, seg + 1, 3):
        x, h = top[i]; M["seam"].box(x - 0.008, y0, h - 0.005, x + 0.008, y1, h + 0.014)
    for i in range(seg):
        (xa, za), (xb, zb) = top[i], top[i + 1]; (_, wa), (_, wb) = bot[i], bot[i + 1]
        for yy in (y0 - 0.012, y1):
            M["seam"].add([(xa, yy, wa - 0.004), (xb, yy, wb - 0.004), (xb, yy, zb + 0.006), (xa, yy, za + 0.006)], [(0, 1, 2, 3)])
    # slats under the soffit, along y, following the wave
    for i in range(0, seg + 1, 2):
        x, h = bot[i]; M["slat"].box(x - 0.012, y0 + 0.04, h - 0.02, x + 0.012, y1 - 0.04, h)
    return top

def free_hall(night, mat):
    m = lambda n, c, r=0.6, me=0.0, e=None: mat("fh-" + n, c, r, me, e)
    mats = {"pave": m("pave", "#ddd2bd", 0.85), "plinth": m("plinth", "#bdb3a3", 0.8), "glass": m("glass", "#4f7fae", 0.06, 0.2),
            "mull": m("mull", "#2b3035", 0.35, 0.6), "roofwood": m("roofwood", "#b07a46", 0.7), "slat": m("slat", "#d4a66f", 0.6), "seam": m("seam", "#8a5a32", 0.55),
            "steel": m("steel", "#3a4046", 0.35, 0.7), "floor": m("floor", "#c9a47a", 0.55), "table": m("table", "#e8d5b4", 0.5),
            "chair": m("chair", "#3f6f8f", 0.5), "laptop": m("laptop", "#c8ccd0", 0.3, 0.6), "screen": m("screen", "#9fd8ff", 0.2, 0, "#9fd8ff"),
            "pot": m("pot", "#8a5a3c", 0.8), "leaf": m("leaf", "#4f8f4a", 0.8), "leaf2": m("leaf2", "#6aa85a", 0.8),
            "umb": m("umb", "#f2a600", 0.6), "umb2": m("umb2", "#f8f1e2", 0.6), "lamp": m("lamp", "#ffe2a8", 0.3, 0, "#ffd88a"),
            "sign": m("sign", "#ffd34d", 0.3, 0, "#ffc94a"), "signback": m("signback", "#23272b", 0.5), "bike": m("bike", "#2f3a44", 0.4, 0.6),
            "door": m("door", "#2b3035", 0.35, 0.6), "warm": m("warm", "#f6dca6", 0.2, 0, "#f3c879" if night else None)}
    Mesh = globals()["Mesh"]
    M = {k: Mesh("fh-" + k, v) for k, v in mats.items()}
    L = HALL_LOT
    # lot, plinth, the path to the road
    M["pave"].box(-L, -L, 0, L, L, 0.022)
    M["plinth"].box(-1.3, -0.9, 0.022, 1.3, 0.9, 0.06)
    M["pave"].box(-0.35, -L - 0.62, 0, 0.35, -L, 0.02)                          # path out to the east road's walk
    # floor and the glass walls: panels with mullions every 0.2, a door pair in the middle of the front
    X0, X1, Y0, Y1, Z0, Z1 = -1.2, 1.2, -0.8, 0.8, 0.06, 0.78
    M["floor"].box(X0, Y0, Z0, X1, Y1, Z0 + 0.012)
    def wall(ax, a0, a1, fixed, door=False):
        n = int(round((a1 - a0) / 0.2))
        for i in range(n + 1):
            a = a0 + (a1 - a0) * i / n
            if door and abs(a) < 0.19: continue
            if ax == "x": M["mull"].box(a - 0.012, fixed - 0.012, Z0, a + 0.012, fixed + 0.012, Z1)
            else: M["mull"].box(fixed - 0.012, a - 0.012, Z0, fixed + 0.012, a + 0.012, Z1)
        for z in (Z0 + 0.02, 0.46, Z1 - 0.01):
            if ax == "x":
                if door and z < 0.5: M["mull"].box(a0, fixed - 0.014, z - 0.01, -0.2, fixed + 0.014, z + 0.01); M["mull"].box(0.2, fixed - 0.014, z - 0.01, a1, fixed + 0.014, z + 0.01)
                else: M["mull"].box(a0, fixed - 0.014, z - 0.01, a1, fixed + 0.014, z + 0.01)
            else: M["mull"].box(fixed - 0.014, a0, z - 0.01, fixed + 0.014, a1, z + 0.01)
        if ax == "x":
            if door: M["glass"].box(a0, fixed - 0.004, Z0, -0.2, fixed + 0.004, Z1); M["glass"].box(0.2, fixed - 0.004, Z0, a1, fixed + 0.004, Z1); M["glass"].box(-0.2, fixed - 0.004, 0.5, 0.2, fixed + 0.004, Z1)
            else: M["glass"].box(a0, fixed - 0.004, Z0, a1, fixed + 0.004, Z1)
        else: M["glass"].box(fixed - 0.004, a0, Z0, fixed + 0.004, a1, Z1)
    wall("x", X0, X1, Y0, door=True); wall("x", X0, X1, Y1); wall("y", Y0, Y1, X0); wall("y", Y0, Y1, X1)
    # the door pair, open a little (glass in dark frames, long pull bars)
    for s in (-1, 1):
        x0, x1 = sorted((s * 0.01, s * 0.19))
        M["door"].box(x0, Y0 - 0.012, Z0, x1, Y0 + 0.012, Z0 + 0.02); M["door"].box(x0, Y0 - 0.012, 0.48, x1, Y0 + 0.012, 0.5)
        M["door"].box(x0, Y0 - 0.012, Z0, x0 + 0.018, Y0 + 0.012, 0.5); M["door"].box(x1 - 0.018, Y0 - 0.012, Z0, x1, Y0 + 0.012, 0.5)
        M["glass"].box(x0, Y0 - 0.003, Z0 + 0.02, x1, Y0 + 0.003, 0.48)
        M["steel"].box(s * 0.035 - 0.006, Y0 - 0.05, 0.16, s * 0.035 + 0.006, Y0 - 0.035, 0.38)
    # steel posts holding the roof's front overhang over the terrace
    for x in (-1.25, -0.78, 0.78, 1.25): M["steel"].cyl(x, -1.28, 0.022, 0.86, 0.022, 16)
    # the wave roof over the hall and the terrace; a fascia board with the sign on the front
    _wave_roof(M, -1.42, 1.42, -1.36, 1.0, 0.86, 0.2, 1.5, 0.045)
    M["signback"].box(-0.62, -1.4, 0.62, 0.62, -1.37, 0.8)
    # inside: three long shared tables with stools and open laptops, pendant lamps over each; plants in the corners
    for k, y in enumerate((-0.42, 0.05, 0.5)):
        M["table"].box(-0.85, y - 0.13, 0.3, 0.85, y + 0.13, 0.32)
        for x in (-0.8, 0.8):
            for yy in (y - 0.1, y + 0.1): M["steel"].box(x - 0.012, yy - 0.012, Z0, x + 0.012, yy + 0.012, 0.3)
        for i in range(5):
            x = -0.68 + i * 0.34
            for side in (-1, 1):
                sx, sy = x + side * 0.03, y + side * 0.22
                M["chair"].cyl(sx, sy, 0.19, 0.215, 0.055, 18); M["steel"].cyl(sx, sy, Z0, 0.19, 0.01, 8)
                if (i + k + (side > 0)) % 2 == 0:
                    ly = y + side * 0.06
                    M["laptop"].box(sx - 0.045, ly - 0.03, 0.32, sx + 0.045, ly + 0.03, 0.326)
                    sy0 = ly - side * 0.03
                    M["laptop"].box(sx - 0.045, min(sy0, sy0 - side * 0.006), 0.326, sx + 0.045, max(sy0, sy0 - side * 0.006), 0.39)
                    M["screen"].box(sx - 0.04, min(sy0, sy0 + side * 0.002) , 0.33, sx + 0.04, max(sy0, sy0 + side * 0.002), 0.385)
        for x in (-0.55, 0, 0.55): M["steel"].cyl(x, y, 0.62, 0.86, 0.004, 6); M["lamp"].cyl(x, y, 0.58, 0.62, 0.05, 20)
    for (px, py) in ((-1.08, 0.68), (1.08, 0.68), (-1.08, -0.68), (1.08, -0.68)):
        M["pot"].cyl(px, py, Z0, 0.17, 0.06, 20)
        for j in range(7):
            a = j * 0.9; r = 0.03 + 0.02 * (j % 3)
            M["leaf" if j % 2 else "leaf2"].cyl(px + math.cos(a) * r, py + math.sin(a) * r, 0.17, 0.3 + 0.03 * (j % 3), 0.045, 12)
    # the terrace: round tables, umbrellas, chairs
    for x in (-0.85, 0.0, 0.85):
        if x == 0.0: continue
        y = -1.12
        M["table"].cyl(x, y, 0.27, 0.285, 0.1, 24); M["steel"].cyl(x, y, 0.022, 0.27, 0.008, 8)
        for a in (0.4, 2.0, 3.6, 5.2): cx, cy = x + math.cos(a) * 0.17, y + math.sin(a) * 0.17 * 0.6; M["chair"].cyl(cx, cy, 0.16, 0.18, 0.045, 16); M["steel"].cyl(cx, cy, 0.022, 0.16, 0.008, 6)
        M["steel"].cyl(x, y, 0.285, 0.62, 0.006, 8)
        bm = M["umb" if x < 0 else "umb2"].bm
        bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.26, radius2=0.0, depth=0.1, matrix=__import__("mathutils").Matrix.Translation((x, y, 0.66)))
    # planters along the front and a bike rack by the path
    for x in (-1.3, 1.3):
        M["pot"].box(x - 0.12, -1.48, 0.022, x + 0.12, -1.3, 0.12)
        for j in range(5): M["leaf" if j % 2 else "leaf2"].cyl(x - 0.08 + j * 0.04, -1.39, 0.12, 0.2 + 0.03 * (j % 2), 0.035, 10)
    for i in range(4):
        x = 0.55 + i * 0.12
        M["bike"].box(x - 0.006, -1.62, 0.022, x + 0.006, -1.6, 0.1); M["bike"].box(x - 0.006, -1.5, 0.022, x + 0.006, -1.48, 0.1); M["bike"].box(x - 0.006, -1.62, 0.09, x + 0.006, -1.48, 0.1)
    # warm light spilling through the back wall at night (a lit inner panel)
    M["warm"].box(-1.15, 0.76, 0.1, 1.15, 0.775, 0.7)
    root = bpy.data.objects.new("root-hall", None); bpy.context.scene.collection.objects.link(root)
    for mm in M.values():
        if len(mm.bm.verts): mm.done(root)
        else: mm.bm.free()
    # the FREE WORK sign: real letters, extruded, lit
    bpy.ops.object.text_add(location=(0, -1.405, 0.71), rotation=(math.pi / 2, 0, 0))
    t = bpy.context.object; t.data.body = "FREE WORK"; t.data.align_x = "CENTER"; t.data.align_y = "CENTER"; t.data.size = 0.13; t.data.extrude = 0.008
    t.data.materials.append(mats["sign"]); bpy.ops.object.convert(target="MESH"); t = bpy.context.object; t.name = "fh-letters"; t.parent = root
    hx, hy = HALL_TOWN; B = globals()["B"]; root.location = (*B(hx, hy), 0)
    return root

def clear_lot():
    """Trees and props the meadow had on the hall's lot (the trees are random; none may stand in the hall)."""
    B = globals()["B"]; hx, hy = HALL_TOWN; cx, cy = B(hx, hy); gone = []
    for o in list(bpy.context.scene.objects):
        if o.type != "MESH" or o.parent is not None: continue
        p = o.matrix_world.translation
        if abs(p.x - cx) < HALL_LOT + 0.75 and abs(p.y - cy) < HALL_LOT + 0.75 and o.name.split(".")[0] not in ("ground",) and max(o.dimensions) < 4:
            gone.append(o.name); bpy.data.objects.remove(o)
    print("HALL LOT CLEARED", gone)
