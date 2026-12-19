# Themed rooms, each with its own plan, and their workers (the owner, 2026-12-19: "remove Wall-E theme and suggest some
# better theme for my office, I would want each kind of building will have the theme match to them"; picked "C. Mix
# (column C)" and "Own plan per theme"; "start the next part as themed rooms and new workers").
# Real trade houses get people: 5 workers, one per role, built as rigid parts on a shared skeleton (body, upper arms,
# forearms, thighs, shins), each part exported with its joint at the origin so the engine can swing it (walk, type at
# the desk, sit, point at the request board). Knees bend forward, elbows bend with the hand forward (CORE joint rule).
# Exec'd by interiors.py (needs BX, CY, SP, TO, M_, take, PARTS, RZ, RX, Z0, math, Matrix).

# ---------- the shared skeleton (worker faces +x, feet at z 0; 0.46 tall = 1.75 m, so 1 m = 0.263) ----------
RIG = {"shoulder": [0.0, 0.062, 0.355], "upper": 0.09, "hip": [0.0, 0.028, 0.235], "thigh": 0.11, "height": 0.46}
SH, UA, FA = RIG["shoulder"], RIG["upper"], 0.085
HP, TH, SN = RIG["hip"], RIG["thigh"], 0.11

def capsule(m, x, y, z0, z1, r0, r1=None, seg=32):
    r1 = r0 if r1 is None else r1
    CY(m, x, y, z0, z1, r0, r1, seg); SP(m, x, y, z0, r0, 1, 1, 1, seg, seg // 2); SP(m, x, y, z1, r1, 1, 1, 1, seg, seg // 2)

def part(objs, pivot):
    """carry a part's objects so its joint sits at the origin"""
    T = Matrix.Translation((-pivot[0], -pivot[1], -pivot[2]))
    for o in objs: o.data.transform(T)
    return objs

# ---------- body shapes for the detailed people (the owner, 2026-12-19: "make a more details HQ preview for me (option B)") ----------
# The torso is lofted from rings (half width w across the shoulders, half depth d front to back, centre shift x), wider
# than deep as a real body; shells (belts, vests, sashes) follow the same rings grown outward so they sit on the cloth.
TPROF = [(HP[2] - 0.02, 0.05, 0.043, 0.0), (HP[2], 0.052, 0.044, 0.0), (HP[2] + 0.035, 0.047, 0.044, 0.001), (HP[2] + 0.065, 0.05, 0.046, 0.002),
         (HP[2] + 0.095, 0.057, 0.048, 0.003), (SH[2] - 0.005, 0.06, 0.046, 0.002), (SH[2] + 0.004, 0.054, 0.038, 0.0), (SH[2] + 0.012, 0.036, 0.03, -0.002), (SH[2] + 0.02, 0.019, 0.021, -0.003)]
def tring(z):
    for (z0, w0, d0, x0), (z1, w1, d1, x1) in zip(TPROF, TPROF[1:]):
        if z0 <= z <= z1: u = (z - z0) / (z1 - z0); return (z, w0 + (w1 - w0) * u, d0 + (d1 - d0) * u, x0 + (x1 - x0) * u)
    return TPROF[0] if z < TPROF[0][0] else TPROF[-1]
def loft(m, rings, seg=40, n=2.9, cap=True, mtx=None, fab=None, z0f=0.0, z1f=1.0):
    """a smooth body through rings (z, half width, half depth, x shift); n > 2 squares the section a little"""
    bm = bmesh.new(); vs = []
    for z, w, d, x0 in rings:
        r_ = []
        for i in range(seg):
            a = 2 * math.pi * i / seg; c, s_ = math.cos(a), math.sin(a)
            f = fold_mul((z - z0f) / (z1f - z0f), a, fab) if fab else 1.0
            r_.append(bm.verts.new((x0 + f * d * math.copysign(abs(c) ** (2 / n), c), f * w * math.copysign(abs(s_) ** (2 / n), s_), z)))
        vs.append(r_)
    for a_, b_ in zip(vs, vs[1:]):
        for i in range(seg): bm.faces.new([a_[i], a_[(i + 1) % seg], b_[(i + 1) % seg], b_[i]])
    if cap:
        for r_, top in ((vs[0], False), (vs[-1], True)):
            z = r_[0].co.z; c_ = bm.verts.new((sum(v.co.x for v in r_) / seg, 0, z))
            for i in range(seg): bm.faces.new([r_[i], r_[(i + 1) % seg], c_] if top else [r_[(i + 1) % seg], r_[i], c_])
    return _obj(bm, m, True, mtx)
def shell(m, z0, z1, grow=0.0, seg=40, fab=None):
    zs = [z0] + [q[0] for q in TPROF if z0 < q[0] < z1] + [z1]
    if fab: n_ = max(2, int((z1 - z0) / (0.003 if FAB_SUB == 10 else 0.005))); zs = [z0 + (z1 - z0) * k / n_ for k in range(n_ + 1)]
    return loft(m, [(z, w + grow, d + grow, x) for (z, w, d, x) in (tring(z) for z in zs)], seg, fab=fab, z0f=z0, z1f=z1)
# where each kind of cloth folds (t runs along the part; angle 0 is the front)
FAB_TORSO = [("ripple", 0.0, 0.28, 1.0, 0.05), ("crease", 0.04, 0.55, 3, 0.08, 0.0, 0.95), ("crease", 0.04, 0.45, 3, 0.06, math.pi, 0.9)]
FAB_UPPER = [("ripple", 0.68, 1.0, 2.5, 0.06), ("crease", 0.72, 1.06, 2, 0.09, 0.0, 1.2)]
FAB_FORE = [("ripple", 0.0, 0.3, 2.0, 0.06), ("crease", 0.02, 0.36, 2, 0.08, 0.0, 1.0), ("ripple", 0.62, 0.84, 2.0, 0.07)]
FAB_THIGH = [("crease", 0.0, 0.32, 2, 0.05, 0.0, 0.8), ("crease", 0.78, 1.05, 2, 0.08, math.pi, 1.0), ("ripple", 0.84, 1.05, 2.0, 0.04)]
FAB_SHIN = [("ripple", 0.0, 0.16, 1.5, 0.04), ("ripple", 0.72, 0.98, 2.5, 0.075), ("flare", 0.85, 0.98, 0, 0.05)]
def darker(hexc, k=0.72):
    h = hexc.lstrip("#"); return "#" + "".join(f"{int(int(h[i:i + 2], 16) * k):02x}" for i in (0, 2, 4))
def hand(m, x, y, zc, s, glove=None):
    """a hand hanging from the wrist: a palm, four fingers a little curled, the thumb in front"""
    g = glove or m
    SP(g, x, y, zc, 0.0115, 0.78, 0.5, 1.0, 24, 12)
    for k in range(4):
        fx = x - 0.0065 + k * 0.0042; capsule(g, fx, y + s * 0.001, zc - 0.021 + 0.002 * abs(k - 1.5), zc - 0.008, 0.0021, 0.0024, 12)
    at(x + 0.009, y + s * 0.003, 0, capsule, g, 0, 0, zc - 0.014, zc - 0.003, 0.0024, 0.0028, 12) if False else capsule(g, x + 0.0095, y + s * 0.0025, zc - 0.013, zc - 0.002, 0.0024, 0.0028, 12)

# ---------- sculpted parts (the owner, 2026-12-19: "can we make the high poly style and the person is not round in every
# part?"): every limb, the head, the hands and the shoes are lofted through measured cross-sections, each ring its own
# width (w, half, side to side), front depth (df), back depth (db), forward shift (xo) and side shift (yo); a smooth
# curve runs through the key rings (4 rings between each pair), so the forms taper and bulge like a body, not a tube.
def _cr(p0, p1, p2, p3, u):
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u * u * u)
def _smooth(keys, sub=4):
    out = []
    for i in range(len(keys) - 1):
        k0, k1, k2, k3 = keys[max(0, i - 1)], keys[i], keys[i + 1], keys[min(len(keys) - 1, i + 2)]
        for j in range(sub): u = j / sub; out.append(tuple(_cr(a, b, c, d, u) for a, b, c, d in zip(k0, k1, k2, k3)))
    out.append(keys[-1]); return out
def sculpt(m, x, y, ztop, L, keys, seg=36, n=2.3, grow=0.0, t0=None, t1=None, fab=None):
    """a limb hanging down from (x, y, ztop) over length L; keys: (t, w, df, db, xo[, yo]) with t 0 at the joint, 1 at the end"""
    ks = [tuple(k) + (0.0,) * (6 - len(k)) for k in keys]
    rs = _smooth(ks, FAB_SUB if fab else 4)
    if t0 is not None: rs = [r for r in rs if t0 <= r[0] <= t1]
    bm = bmesh.new(); vs = []
    for t, w, df, db, xo, yo in rs:
        w += grow; df += grow; db += grow; ring = []
        for i in range(seg):
            a = 2 * math.pi * i / seg; c, s_ = math.cos(a), math.sin(a)
            f = fold_mul(t, a, fab) if fab else 1.0
            ring.append(bm.verts.new((x + xo + f * (df if c >= 0 else db) * math.copysign(abs(c) ** (2 / n), c), y + yo + f * w * math.copysign(abs(s_) ** (2 / n), s_), ztop - t * L)))
        vs.append(ring)
    for a_, b_ in zip(vs, vs[1:]):
        for i in range(seg): bm.faces.new([a_[i], b_[i], b_[(i + 1) % seg], a_[(i + 1) % seg]])
    for r_, bottom in ((vs[0], False), (vs[-1], True)):
        c_ = bm.verts.new((sum(v.co.x for v in r_) / seg, sum(v.co.y for v in r_) / seg, r_[0].co.z))
        for i in range(seg): bm.faces.new([r_[(i + 1) % seg], r_[i], c_] if not bottom else [r_[i], r_[(i + 1) % seg], c_])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _obj(bm, m, True)
# key sections (units: 1 m = 0.263); measured from adult proportions: upper arm 30 cm round the deltoid, wrist 6 x 4 cm
UPPER = [(-0.2, 0.006, 0.007, 0.007, 0.0), (-0.12, 0.015, 0.016, 0.016, 0.0), (0.04, 0.0195, 0.0195, 0.019, 0.001), (0.3, 0.0172, 0.0185, 0.0165, 0.002),
         (0.55, 0.0155, 0.0178, 0.015, 0.003), (0.85, 0.0148, 0.0145, 0.015, 0.0), (1.0, 0.0145, 0.0132, 0.0158, -0.001), (1.1, 0.01, 0.009, 0.011, -0.001), (1.16, 0.003, 0.003, 0.003, 0.0)]
FORE = [(-0.12, 0.011, 0.011, 0.012, 0.0), (0.0, 0.0148, 0.0152, 0.0148, 0.0), (0.2, 0.0142, 0.0165, 0.0138, 0.002), (0.55, 0.0112, 0.0135, 0.0118, 0.001),
        (0.84, 0.0078, 0.0118, 0.011, 0.0), (0.93, 0.0074, 0.0114, 0.0108, 0.0), (0.97, 0.004, 0.006, 0.006, 0.0)]
THIGH = [(-0.14, 0.014, 0.014, 0.014, 0.0), (0.0, 0.0245, 0.025, 0.028, 0.0), (0.25, 0.0238, 0.0245, 0.025, 0.001), (0.55, 0.0208, 0.0218, 0.0205, 0.002),
         (0.85, 0.0174, 0.0185, 0.0168, 0.002), (1.0, 0.0172, 0.019, 0.016, 0.002), (1.1, 0.012, 0.012, 0.012, 0.0), (1.16, 0.004, 0.004, 0.004, 0.0)]
SHIN = [(-0.1, 0.011, 0.011, 0.011, 0.0), (0.0, 0.0156, 0.017, 0.0146, 0.001), (0.2, 0.0166, 0.0148, 0.0215, -0.002), (0.45, 0.0148, 0.0132, 0.0186, -0.002),
        (0.75, 0.0118, 0.0116, 0.0128, 0.0), (0.95, 0.0104, 0.0106, 0.011, 0.0), (1.03, 0.006, 0.006, 0.006, 0.0)]
HEAD = [(-0.036, 0.004, 0.004, 0.003, 0.03), (-0.031, 0.011, 0.01, 0.01, 0.024), (-0.022, 0.022, 0.016, 0.022, 0.014), (-0.011, 0.031, 0.029, 0.031, 0.005),
        (0.0, 0.0355, 0.0355, 0.0355, 0.002), (0.012, 0.0368, 0.0365, 0.0378, 0.0), (0.026, 0.0362, 0.033, 0.038, -0.002), (0.038, 0.031, 0.025, 0.033, -0.004),
        (0.046, 0.019, 0.013, 0.021, -0.004), (0.0505, 0.004, 0.003, 0.004, -0.004)]
def hand_s(m, x, y, zc, s, glove=None):
    """a hand hanging from the wrist, palm to the body: a flat palm, four tapered fingers curling in, a thumb in front"""
    g = glove or m; inw = -s   # toward the body
    sculpt(g, x, y, zc + 0.012, 0.024, [(0.0, 0.0072, 0.0108, 0.0104, 0.0), (0.35, 0.0064, 0.0128, 0.0118, 0.0005), (0.8, 0.0058, 0.0124, 0.0114, 0.0, inw * 0.0005), (1.0, 0.0045, 0.011, 0.01, 0.0, inw * 0.001)], 24, 2.6)
    for k in range(4):
        fx = x - 0.0078 + k * 0.0052; ln = [0.0165, 0.019, 0.018, 0.0145][k]
        sculpt(g, fx, y, zc - 0.009, ln, [(0.0, 0.0028, 0.0026, 0.0026, 0.0), (0.5, 0.0025, 0.0023, 0.0023, 0.0, inw * 0.0018), (0.92, 0.002, 0.0019, 0.0019, 0.0, inw * 0.0042), (1.0, 0.0011, 0.001, 0.001, 0.0, inw * 0.0046)], 14, 2.2)
    at(x + 0.0118, y + inw * 0.002, 0, sculpt, g, 0, 0, zc + 0.004, 0.017, [(0.0, 0.0034, 0.0036, 0.0036, 0.0), (0.5, 0.0029, 0.003, 0.003, 0.0028, inw * 0.0018), (1.0, 0.0017, 0.0018, 0.0018, 0.0046, inw * 0.0034)], 14, 2.2)
def shoe_s(m, sole, x, y):
    """a shoe lofted heel to toe (rings across the foot), on a flat sole that follows the same outline"""
    keys = [(-0.0145, 0.008, 0.005, 0.018), (-0.009, 0.0112, 0.004, 0.025), (0.003, 0.0124, 0.004, 0.028), (0.016, 0.0132, 0.004, 0.022), (0.028, 0.0128, 0.004, 0.0158),
            (0.036, 0.0108, 0.004, 0.012), (0.0405, 0.0068, 0.0045, 0.0085), (0.0425, 0.002, 0.006, 0.007)]
    rs = _smooth(keys); bm = bmesh.new(); vs = []; seg = 28
    for xx, w, z0, z1 in rs:
        ring = []; zc, hz_ = (z0 + z1) / 2, (z1 - z0) / 2
        for i in range(seg):
            a = 2 * math.pi * i / seg; c, s_ = math.cos(a), math.sin(a)
            ring.append(bm.verts.new((x + xx, y + w * math.copysign(abs(c) ** (2 / 2.8), c), zc + hz_ * math.copysign(abs(s_) ** (2 / (3.2 if s_ < 0 else 2.0)), s_))))
        vs.append(ring)
    for a_, b_ in zip(vs, vs[1:]):
        for i in range(seg): bm.faces.new([a_[i], a_[(i + 1) % seg], b_[(i + 1) % seg], b_[i]])
    for r_ in (vs[0], vs[-1]):
        c_ = bm.verts.new((sum(v.co.x for v in r_) / seg, sum(v.co.y for v in r_) / seg, sum(v.co.z for v in r_) / seg))
        for i in range(seg): bm.faces.new([r_[i], r_[(i + 1) % seg], c_])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); _obj(bm, m, True)
    for xx0, xx1, w in ((-0.016, -0.004, 0.0092), (-0.004, 0.03, 0.0138), (0.03, 0.044, 0.0112)):   # the sole, a little wider than the upper
        BX(sole, x + xx0, y - w, 0.0, x + xx1, y + w, 0.0052, 0.0022, 2)

# ---------- face styles and cloth folds (the owner, 2026-12-19: "now the face is too ugly, change style and the cloth is
# better but the real cloth cannot be round like that, try some fabric effect and benchmark the performance between each
# style"). FACE picks the style: A toy figure, B animated film hero, C anime. FABRIC 1 folds the cloth, 0 keeps it smooth.
FACE = os.environ.get("FACE", "B"); FABRIC = os.environ.get("FABRIC", "L") in ("1", "L"); FAB_SUB = 6 if os.environ.get("FABRIC", "L") == "L" else 10   # the owner picked B and light folds (2026-12-19)   # L: lighter folds (fewer rings)
HEADS = {   # (z from the eye line, half width, front depth, back depth, forward shift); every style ends at the same crown
    "A": [(-0.036, 0.008, 0.006, 0.006, 0.012), (-0.031, 0.02, 0.016, 0.02, 0.009), (-0.018, 0.033, 0.029, 0.032, 0.005), (-0.004, 0.038, 0.034, 0.036, 0.002),
          (0.012, 0.0385, 0.035, 0.038, 0.0), (0.028, 0.036, 0.032, 0.038, -0.002), (0.04, 0.029, 0.025, 0.032, -0.004), (0.047, 0.018, 0.014, 0.02, -0.004), (0.0505, 0.004, 0.003, 0.004, -0.004)],
    "B": [(-0.035, 0.007, 0.005, 0.005, 0.013), (-0.029, 0.018, 0.014, 0.017, 0.01), (-0.017, 0.03, 0.026, 0.03, 0.006), (0.0, 0.0365, 0.033, 0.036, 0.003),
          (0.014, 0.039, 0.0345, 0.039, 0.0), (0.03, 0.037, 0.031, 0.039, -0.002), (0.042, 0.029, 0.024, 0.032, -0.004), (0.048, 0.017, 0.012, 0.019, -0.004), (0.0505, 0.004, 0.003, 0.004, -0.004)],
    "C": [(-0.036, 0.006, 0.004, 0.004, 0.015), (-0.029, 0.015, 0.012, 0.013, 0.011), (-0.016, 0.027, 0.025, 0.027, 0.006), (0.0, 0.0362, 0.033, 0.035, 0.003),
          (0.014, 0.0392, 0.0345, 0.039, 0.0), (0.03, 0.0378, 0.031, 0.04, -0.002), (0.042, 0.03, 0.024, 0.033, -0.004), (0.048, 0.017, 0.012, 0.019, -0.004), (0.0505, 0.004, 0.003, 0.004, -0.004)]}
IRIS = ["#5a3a22", "#3a6a9a", "#4a7a4a", "#7a5a2a", "#2a2a30"]
def head_x(H, z, y, n=2.2):
    """the head's front surface x at height z (from the eye line) and side y"""
    for (z0, w0, d0, b0, x0), (z1, w1, d1, b1, x1) in zip(H, H[1:]):
        if z0 <= z <= z1: u = (z - z0) / (z1 - z0); w, d, xo = w0 + (w1 - w0) * u, d0 + (d1 - d0) * u, x0 + (x1 - x0) * u; break
    else: w, d, xo = H[0][1], H[0][2], H[0][4]
    q = min(0.999, abs(y) / w); return xo + d * (1 - q ** n) ** (1 / n)
def draw_face(M, tag, look, hz):
    st = FACE; H = HEADS[st]; X = lambda z, y, dx=0.0: head_x(H, z, y) + dx   # features sit on the surface (dx out)
    sculpt(M["skin"], 0, 0, hz + 0.0505, 1.0, [(0.0505 - z, w, df, db, xo) for (z, w, df, db, xo) in reversed(H)], 56, 2.2)   # the head
    ic = IRIS[sum(map(ord, tag)) % len(IRIS)]; irm = M_(f"h{tag}iris", ic, 0.15); blk = M["eye"]; gl = M_("hglint", "#ffffff", 0.1, 0, "#ffffff")
    wht = M_("hwhite", "#f6f4f0", 0.3); dk = M_(f"h{tag}lid", darker(look["skin"], 0.82), 0.6); mth = M_(f"h{tag}mth", darker(look["skin"], 0.52), 0.5)
    for s in (-1, 1):
        SP(M["skin"], -0.002, s * 0.037, hz, 0.0085, 0.55, 0.45, 1.1, 16, 8); TO(M_(f"h{tag}ear", darker(look["skin"], 0.85), 0.6), 0.0, s * 0.0405, hz, 0.0045, 0.0012, 12, 6, "y")   # ears
        if st == "A":   # toy figure: glossy bead eyes, thin arched brows
            y, z = s * 0.0125, 0.001; SP(blk, X(z, y, -0.0008), y, hz + z, 0.0048, 0.5, 0.85, 1.15, 18, 9); SP(gl, X(z + 0.0018, y, 0.0012), y - s * 0.001, hz + z + 0.0018, 0.0012, 0.5, 1, 1, 8, 4)
            SP(M["hair"], X(0.011, y, 0.0002), y, hz + 0.011, 0.0065, 0.3, 1.2, 0.22, 14, 6)
        elif st == "B":  # film hero: white, coloured iris, pupil, a soft upper lid, thick brows
            y, z = s * 0.0135, 0.0015
            SP(wht, X(z, y, -0.0018), y, hz + z, 0.0066, 0.5, 1.05, 1.0, 20, 10); SP(irm, X(z, y, 0.0006), y, hz + z - 0.0003, 0.0044, 0.38, 1, 1.05, 16, 8)
            SP(blk, X(z, y, 0.0013), y, hz + z - 0.0003, 0.0024, 0.35, 1, 1, 12, 6); SP(gl, X(z, y, 0.0019), y - s * 0.0008, hz + z + 0.0014, 0.0011, 0.5, 1, 1, 8, 4)
            SP(dk, X(z + 0.0038, y, -0.0012), y, hz + z + 0.0038, 0.007, 0.5, 1.08, 0.42, 20, 8)                              # upper lid
            at(X(0.0115, y, 0.0002), y, s * -0.12, SP, M["hair"], 0, 0, hz + 0.0115, 0.0072, 0.38, 1.25, 0.32, 16, 8)          # brow
        else:            # anime: big tall eyes, two highlights, a heavy upper lash with a wing, thin high brows
            y, z = s * 0.0138, 0.0
            SP(wht, X(z, y, -0.0024), y, hz + z, 0.0082, 0.42, 0.92, 1.3, 22, 11); SP(irm, X(z, y, 0.0004), y, hz + z - 0.0008, 0.0064, 0.34, 0.9, 1.3, 20, 10)
            SP(blk, X(z, y, 0.0012), y, hz + z - 0.0006, 0.0034, 0.3, 0.9, 1.25, 14, 7); SP(gl, X(z, y, 0.0019), y - s * 0.0014, hz + z + 0.0032, 0.0018, 0.4, 1, 1.1, 10, 5)
            SP(gl, X(z, y, 0.0017), y + s * 0.001, hz + z - 0.0035, 0.0009, 0.4, 1, 1, 8, 4)
            at(X(0.0095, y, 0.0004), y, 0, BX, blk, -0.0012, -0.0094, hz + 0.0088, 0.0012, 0.0094, hz + 0.0108, 0.0008, 1, RX(-s * 0.12))   # upper lash
            at(X(0.008, s * 0.0235, 0.0004), s * 0.0235, 0, BX, blk, -0.001, -0.0028, hz + 0.0072, 0.001, 0.0028, hz + 0.0086, 0.0005, 1, RX(-s * 0.55))   # wing
            SP(M["hair"], X(0.0165, y, 0.0002), y, hz + 0.0165, 0.0068, 0.25, 1.25, 0.16, 14, 6)
    if st == "A":
        SP(M["skin"], X(-0.006, 0, 0.0004), 0, hz - 0.006, 0.0032, 0.8, 1, 0.9, 12, 6)                                     # a nub of a nose
        for k in range(11): u = (k - 5) / 5; z = -0.0165 + 0.0024 * u * u; SP(mth, X(z, u * 0.0064, 0.0001), u * 0.0064, hz + z, 0.0011, 1, 1.3, 1, 8, 4)   # smile
    elif st == "B":
        SP(M["skin"], X(-0.006, 0, 0.0015), 0, hz - 0.006, 0.0043, 0.85, 1.05, 0.9, 16, 8); SP(dk, X(-0.0102, 0, -0.0004), 0, hz - 0.0102, 0.0034, 0.6, 1.3, 0.4, 12, 6)   # button nose, its shadow
        SP(M_(f"h{tag}lipu", darker(look["skin"], 0.72), 0.5), X(-0.0158, 0, -0.0005), 0, hz - 0.0158, 0.0044, 0.42, 1.55, 0.34, 16, 8); SP(M["lip"], X(-0.0188, 0, -0.0005), 0, hz - 0.0188, 0.0042, 0.42, 1.4, 0.4, 16, 8)
        for s in (-1, 1): SP(mth, X(-0.0152, s * 0.0068, 0.0), s * 0.0068, hz - 0.0152, 0.0012, 0.5, 1, 1, 8, 4)           # smile corners
    else:
        SP(dk, X(-0.0075, 0, 0.0003), 0, hz - 0.0075, 0.0016, 0.8, 0.8, 1.2, 8, 4)                                         # a hint of a nose
        at(X(-0.0172, 0, 0.0001), 0, 0, BX, mth, -0.0005, -0.0038, hz - 0.0176, 0.0005, 0.0038, hz - 0.0168, 0.0003, 1)      # a small mouth
def fold_mul(t, a, fab):
    """cloth: radius multiplier at length t and angle a (0 = front): bunching ripples across, creases along"""
    m = 1.0
    for kind, t0, t1, n, amp, *rest in fab:
        if not (t0 <= t <= t1): continue
        u = (t - t0) / (t1 - t0); env = math.sin(math.pi * u)
        if kind == "ripple": m += amp * env * math.sin(2 * math.pi * n * u + (rest[0] if rest else 0.0))
        elif kind == "crease":   # vertical folds in a sector round the angle c (width w)
            c, w = rest; d = (a - c + math.pi) % (2 * math.pi) - math.pi
            if abs(d) < w: m -= amp * env * (math.cos(math.pi * d / (2 * w)) ** 2) * abs(math.sin(n * d * 2.0))
        elif kind == "flare": m += amp * u * u
    return m

def human(tag, look):
    """one worker as 9 parts: body, ua/fa (upper arm, forearm) and th/sh (thigh, shin) left and right.
    look: skin, hair, hair_style (short, bob, bun, long, cap, topknot, ponytail, mohawk, shaved), top, top_kind (blazer,
    hoodie, cardigan, polo, shirt, vest, waistcoat, coat, frock, uniform, robe, jumpsuit, plugsuit, tracksuit, jacket),
    under (shirt under), pants, shoes, acc (accent), extra (tie, bow_tie, lanyard, glasses, monocle, headset, headphones,
    badge, cap_peak, peaked_cap, bowler, beret, helmet, eyeshade, goggles, scarf, sash, tac_vest, hivis, bandolier,
    pauldron, epaulettes, garters, watch, watch_chain, beard, sword_back, tool_belt, rolled), prop held in the right hand
    (tablet, mug, clipboard, laptop, scroll, gourd, talisman, wrench, helmet, radio, ledger, none)."""
    M = {k: M_(f"h{tag}{k}", c, r) for k, c, r in (("skin", look["skin"], 0.55), ("hair", look["hair"], 0.5), ("top", look["top"], 0.75),
         ("under", look.get("under", "#f4f2ee"), 0.7), ("pants", look["pants"], 0.8), ("shoe", look.get("shoes", "#2a2522"), 0.4),
         ("eye", "#1b1b20", 0.2), ("lip", "#b5655a", 0.5), ("acc", look.get("acc", "#c0392b"), 0.4), ("metal", "#c9ccd1", 0.3), ("dark", "#24272c", 0.4),
         ("gold", "#d8a93a", 0.3), ("hat", look.get("hat", "#22262c"), 0.5), ("leather", look.get("leather", "#5a3a22"), 0.55))}
    M["gold"] = M_(f"h{tag}gold", "#d8a93a", 0.3, 0.9); M["metal"] = M_(f"h{tag}metal", "#c9ccd1", 0.3, 0.8)
    tk = look.get("top_kind", "shirt"); ex = look.get("extra", ())
    out = {}
    open_front = tk in ("blazer", "coat", "uniform", "cardigan", "vest", "waistcoat", "frock", "jacket")
    # body: torso, hips, neck, head, face, hair, clothes details
    shell(M["pants"] if tk not in ("robe",) else M["top"], HP[2] - 0.02, HP[2] + 0.03, 0.0, 48)          # hips
    shell(M["top"], HP[2] + 0.01, SH[2] + 0.02, 0.0015, 48, FAB_TORSO if FABRIC and tk != "plugsuit" else None)                                              # torso, shaped: chest, waist, back
    dcol = darker(look["top"]); D = M_(f"h{tag}dk", dcol, 0.8); PD = M_(f"h{tag}pd", darker(look["pants"]), 0.85)
    if tk not in ("robe", "jumpsuit", "plugsuit", "tracksuit"):   # a belt with a buckle, the fly seam
        shell(M["leather"] if "leather" in look else M["dark"], HP[2] + 0.02, HP[2] + 0.03, 0.0035)
        BX(M["metal"], 0.046, -0.008, HP[2] + 0.019, 0.05, 0.008, HP[2] + 0.031, 0.002, 1)
        BX(PD, 0.0455, -0.0012, HP[2] - 0.02, 0.047, 0.0012, HP[2] + 0.018, 0.0005, 1)
    if tk in ("shirt", "uniform", "blazer", "coat", "frock", "waistcoat", "vest"):   # a shirt collar round the neck, its two points
        TO(M["under"], 0.0, 0, SH[2] + 0.008, 0.019, 0.0045, 32, 8)
        for s_ in (-1, 1): BX(M["under"], 0.016, s_ * 0.004, SH[2] - 0.004, 0.026, s_ * 0.016, SH[2] + 0.006, 0.002, 1, RX(-s_ * 0.5))
    if tk in ("blazer", "coat", "frock", "uniform", "jacket"):   # lapels in a V, flap pockets, a centre seam, a breast pocket
        for s_ in (-1, 1):
            BX(M["top"], 0.045, s_ * 0.008, SH[2] - 0.06, 0.0515, s_ * 0.026, SH[2] - 0.004, 0.002, 2, RX(s_ * 0.33))
            BX(D, 0.0455, s_ * 0.018, SH[2] - 0.062, 0.0465, s_ * 0.019, SH[2] - 0.004, 0.0004, 1, RX(s_ * 0.33))
            BX(D, 0.04, s_ * 0.022, HP[2] + 0.028, 0.0475, s_ * 0.044, HP[2] + 0.033, 0.0015, 1)
        BX(D, 0.0495, -0.0006, HP[2] + 0.01, 0.0505, 0.0006, HP[2] + 0.066, 0.0003, 1)
        BX(M["acc"], 0.046, 0.026, SH[2] - 0.05, 0.0505, 0.04, SH[2] - 0.042, 0.001, 1)
    if tk == "hoodie":   # the hood bunched behind the neck, drawstrings, a ribbed hem
        SP(M["top"], -0.03, 0, SH[2] + 0.018, 0.034, 0.8, 1.15, 0.55, 32, 14)
        for s_ in (-1, 1): CY(M["under"], 0.046, s_ * 0.01, SH[2] - 0.045, SH[2] - 0.002, 0.0016, None, 8); SP(M["metal"], 0.046, s_ * 0.01, SH[2] - 0.047, 0.0024, 1, 1, 1.5, 8, 4)
        shell(D, HP[2] + 0.01, HP[2] + 0.02, 0.0025)
    if tk == "cardigan":   # a V neck, four buttons, a ribbed hem
        for k in range(4): SP(M["dark"], 0.0495, 0, HP[2] + 0.025 + k * 0.022, 0.0025, 0.5, 1, 1, 10, 6)
        for s_ in (-1, 1): BX(D, 0.046, s_ * 0.002, HP[2] + 0.08, 0.0505, s_ * 0.008, SH[2] + 0.002, 0.001, 1, RX(s_ * 0.2))
        shell(D, HP[2] + 0.01, HP[2] + 0.022, 0.0025)
    if tk == "polo":
        BX(D, 0.0485, -0.004, SH[2] - 0.035, 0.0505, 0.004, SH[2] - 0.002, 0.0008, 1)
        for k in range(2): SP(M["under"], 0.0505, 0, SH[2] - 0.012 - k * 0.012, 0.0022, 0.5, 1, 1, 8, 4)
    if open_front:
        # the open front: a narrow V of shirt from the collar down to the top button, the jacket edges either side
        for s in (-1, 1): BX(M["under"], 0.044, s * 0.001, SH[2] - 0.055, 0.0505, s * 0.012, SH[2] - 0.002, 0.002, 1, RX(s * 0.18))
        for k in range(3 if tk in ("uniform", "frock") else 1):
            BX(M["gold"] if tk in ("uniform", "frock") else M["dark"], 0.0495, -0.002, HP[2] + 0.07 - k * 0.025, 0.0515, 0.002, HP[2] + 0.074 - k * 0.025, 0.001, 1)
        if tk in ("coat", "frock"):   # coat tails at the back and sides (short, so a seat never cuts them)
            BX(M["top"], -0.052, -0.044, HP[2] - 0.05, -0.012, 0.044, HP[2] + 0.02, 0.008, 2)
        if tk == "jacket":   # a cropped jacket: a waistband and a collar
            shell(M["top"], HP[2] + 0.01, HP[2] + 0.025, 0.003)
            for s in (-1, 1): BX(M["top"], 0.02, s * 0.02, SH[2] - 0.005, 0.05, s * 0.05, SH[2] + 0.012, 0.004, 2, RX(s * 0.5))
    if tk == "hoodie":
        TO(M["top"], -0.01, 0, SH[2] + 0.012, 0.035, 0.012, 40, 12)                                    # hood rim
        BX(M["top"], 0.04, -0.03, HP[2] + 0.04, 0.05, 0.03, HP[2] + 0.07, 0.006, 2)                   # front pocket
    if tk == "polo": TO(M["top"], 0.0, 0, SH[2] + 0.008, 0.019, 0.0045, 32, 8)                          # collar
    if tk == "robe":   # hanfu: crossed collar (left over right), a wide sash, the skirt to mid thigh (the rest rides on the thighs)
        for s, w in ((1, 0.003), (-1, 0.0)):
            BX(M["under"], 0.046 + w, -0.004, HP[2] + 0.05, 0.051 + w, 0.004, SH[2] + 0.004, 0.002, 1, RX(s * 0.42))
        shell(M["acc"], HP[2] + 0.03, HP[2] + 0.065, 0.004)                                           # sash
        BX(M["acc"], 0.045, -0.006, HP[2] - 0.03, 0.05, 0.006, HP[2] + 0.04, 0.002, 1)                  # sash tail
        loft(M["top"], [(HP[2] - 0.035, 0.056, 0.05, 0.0), (HP[2] - 0.01, 0.055, 0.048, 0.0), (HP[2] + 0.012, 0.053, 0.046, 0.0)], 48)   # skirt
    if tk in ("jumpsuit", "plugsuit", "tracksuit"):
        BX(M["metal"] if tk != "plugsuit" else M["acc"], 0.054, -0.002, HP[2] + 0.02, 0.057, 0.002, SH[2] - 0.005, 0.001, 1)   # zip
        if tk == "jumpsuit": shell(M["dark"], HP[2] + 0.02, HP[2] + 0.034, 0.003)                     # belt
    if tk == "plugsuit":   # a hard chest plate, a collar ring, a waist band
        SP(M["acc"], 0.004, 0, SH[2] - 0.03, 0.047, 1.0, 1.18, 0.6, 48, 20); TO(M["acc"], 0, 0, SH[2] + 0.004, 0.022, 0.005, 32, 8)
        shell(M["acc"], HP[2] + 0.02, HP[2] + 0.034, 0.003)
    CY(M["skin"], 0, 0, SH[2], SH[2] + 0.032, 0.0165, 0.0145, 32)                                     # neck
    hz = SH[2] + 0.065
    draw_face(M, tag, look, hz)                                                                            # the face in the chosen style (FACE)
    hs = look.get("hair_style", "short")
    if hs == "shaved": SP(M["hair"], -0.004, 0, hz + 0.01, 0.0405, 1, 0.98, 0.95, 56, 28)
    elif hs == "mohawk":
        SP(M["hair"], -0.004, 0, hz + 0.008, 0.0402, 1, 0.97, 0.94, 56, 28)
        for k in range(5): SP(M["acc"], 0.03 - k * 0.017, 0, hz + 0.045 - 0.004 * abs(k - 2), 0.012, 0.9, 0.35, 1.2, 20, 10)
    else:
        SP(M["hair"], -0.006, 0, hz + 0.013, 0.0432, 1, 1.0, 0.92, 56, 28)                               # crown
        SP(M["hair"], 0.016, 0, hz + 0.028, 0.03, 1, 1.15, 0.45, 40, 16)                                 # fringe
    if hs in ("bob", "long"): sculpt(M["hair"], 0, 0, hz + 0.03, 0.03 + (0.05 if hs == "long" else 0.03), [(0.0, 0.0435, 0.02, 0.0445, -0.006), (0.5, 0.0432, 0.012, 0.0432, -0.008), (1.0, 0.041, 0.006, 0.039, -0.01)], 48, 2.2)   # hair falls behind the face, never over it
    if hs == "bun": SP(M["hair"], -0.035, 0, hz + 0.035, 0.018, 1, 1, 1, 32, 16)
    if hs == "topknot":   # a cultivator's topknot with a jade pin through it
        SP(M["hair"], -0.008, 0, hz + 0.05, 0.017, 1, 1, 1.1, 32, 16); CY(M["acc"], -0.008, 0, hz + 0.05, hz + 0.05, 0.003, None, 12, axis="y") if False else BX(M["gold"], -0.01, -0.03, hz + 0.051, -0.006, 0.03, hz + 0.055, 0.0015, 1)
        CY(M["gold"], -0.008, 0, hz + 0.062, hz + 0.068, 0.012, 0.008, 24)
    if hs == "ponytail": SP(M["hair"], -0.045, 0, hz - 0.01, 0.016, 1, 0.8, 2.0, 24, 12)
    if hs not in ("shaved", "mohawk"):   # locks: tufts over the crown and the fringe, side hair over the temples, a nape
        H2 = M_(f"h{tag}hr2", darker(look["hair"], 0.8) if look["hair"] not in ("#120e0c", "#1b1410", "#1a1210") else "#2e2622", 0.45)
        for k, (u, v_, a_) in enumerate(((0.02, -0.018, 0.5), (0.024, 0.004, -0.2), (0.016, 0.022, -0.6), (-0.006, -0.026, 0.9), (-0.01, 0.026, -0.9))):   # soft swept locks, sunk into the crown
            at(u, v_, a_, SP, H2 if k % 2 else M["hair"], 0, 0, hz + 0.034 - 0.006 * (k > 2), 0.017, 1.5, 0.8, 0.5, 24, 10)
        for s_ in (-1, 1):
            SP(M["hair"], 0.006, s_ * 0.034, hz + 0.014, 0.016, 1.2, 0.5, 1.0, 20, 10)                   # temples
            if hs in ("short", "cap", "topknot"): BX(M["hair"], 0.012, s_ * 0.0365, hz - 0.012, 0.02, s_ * 0.039, hz + 0.004, 0.0015, 1)   # sideburns
        SP(M["hair"], -0.03, 0, hz - 0.006, 0.026, 0.6, 1.2, 0.8, 24, 12)                                   # nape
        if hs in ("bob", "long"):
            for k in range(13): a_ = math.pi * (0.3 + 1.4 * k / 12); SP(H2 if k % 2 else M["hair"], -0.006 + 0.039 * math.cos(a_), 0.041 * math.sin(a_), hz - (0.046 if hs == "long" else 0.026), 0.0085, 1, 1, 1.5, 14, 7)
        if hs in ("bun", "ponytail", "topknot"): TO(M["acc"], -0.035 if hs == "bun" else (-0.04 if hs == "ponytail" else -0.008), 0, hz + (0.02 if hs == "bun" else (0.012 if hs == "ponytail" else 0.036)), 0.01, 0.0025, 16, 6, "x" if hs != "topknot" else "z")
        if hs == "ponytail": SP(M["hair"], -0.05, 0, hz - 0.035, 0.013, 1, 0.8, 1.8, 20, 10); SP(H2, -0.052, 0, hz - 0.058, 0.009, 1, 0.8, 1.6, 16, 8)
    if hs == "cap" or "cap_peak" in ex:
        SP(M["acc"], -0.004, 0, hz + 0.018, 0.044, 1, 1, 0.6, 48, 20); BX(M["acc"], 0.02, -0.03, hz + 0.012, 0.07, 0.03, hz + 0.018, 0.004, 2)
    if "peaked_cap" in ex:   # a uniform cap: flat crown, a coloured band, a black peak, a badge
        CY(M["hat"], -0.002, 0, hz + 0.022, hz + 0.05, 0.043, 0.047, 48, 0.006); CY(M["acc"], -0.002, 0, hz + 0.022, hz + 0.032, 0.0435, None, 48)
        BX(M["dark"], 0.025, -0.032, hz + 0.018, 0.072, 0.032, hz + 0.024, 0.004, 2, Matrix.Rotation(-0.15, 4, "Y")); SP(M["gold"], 0.045, 0, hz + 0.038, 0.007, 0.4, 1, 1, 16, 8)
    if "bowler" in ex:
        SP(M["hat"], -0.002, 0, hz + 0.03, 0.042, 1, 1, 0.85, 48, 20); TO(M["hat"], -0.002, 0, hz + 0.025, 0.046, 0.005, 48, 8); TO(M["dark"], -0.002, 0, hz + 0.034, 0.0425, 0.003, 48, 6)
    if "beret" in ex: SP(M["hat"], -0.006, 0.01, hz + 0.034, 0.045, 1, 1, 0.32, 48, 16); SP(M["gold"], 0.035, 0.022, hz + 0.034, 0.006, 0.4, 1, 1, 12, 6)
    if "helmet" in ex:   # a combat or hard hat: dome and rim
        SP(M["hat"], -0.003, 0, hz + 0.018, 0.048, 1.02, 1, 0.75, 56, 24); TO(M["hat"], -0.003, 0, hz + 0.008, 0.047, 0.004, 56, 8)
    if "eyeshade" in ex:   # a clerk's green visor
        TO(M["dark"], 0, 0, hz + 0.022, 0.041, 0.0025, 48, 6); BX(M_(f"h{tag}shade", "#2f8a4a", 0.2, 0, "#2a6a3a"), 0.035, -0.032, hz + 0.02, 0.075, 0.032, hz + 0.024, 0.002, 1, Matrix.Rotation(-0.35, 4, "Y"))
    if "goggles" in ex:   # pushed up on the forehead
        TO(M["leather"], 0, 0, hz + 0.022, 0.042, 0.004, 48, 8)
        for s in (-1, 1): CY(M["metal"], 0.04, s * 0.016, hz + 0.03, hz + 0.03, 0.011, None, 24, axis="x") if False else (CY(M["metal"], hz + 0.028, s * 0.016, 0.034, 0.05, 0.012, None, 24, 0.002, axis="x"), CY(M_(f"h{tag}lens", "#ffb040", 0.1, 0, "#a86a20"), hz + 0.028, s * 0.016, 0.049, 0.051, 0.009, None, 24, axis="x"))
    if "glasses" in ex:
        for s in (-1, 1): TO(M["dark"], 0.041, s * 0.015, hz + 0.004, 0.009, 0.0015, 24, 6, "x")
        BX(M["dark"], 0.04, -0.006, hz + 0.004, 0.042, 0.006, hz + 0.006, 0.0005, 1)
    if "monocle" in ex: TO(M["gold"], 0.042, -0.015, hz + 0.004, 0.0095, 0.0016, 24, 6, "x"); BX(M["gold"], 0.04, -0.02, hz - 0.06, 0.041, -0.019, hz - 0.006, 0.0004, 1)
    if "beard" in ex: SP(M["hair"], 0.03, 0, hz - 0.03, 0.02, 0.8, 1, 1.4, 24, 12)
    if "headset" in ex:
        TO(M["dark"], 0, 0, hz + 0.004, 0.043, 0.003, 40, 8, "x"); SP(M["dark"], 0, -0.042, hz, 0.012, 0.6, 1, 1, 20, 10)
        BX(M["dark"], 0.0, -0.044, hz - 0.012, 0.036, -0.04, hz - 0.008, 0.002, 1)                     # mic boom
    if "headphones" in ex: TO(M["acc"], 0, 0, SH[2] + 0.02, 0.03, 0.007, 32, 10)                       # round the neck
    if "scarf" in ex: TO(M["acc"], 0, 0, SH[2] + 0.012, 0.028, 0.011, 40, 12); BX(M["acc"], 0.035, 0.005, SH[2] - 0.07, 0.05, 0.022, SH[2] + 0.005, 0.005, 2)
    if "tie" in ex: BX(M["acc"], 0.05, -0.006, HP[2] + 0.06, 0.056, 0.006, SH[2] - 0.006, 0.002, 1)
    if "bow_tie" in ex:
        for s in (-1, 1): SP(M["acc"], 0.05, s * 0.008, SH[2] - 0.006, 0.008, 0.5, 1, 0.7, 16, 8)
    if "lanyard" in ex:
        TO(M["acc"], 0.005, 0, SH[2] - 0.01, 0.042, 0.0025, 40, 6, "y", 1.6); BX(M["under"], 0.05, -0.012, HP[2] + 0.06, 0.054, 0.012, HP[2] + 0.095, 0.002, 1)
    if "badge" in ex: BX(M["metal"], 0.054, 0.02, SH[2] - 0.04, 0.057, 0.034, SH[2] - 0.028, 0.001, 1)
    if "watch_chain" in ex: TO(M["gold"], 0.05, 0.0, HP[2] + 0.05, 0.02, 0.0015, 32, 6, "x", 1.0) if False else BX(M["gold"], 0.051, -0.02, HP[2] + 0.048, 0.053, 0.02, HP[2] + 0.051, 0.0008, 1, RX(0.25))
    if "epaulettes" in ex:
        for s in (-1, 1): BX(M["gold"], -0.02, s * 0.04, SH[2] + 0.012, 0.025, s * 0.062, SH[2] + 0.018, 0.003, 2)
    if "tac_vest" in ex:   # a plate carrier with three pouches
        shell(M["acc"], HP[2] + 0.04, SH[2] - 0.012, 0.006)
        for k in range(3): BX(M["acc"], 0.054, -0.03 + k * 0.022, HP[2] + 0.04, 0.066, -0.012 + k * 0.022, HP[2] + 0.075, 0.003, 2)
    if "hivis" in ex:   # a hi-vis vest with two silver bands
        shell(M_(f"h{tag}hv", "#e8f23a", 0.5, 0, "#6a7010"), HP[2] + 0.03, SH[2] - 0.01, 0.004)
        for z in (HP[2] + 0.05, HP[2] + 0.085): shell(M["metal"], z, z + 0.008, 0.006)
    if "bandolier" in ex:
        BX(M["leather"], -0.058, -0.008, HP[2] + 0.02, 0.058, 0.008, SH[2] + 0.0, 0.003, 1, RX(0.75))
        for k in range(5): CY(M["gold"], 0.059, -0.045 + k * 0.022, HP[2] + 0.05 + k * 0.016, HP[2] + 0.064 + k * 0.016, 0.004, None, 12)
    if "tool_belt" in ex:
        shell(M["leather"], HP[2] + 0.0, HP[2] + 0.018, 0.005)
        for s in (-1, 1): BX(M["leather"], 0.0, s * 0.045, HP[2] - 0.03, 0.03, s * 0.055, HP[2] + 0.012, 0.004, 2)
    if "sword_back" in ex:   # a straight sword across the back, hilt over the right shoulder
        rb = RX(0.55); BX(M["metal"], -0.062, -0.004, HP[2] - 0.02, -0.058, 0.004, SH[2] + 0.06, 0.0015, 1, rb)
        BX(M["acc"], -0.066, -0.006, HP[2] - 0.03, -0.054, 0.006, HP[2] + 0.17, 0.003, 2, rb)
    if "sash" in ex and tk != "robe": BX(M["acc"], -0.058, -0.012, HP[2] + 0.0, 0.058, 0.012, SH[2] - 0.0, 0.003, 1, RX(-0.7))
    out["body"] = take()
    pr = look.get("prop", "none")
    arm_up = M["under"] if tk in ("vest", "waistcoat") else M["top"]
    arm_lo = M["skin"] if tk == "polo" or "rolled" in ex else (M["under"] if tk in ("vest", "waistcoat") else M["top"])
    for s, sd in ((1, "L"), (-1, "R")):
        sx, sy, sz = SH[0], s * SH[1], SH[2]
        sculpt(arm_up, sx, sy, sz, UA, UPPER, fab=FAB_UPPER if FABRIC and arm_up is not M["skin"] and tk != "plugsuit" else None)                                                               # deltoid, bicep, elbow
        if tk == "tracksuit": BX(M["under"], sx - 0.003, sy + s * 0.0165, sz - UA + 0.01, sx + 0.003, sy + s * 0.0185, sz - 0.01, 0.0008, 1)
        if tk == "plugsuit": sculpt(M["acc"], sx, sy, sz, UA, UPPER, grow=0.0012, t0=0.5, t1=0.6)
        if "garters" in ex: TO(M["dark"], sx, sy, sz - UA * 0.55, 0.0172, 0.0025, 32, 6)
        if "pauldron" in ex and s == 1: SP(M["leather"], sx, sy + 0.008, sz - 0.006, 0.028, 1, 1, 0.75, 32, 14); TO(M["metal"], sx, sy + 0.008, sz - 0.012, 0.026, 0.0025, 32, 6)
        out["ua" + sd] = part(take(), (sx, sy, sz))
        ez = sz - UA
        if tk == "robe":   # wide sleeves, open at the wrist
            CY(M["top"], sx, sy, ez - FA + 0.014, ez, 0.026, 0.016, 32, 0.004); SP(M["skin"], sx, sy, ez - FA + 0.006, 0.014, 0.85, 0.7, 1.2, 28, 14)
        else:
            sculpt(arm_lo, sx, sy, ez, FA, FORE, fab=FAB_FORE if FABRIC and arm_lo is not M["skin"] and tk != "plugsuit" else None)                                                             # forearm, flat at the wrist
            if arm_lo is not M["skin"]: CY(M["under"] if tk != "plugsuit" else M["acc"], sx, sy, ez - FA + 0.012, ez - FA + 0.022, 0.0145, None, 24)   # cuff
            hand_s(M["skin"], sx, sy, ez - FA + 0.006, s, M["dark"] if tk == "plugsuit" else None)                       # hand (gloved in a plugsuit)
        if tk == "tracksuit": BX(M["under"], sx - 0.003, sy + s * 0.0145, ez - FA + 0.024, sx + 0.003, sy + s * 0.0165, ez - 0.004, 0.0008, 1)
        if ("watch" in ex) and s == 1: CY(M["metal"], sx, sy, ez - FA + 0.016, ez - FA + 0.022, 0.0152, None, 24)
        if s == -1 and pr != "none":                                                                         # held in the right hand
            hz_ = ez - FA - 0.004
            if pr == "tablet": BX(M["dark"], sx - 0.002, sy - 0.035, hz_ - 0.05, sx + 0.004, sy + 0.01, hz_ + 0.01, 0.003, 2)
            elif pr == "clipboard": BX(M["acc"], sx - 0.003, sy - 0.04, hz_ - 0.055, sx + 0.002, sy + 0.005, hz_ + 0.005, 0.002, 1); BX(M["under"], sx + 0.002, sy - 0.036, hz_ - 0.05, sx + 0.003, sy + 0.001, hz_, 0.0005, 1)
            elif pr == "mug": CY(M["acc"], sx + 0.012, sy, hz_ - 0.025, hz_ + 0.002, 0.011, None, 24, 0.002)
            elif pr == "laptop": BX(M["metal"], sx - 0.002, sy - 0.05, hz_ - 0.045, sx + 0.01, sy + 0.012, hz_ + 0.012, 0.003, 2)
            elif pr == "ledger": BX(M["acc"], sx - 0.004, sy - 0.04, hz_ - 0.05, sx + 0.008, sy + 0.004, hz_ + 0.006, 0.002, 2); BX(M_(f"h{tag}pg", "#f3ecd8", 0.8), sx - 0.003, sy - 0.038, hz_ - 0.048, sx + 0.009, sy + 0.002, hz_ + 0.004, 0, 1) if False else None
            elif pr == "scroll": CY(M_(f"h{tag}pp", "#efe2c0", 0.8), sx + 0.004, sy - 0.03, hz_ - 0.005, hz_ - 0.005, 0.009, None, 20, axis="y") if False else (CY(M_(f"h{tag}pp", "#efe2c0", 0.8), sx + 0.004, hz_ - 0.004, sy - 0.035, sy + 0.012, 0.009, None, 20, axis="y"), CY(M["acc"], sx + 0.004, hz_ - 0.004, sy - 0.04, sy - 0.034, 0.0105, None, 20, axis="y"))
            elif pr == "gourd": SP(M_(f"h{tag}gd", "#c8952a", 0.5), sx + 0.004, sy, hz_ - 0.02, 0.014, 1, 1, 1, 20, 10); SP(M_(f"h{tag}gd", "#c8952a", 0.5), sx + 0.004, sy, hz_ - 0.042, 0.02, 1, 1, 1, 24, 12); TO(M["acc"], sx + 0.004, sy, hz_ - 0.03, 0.01, 0.002, 16, 6)
            elif pr == "talisman": BX(M_(f"h{tag}tl", "#f2d040", 0.7), sx + 0.004, sy - 0.012, hz_ - 0.07, sx + 0.006, sy + 0.012, hz_ - 0.005, 0, 1); BX(M_(f"h{tag}tli", "#b0201a", 0.5), sx + 0.0062, sy - 0.003, hz_ - 0.06, sx + 0.0066, sy + 0.003, hz_ - 0.015, 0, 1)
            elif pr == "wrench": BX(M["metal"], sx - 0.003, sy - 0.004, hz_ - 0.07, sx + 0.003, sy + 0.004, hz_ + 0.004, 0.0015, 1); TO(M["metal"], sx, sy, hz_ - 0.072, 0.009, 0.003, 20, 6, "x")
            elif pr == "helmet": SP(M["acc"], sx + 0.01, sy - 0.03, hz_ - 0.02, 0.04, 1, 1, 1.05, 40, 20); SP(M_(f"h{tag}vz", "#1a2a3a", 0.05, 0.3), sx + 0.03, sy - 0.03, hz_ - 0.016, 0.032, 0.5, 0.9, 0.6, 32, 14)
            elif pr == "radio": BX(M["dark"], sx - 0.006, sy - 0.012, hz_ - 0.05, sx + 0.01, sy + 0.012, hz_ + 0.004, 0.003, 2); CY(M["dark"], sx + 0.002, sy + 0.006, hz_ + 0.004, hz_ + 0.05, 0.002, None, 8)
        out["fa" + sd] = part(take(), (sx, sy, ez))
        hx, hy, hzz = HP[0], s * HP[1], HP[2]
        legm = M["top"] if tk in ("jumpsuit", "plugsuit", "tracksuit") else M["pants"]
        if tk == "robe": sculpt(M["top"], hx, hy, hzz, TH, THIGH, grow=0.005)                            # the robe falls over the thigh
        else:
            sculpt(legm, hx, hy, hzz, TH, THIGH, fab=FAB_THIGH if FABRIC and tk != "plugsuit" else None)                                                       # thigh: hip, teardrop, knee
            if legm is M["pants"]: BX(PD, hx + 0.0235, hy - 0.0007, hzz - TH + 0.01, hx + 0.0245, hy + 0.0007, hzz - 0.02, 0.0003, 1)   # front crease
        if tk in ("plugsuit", "tracksuit"): BX(M["acc"] if tk == "plugsuit" else M["under"], hx - 0.003, hy + s * 0.022, hzz - TH + 0.01, hx + 0.003, hy + s * 0.025, hzz - 0.01, 0.0008, 1)
        out["th" + sd] = part(take(), (hx, hy, hzz))
        kz = hzz - TH
        lm = legm if tk != "robe" else M["pants"]
        sculpt(lm, hx, hy, kz, kz - 0.035, SHIN, grow=0.0015 if lm is M["pants"] else 0.0, fab=FAB_SHIN if FABRIC and lm is not M["skin"] and tk != "plugsuit" and not look.get("boots") else None)                # shin: calf at the back, ankle
        if lm is M["pants"] and not look.get("boots"): sculpt(lm, hx, hy, kz, kz - 0.035, SHIN, grow=0.0038, t0=0.86, t1=0.97, fab=FAB_SHIN if FABRIC else None)   # trouser hem
        if lm is M["pants"]: BX(PD, hx + 0.0175, hy - 0.0007, 0.045, hx + 0.0185, hy + 0.0007, kz - 0.008, 0.0003, 1)
        if look.get("boots"): CY(M["shoe"], hx, hy, 0.01, 0.065, 0.0205, 0.019, 32, 0.004)
        if tk == "plugsuit": TO(M["acc"], hx, hy, kz - 0.04, 0.0195, 0.0035, 32, 8)
        sole = M_(f"h{tag}sole", "#f2f0ea" if look.get("shoes", "#2a2522") in ("#f2f2f2", "#e8e8e8", "#f4f4f8") else "#1a1614", 0.6)
        shoe_s(M["shoe"], sole, hx, hy)                                                                        # shoe on its sole
        for k in range(3): BX(M_(f"h{tag}lace", darker(look.get("shoes", "#2a2522"), 1.6) if look.get("shoes", "#2a2522") not in ("#f2f2f2", "#e8e8e8", "#f4f4f8") else "#c8c8d0", 0.6), hx + 0.004 + k * 0.0055, hy - 0.006, 0.0268 - k * 0.0015, hx + 0.0055 + k * 0.0055, hy + 0.006, 0.0278 - k * 0.0015, 0.0004, 1)   # laces
        out["sh" + sd] = part(take(), (hx, hy, kz))
    return out

# ---------- the Company tower: a tech HQ (real trade) ----------
# Plan (camera at the +x, -y corner; far walls are W and N): a glass meeting room in the far W corner, the N wall
# feature by variant (coffee bar / book wall / moss wall), phone booths at the N-E, one standing desk bench of 3 pairs
# in the middle, an L sofa lounge in the near-left corner (rest), the kanban board near the camera (the request board).
CORE_SPOTS = {
    "desks": [[x, y, (math.pi / 2 if y < 0 else -math.pi / 2)] for x in (-0.15, 0.27, 0.69) for y in (-0.27, 0.37)],
    # the L sofa: 2 seats on its W arm, 3 on its S arm, all facing the coffee table; a free lane between sofa and table
    "rest": [[-0.98, -0.44, 0.0], [-0.98, -0.66, 0.0], [-0.78, -0.98, math.pi / 2], [-0.58, -0.98, math.pi / 2], [-0.38, -0.98, math.pi / 2]],
    "ask": [0.62, -0.72, 3 * math.pi / 4],
}
def plan_core(P, v):
    pal = [dict(wood="#c8a27a", sofa="#3b5b8c", carpet="#5d6670", glass="#bfe3ff", desk="#f4f4f2"),
           dict(wood="#8a5a3c", sofa="#8c3b4a", carpet="#4a5160", glass="#cfe8f0", desk="#e8e2d8"),
           dict(wood="#d9c4a0", sofa="#3c7a5a", carpet="#6d7a63", glass="#d8f0e0", desk="#f7f7f7")][v]
    W = M_(f"cw{v}", pal["wood"], 0.55); S = M_(f"cs{v}", pal["sofa"], 0.85); C = M_(f"cc{v}", pal["carpet"], 1.0)
    G = M_(f"cg{v}", pal["glass"], 0.05, 0.1); D = M_(f"cd{v}", pal["desk"], 0.4); A = M_("caccent", "#ff9a3c", 0.5)
    met, dark = P["metal"], P["dark"]; scr = P.get("screen") or M_("cscr", "#5ab8ff", 0.2, 0, "#5ab8ff")
    # standing desks: 3 pairs face to face, top at 1.05 m (0.276), monitor arm, keyboard
    for x, y, rz in CORE_SPOTS["desks"]:
        d = 1 if rz > 0 else -1; cy = y + d * 0.19
        BX(D, x - 0.18, cy - 0.11, Z0 + 0.262, x + 0.18, cy + 0.11, Z0 + 0.276, 0.004, 2)
        for u in (-0.145, 0.145):
            BX(met, x + u - 0.01, cy - 0.01, Z0, x + u + 0.01, cy + 0.01, Z0 + 0.262, 0.003, 1)
            BX(met, x + u - 0.012, cy - 0.09, Z0, x + u + 0.012, cy + 0.09, Z0 + 0.01, 0.004, 1)
        BX(dark, x - 0.1, cy + d * 0.07, Z0 + 0.31, x + 0.1, cy + d * 0.078, Z0 + 0.39, 0.003, 2)          # monitor
        BX(scr, x - 0.094, cy + d * 0.0695, Z0 + 0.315, x + 0.094, cy + d * 0.07, Z0 + 0.385, 0, 1)
        CY(met, x, cy + d * 0.085, Z0 + 0.276, Z0 + 0.32, 0.006, None, 16)
        BX(dark, x - 0.06, cy - d * 0.04, Z0 + 0.276, x + 0.06, cy - d * 0.01, Z0 + 0.281, 0.002, 1)        # keyboard
    BX(G, -0.45, -0.07, Z0 + 0.262, 1.0, -0.06, Z0 + 0.33, 0.002, 1) if False else None
    rugc = (0.28, 0.05); BX(C, -0.5, -0.55, Z0, 1.05, 0.65, Z0 + 0.003, 0.002, 1)
    # glass meeting room in the far W corner: glass on two sides, a table, 4 chairs
    x0, x1, y0, y1 = -1.08, -0.42, 0.42, 1.08
    BX(G, x1 - 0.006, y0, Z0, x1, y1 - 0.25, Z0 + 0.5, 0.002, 1); BX(G, x0, y0 - 0.006, Z0, x1, y0, Z0 + 0.5, 0.002, 1)
    BX(met, x1 - 0.01, y0 - 0.01, Z0, x1 + 0.004, y0 + 0.004, Z0 + 0.5, 0.002, 1)
    tx, ty = (x0 + x1) / 2, (y0 + y1) / 2
    BX(W, tx - 0.18, ty - 0.1, Z0 + 0.19, tx + 0.18, ty + 0.1, Z0 + 0.205, 0.006, 2); CY(met, tx, ty, Z0, Z0 + 0.19, 0.015, None, 24)
    for ux, uy in ((-0.12, -0.17), (0.12, -0.17), (-0.12, 0.17), (0.12, 0.17)):
        CY(S, tx + ux, ty + uy, Z0 + 0.1, Z0 + 0.12, 0.04, None, 36, 0.006); CY(met, tx + ux, ty + uy, Z0, Z0 + 0.1, 0.006, None, 12)
    BX(dark, x0 + 0.02, ty - 0.2, Z0 + 0.2, x0 + 0.03, ty + 0.2, Z0 + 0.43, 0.003, 1); BX(scr, x0 + 0.031, ty - 0.19, Z0 + 0.21, x0 + 0.032, ty + 0.19, Z0 + 0.42, 0, 1)
    # N wall feature by variant
    if v == 0:   # coffee bar: counter, espresso machine, 3 stools
        BX(W, -0.3, 0.95, Z0, 0.55, 1.08, Z0 + 0.24, 0.006, 2); BX(D, -0.31, 0.94, Z0 + 0.24, 0.56, 1.08, Z0 + 0.252, 0.004, 2)
        BX(met, 0.3, 1.0, Z0 + 0.252, 0.42, 1.06, Z0 + 0.33, 0.008, 2); CY(dark, 0.33, 0.99, Z0 + 0.27, Z0 + 0.29, 0.008, None, 16, axis="y")
        for k in range(3): CY(S, -0.15 + k * 0.22, 0.86, Z0 + 0.17, Z0 + 0.185, 0.03, None, 32, 0.006); CY(met, -0.15 + k * 0.22, 0.86, Z0, Z0 + 0.17, 0.005, None, 12)
        for k in range(4): CY(A, -0.2 + k * 0.05, 1.03, Z0 + 0.252, Z0 + 0.275, 0.011, None, 20, 0.002)
    elif v == 1:  # book wall with a reading bench
        BX(W, -0.3, 1.0, Z0, 0.55, 1.08, Z0 + 0.48, 0.006, 2)
        for r in range(4):
            BX(D, -0.29, 0.995, Z0 + 0.04 + r * 0.11, 0.54, 1.0, Z0 + 0.05 + r * 0.11, 0.002, 1)
            for k in range(14): BX(M_(f"bk{(r * 14 + k) % 5}", ["#a33a2a", "#2a5a8a", "#d8b040", "#3a7a4a", "#e8e0d0"][(r * 14 + k) % 5], 0.7),
                                   -0.27 + k * 0.058, 1.0, Z0 + 0.05 + r * 0.11, -0.23 + k * 0.058, 1.05, Z0 + 0.13 + r * 0.11 - (k % 3) * 0.01, 0.002, 1)
        BX(S, -0.2, 0.85, Z0 + 0.1, 0.45, 0.93, Z0 + 0.12, 0.01, 2)
    else:         # moss wall with planters
        lf = P.get("leaf") or M_("cleaf", "#4f9a4a", 0.8); lf2 = M_("cleaf2", "#6fbf5a", 0.8)
        BX(lf, -0.3, 1.04, Z0, 0.55, 1.08, Z0 + 0.46, 0.006, 2)
        for k in range(26): SP(lf2 if k % 2 else lf, -0.27 + (k % 13) * 0.065, 1.035, Z0 + 0.08 + 0.3 * (k // 13) + 0.05 * ((k * 7) % 3), 0.03, 1, 0.5, 1, 20, 10)
        for k in range(3): BX(W, -0.2 + k * 0.28, 0.9, Z0, -0.05 + k * 0.28, 1.0, Z0 + 0.1, 0.006, 2); SP(lf2, -0.125 + k * 0.28, 0.95, Z0 + 0.14, 0.06, 1.2, 0.8, 0.8, 24, 12)
    # phone booths at the N-E
    for k in range(2):
        bx = 0.68 + k * 0.22
        BX(W, bx - 0.1, 0.82, Z0, bx + 0.1, 1.08, Z0 + 0.012, 0.004, 1); BX(W, bx - 0.1, 1.06, Z0, bx + 0.1, 1.08, Z0 + 0.5, 0.004, 1)
        for s in (-1, 1): BX(W, bx + s * 0.1 - 0.008, 0.82, Z0, bx + s * 0.1, 1.08, Z0 + 0.5, 0.004, 1)
        BX(G, bx - 0.1, 0.82, Z0, bx + 0.1, 0.826, Z0 + 0.5, 0.002, 1); BX(W, bx - 0.1, 0.82, Z0 + 0.5, bx + 0.1, 1.08, Z0 + 0.515, 0.004, 1)
        CY(S, bx, 0.98, Z0 + 0.1, Z0 + 0.12, 0.04, None, 32, 0.006); CY(met, bx, 0.98, Z0, Z0 + 0.1, 0.006, None, 12)
    # lounge: L sofa in the near-left corner, coffee table, armchair, rug, floor lamp
    CY(C, -0.72, -0.72, Z0, Z0 + 0.004, 0.36, None, 72, smooth=False)
    BX(S, -1.08, -0.92, Z0, -0.92, -0.3, Z0 + 0.118, 0.025, 3); BX(S, -1.08, -0.92, Z0, -1.03, -0.3, Z0 + 0.24, 0.02, 3)
    BX(S, -1.03, -1.08, Z0, -0.26, -0.92, Z0 + 0.118, 0.025, 3); BX(S, -1.03, -1.08, Z0, -0.26, -1.03, Z0 + 0.24, 0.02, 3)
    CY(W, -0.6, -0.6, Z0 + 0.09, Z0 + 0.105, 0.08, None, 64, 0.004); CY(met, -0.6, -0.6, Z0, Z0 + 0.09, 0.012, None, 16)
    CY(met, -1.0, -1.0, Z0, Z0 + 0.48, 0.005, None, 12); CY(A, -1.0, -1.0, Z0 + 0.44, Z0 + 0.5, 0.04, 0.025, 32)
    # kanban board (the request board): faces the camera, sticky notes, a bell lamp
    kx, ky = 0.46, -0.56; rb = RZ(math.pi / 4); nx, ny = 0.707, -0.707   # long side along (1, 1), face toward the camera (1, -1)
    for s in (-1, 1): BX(met, kx + s * 0.13 * 0.707 - 0.006, ky + s * 0.13 * 0.707 - 0.006, Z0, kx + s * 0.13 * 0.707 + 0.006, ky + s * 0.13 * 0.707 + 0.006, Z0 + 0.42, 0.002, 1)
    BX(M_("kwhite", "#f4f4f2", 0.3), kx - 0.15, ky - 0.008, Z0 + 0.2, kx + 0.15, ky + 0.008, Z0 + 0.42, 0.004, 2, rb)
    notes = ["#ffd75a", "#ff9ab0", "#8ad1ff", "#9ae08a"]
    for c in range(3):
        for r in range(3 - (c == 2)):
            u = -0.1 + c * 0.1; px, py = kx + u * 0.707, ky + u * 0.707
            px, py = px + nx * 0.01, py + ny * 0.01
            BX(M_(f"kn{(c + r) % 4}", notes[(c + r) % 4], 0.8), px - 0.03, py - 0.001, Z0 + 0.36 - r * 0.06, px + 0.03, py + 0.001, Z0 + 0.4 - r * 0.06, 0, 1, rb)
    SP(M_("kbell", "#ffb02e", 0.3, 0, "#ffb02e"), kx, ky, Z0 + 0.45, 0.018, 1, 1, 1, 24, 12)
    # plants
    lf = P.get("leaf") or M_("cleaf", "#4f9a4a", 0.8); pot = P.get("pot") or M_("cpot", "#b5624a", 0.8)
    for (x, y) in ((1.0, -1.0), (1.0, 0.6), (-0.35, 0.5), (-1.0, 0.25)):
        CY(pot, x, y, Z0, Z0 + 0.08, 0.04, 0.05, 32, 0.006)
        for k in range(5): SP(lf, x + 0.025 * math.cos(k * 1.26), y + 0.025 * math.sin(k * 1.26), Z0 + 0.13 + 0.02 * (k % 2), 0.035, 1, 1, 1.3, 20, 10)

# the company tower's five: tech HQ staff (role colours on a piece of each: PO purple, Leader red, Dev blue, DBA gold, QA green)
CORE_PEOPLE = {
    "PO":     dict(skin="#e8b896", hair="#3a2418", hair_style="bob", top="#6c4bb0", top_kind="blazer", pants="#2c2f3a", acc="#b48cff", extra=("lanyard",), prop="tablet"),
    "Leader": dict(skin="#c68a62", hair="#1b1410", hair_style="short", top="#22355a", top_kind="blazer", pants="#3a3f4a", acc="#d2452a", extra=("tie", "watch"), prop="none"),
    "Dev":    dict(skin="#f0c8a8", hair="#6a4428", hair_style="short", top="#2f6db0", top_kind="hoodie", pants="#3c4a5c", acc="#1f2a38", extra=("headphones",), prop="laptop"),
    "DBA":    dict(skin="#8a5a3c", hair="#120e0c", hair_style="bun", top="#c8952a", top_kind="cardigan", pants="#4a3a2c", acc="#c0392b", extra=("glasses",), prop="mug"),
    "QA":     dict(skin="#f3d1b5", hair="#b0743a", hair_style="long", top="#1f8f6e", top_kind="polo", pants="#e8e2d4", acc="#2a5a4a", extra=("badge",), prop="clipboard"),
}
# ---------- shared builders for the themed plans: each builds at the origin facing +x (the worker's spot), at() carries it ----------
def at(x, y, rz, fn, *a, **kw):
    n0 = len(PARTS); fn(*a, **kw); Mx = Matrix.Translation((x, y, 0)) @ RZ(rz)
    for o in PARTS[n0:]: o.data.transform(Mx)
def pol(deg, r): a = math.radians(deg); return r * math.cos(a), r * math.sin(a)
def chair(seat, leg, back=True, kind="wood"):
    """a chair under a seated worker (seat top 0.118 = 45 cm); its back behind the hip"""
    if kind == "swivel":
        CY(seat, 0, 0, Z0 + 0.1, Z0 + 0.118, 0.05, None, 32, 0.008); CY(leg, 0, 0, Z0 + 0.02, Z0 + 0.1, 0.007, None, 12)
        for k in range(5): at(0, 0, k * 1.2566, BX, leg, 0.0, -0.005, Z0 + 0.008, 0.055, 0.005, Z0 + 0.02, 0.003, 1)
        if back: BX(seat, -0.075, -0.048, Z0 + 0.14, -0.06, 0.048, Z0 + 0.27, 0.012, 3); BX(leg, -0.07, -0.006, Z0 + 0.1, -0.064, 0.006, Z0 + 0.15, 0.002, 1)
        return
    if kind == "stool":
        CY(seat, 0, 0, Z0 + 0.1, Z0 + 0.118, 0.046, None, 32, 0.008)
        for k in range(3): x, y = pol(k * 120 + 30, 0.034); CY(leg, x, y, Z0, Z0 + 0.1, 0.005, None, 10)
        TO(leg, 0, 0, Z0 + 0.04, 0.032, 0.0025, 32, 6); return
    if kind == "crate":
        BX(seat, -0.055, -0.055, Z0, 0.055, 0.055, Z0 + 0.118, 0.006, 2)
        for s in (-1, 1): BX(leg, -0.057, s * 0.057 - 0.002, Z0 + 0.02, 0.057, s * 0.057 + 0.002, Z0 + 0.035, 0.001, 1); BX(leg, -0.057, s * 0.057 - 0.002, Z0 + 0.085, 0.057, s * 0.057 + 0.002, Z0 + 0.1, 0.001, 1)
        return
    if kind == "drum":   # a stone drum stool
        CY(seat, 0, 0, Z0, Z0 + 0.118, 0.05, None, 40, 0.012); TO(leg, 0, 0, Z0 + 0.1, 0.05, 0.004, 40, 6); TO(leg, 0, 0, Z0 + 0.02, 0.05, 0.004, 40, 6); return
    if kind == "folding":
        BX(seat, -0.055, -0.055, Z0 + 0.108, 0.055, 0.055, Z0 + 0.118, 0.004, 2)
        for s in (-1, 1): BX(leg, -0.06, s * 0.055 - 0.003, Z0, 0.06, s * 0.055 + 0.003, Z0 + 0.006, 0.002, 1); at(0, s * 0.055, 0, BX, leg, -0.004, -0.003, Z0, 0.004, 0.003, Z0 + 0.15, 0.002, 1, Matrix.Rotation(0.45, 4, "Y")); at(0, s * 0.055, 0, BX, leg, -0.004, -0.003, Z0, 0.004, 0.003, Z0 + 0.15, 0.002, 1, Matrix.Rotation(-0.45, 4, "Y"))
        if back: BX(seat, -0.07, -0.055, Z0 + 0.19, -0.062, 0.055, Z0 + 0.25, 0.004, 2)
        return
    if kind == "leather":   # a button-back leather armchair
        BX(seat, -0.07, -0.07, Z0 + 0.03, 0.065, 0.07, Z0 + 0.118, 0.02, 3); BX(seat, -0.085, -0.07, Z0 + 0.03, -0.06, 0.07, Z0 + 0.26, 0.02, 3)
        for s in (-1, 1): BX(seat, -0.07, s * 0.07 - 0.015, Z0 + 0.03, 0.06, s * 0.07 + 0.008, Z0 + 0.17, 0.012, 3)
        for k in range(6): SP(leg, -0.06, -0.045 + (k % 3) * 0.045, Z0 + 0.17 + (k // 3) * 0.05, 0.004, 1, 1, 1, 10, 6)
        for sx in (-0.06, 0.055):
            for sy in (-0.06, 0.06): SP(leg, sx, sy, Z0 + 0.015, 0.012, 1, 1, 1.2, 12, 6)
        return
    BX(seat, -0.06, -0.058, Z0 + 0.106, 0.06, 0.058, Z0 + 0.118, 0.004, 2)
    for sx in (-0.052, 0.052):
        for sy in (-0.05, 0.05): CY(leg, sx, sy, Z0, Z0 + 0.106, 0.0055, None, 12)
    if back:
        for sy in (-0.05, 0.05): CY(leg, -0.058, sy, Z0 + 0.106, Z0 + 0.265, 0.0055, None, 12)
        BX(seat, -0.064, -0.054, Z0 + 0.215, -0.054, 0.054, Z0 + 0.265, 0.004, 2); BX(seat, -0.063, -0.054, Z0 + 0.15, -0.056, 0.054, Z0 + 0.165, 0.002, 1)
def desk_sit(top, leg, w=0.34, d0=0.09, d1=0.3, h=0.185, ped=None):
    """a seated worker's desk (top 0.185 = 70 cm), its front edge over the knees; ped: drawer pedestals in that material"""
    BX(top, d0, -w / 2, Z0 + h - 0.012, d1, w / 2, Z0 + h, 0.004, 2)
    if ped is not None:
        for s in (-1, 1):
            BX(ped, d0 + 0.01, s * (w / 2 - 0.005), Z0, d1 - 0.01, s * (w / 2 - 0.085), Z0 + h - 0.012, 0.004, 2)
            for k in range(3): BX(leg, d0 + 0.008, s * (w / 2 - 0.035) - 0.012, Z0 + 0.03 + k * 0.05, d0 + 0.012, s * (w / 2 - 0.035) + 0.012, Z0 + 0.036 + k * 0.05, 0.001, 1)
        BX(ped, d1 - 0.03, -w / 2 + 0.08, Z0 + 0.06, d1 - 0.012, w / 2 - 0.08, Z0 + h - 0.012, 0.003, 1)   # modesty panel
    else:
        for sx in (d0 + 0.015, d1 - 0.015):
            for sy in (-w / 2 + 0.015, w / 2 - 0.015): BX(leg, sx - 0.006, sy - 0.006, Z0, sx + 0.006, sy + 0.006, Z0 + h - 0.012, 0.002, 1)
        BX(leg, d0 + 0.01, -w / 2 + 0.01, Z0 + h - 0.03, d0 + 0.016, w / 2 - 0.01, Z0 + h - 0.012, 0.002, 1)
def desk_stand(top, leg, w=0.34, d0=0.08, d1=0.28, h=0.27):
    """a standing worker's bench (top 0.27 = 1.03 m)"""
    BX(top, d0, -w / 2, Z0 + h - 0.014, d1, w / 2, Z0 + h, 0.004, 2)
    for sx in (d0 + 0.015, d1 - 0.015):
        for sy in (-w / 2 + 0.015, w / 2 - 0.015): BX(leg, sx - 0.007, sy - 0.007, Z0, sx + 0.007, sy + 0.007, Z0 + h - 0.014, 0.002, 1)
    BX(leg, d0 + 0.012, -w / 2 + 0.012, Z0 + 0.05, d1 - 0.012, w / 2 - 0.012, Z0 + 0.06, 0.002, 1)   # lower shelf
def ask_stand(board, post, face, mark=None, w=0.3):
    """the request board in the near corner: a standing board facing the camera, a light on top (lit when a run waits)"""
    for s in (-1, 1): BX(post, -0.01, s * w / 2 - 0.006, Z0, 0.002, s * w / 2 + 0.006, Z0 + 0.44, 0.002, 1)
    BX(board, -0.008, -w / 2, Z0 + 0.2, 0.008, w / 2, Z0 + 0.42, 0.004, 2); BX(face, 0.008, -w / 2 + 0.012, Z0 + 0.212, 0.01, w / 2 - 0.012, Z0 + 0.408, 0, 1)
    SP(mark or M_("kbell", "#ffb02e", 0.3, 0, "#ffb02e"), 0, 0, Z0 + 0.46, 0.018, 1, 1, 1, 24, 12)
ASK_SPOT = [0.66, -0.71, 3 * math.pi / 4]; ASK_AT = (0.5, -0.55, -math.pi / 4)   # the board faces the camera (+x, -y); the worker stands between
def ring_seats(cx, cy, r, degs): return [[cx + r * math.cos(math.radians(d)), cy + r * math.sin(math.radians(d)), math.radians(d) + math.pi] for d in degs]

# ---------- the Railway hall: a 1920s station office (real trade) ----------
# Ticket windows with brass grilles along the N wall (3 clerks seated, facing the windows); 3 roll-top desks under the
# departure board on the W wall; a pot-belly stove with slatted benches in the near-left corner (rest); the station
# clock hangs over the middle; a chalk notice board with a signal lamp in the near corner (the request board).
RAIL_SPOTS = {"desks": [[x, 0.7, math.pi / 2, 1] for x in (-0.3, 0.1, 0.5)] + [[-0.7, y, math.pi, 1] for y in (-0.05, 0.3, 0.65)],
              "rest": [[-0.75, -0.9, math.pi / 2], [-0.52, -0.9, math.pi / 2], [-0.29, -0.9, math.pi / 2], [-0.92, -0.67, 0.0], [-0.92, -0.45, 0.0]],
              "ask": ASK_SPOT}
def plan_rail(P, v):
    pal = [dict(main="#2f5d46", wood="#6a4127", rug="#7a2a22", lamp="#ffb040"), dict(main="#6a2a2a", wood="#4a2a1a", rug="#2a4a6a", lamp="#ff8a30"),
           dict(main="#2a3a5a", wood="#8a6a42", rug="#5a4a2a", lamp="#ffd070")][v]
    W = M_(f"rw{v}", pal["wood"], 0.5); G = M_(f"rg{v}", pal["main"], 0.45); B = P["brass"]; dk = P["dark"]; pa = P["paper"]
    iron = M_("riron", "#2a2826", 0.5, 0.6); glow = M_(f"rglow{v}", pal["lamp"], 0.3, 0, pal["lamp"]); fire = M_("rfire", "#ff7a2a", 0.4, 0, "#ff6a1a")
    BX(M_(f"rrug{v}", pal["rug"], 1.0), -0.35, -0.3, Z0, 0.85, 0.45, Z0 + 0.004, 0.002, 1)
    for k in range(9): BX(M_("rrugb", "#c8a24a", 0.9), -0.35 + k * 0.15, -0.3, Z0 + 0.004, -0.33 + k * 0.15, 0.45, Z0 + 0.005, 0, 1) if False else None
    # the ticket counter: a top over knee space, a back cabinet, brass grilles in arched wooden frames above, a header sign
    BX(W, -0.5, 0.79, Z0 + 0.172, 0.72, 1.06, Z0 + 0.185, 0.004, 2); BX(W, -0.5, 0.95, Z0, 0.72, 1.06, Z0 + 0.172, 0.006, 2)
    for x in (-0.5, -0.1, 0.3, 0.72):
        BX(W, x - 0.02, 0.96, Z0 + 0.185, x + 0.02, 1.0, Z0 + 0.5, 0.004, 2); BX(W, x - 0.016, 0.79, Z0, x + 0.016, 0.95, Z0 + 0.172, 0.004, 2) if x in (-0.5, 0.72) else None
    BX(W, -0.52, 0.94, Z0 + 0.44, 0.74, 1.02, Z0 + 0.52, 0.006, 2); BX(G, -0.5, 0.935, Z0 + 0.455, 0.72, 0.94, Z0 + 0.505, 0, 1)
    for c in (-0.3, 0.1, 0.5):
        TO(B, c, 0.975, Z0 + 0.36, 0.16, 0.006, 48, 8, "y"); BX(W, c - 0.18, 0.96, Z0 + 0.36, c + 0.18, 0.99, Z0 + 0.44, 0.003, 1) if False else None
        for k in range(11): CY(B, c - 0.15 + k * 0.03, 0.975, Z0 + 0.2, Z0 + 0.36 + 0.14 * math.sqrt(max(0, 1 - ((k * 0.03 - 0.15) / 0.16) ** 2)), 0.0025, None, 8)
        BX(B, c - 0.17, 0.965, Z0 + 0.185, c + 0.17, 0.99, Z0 + 0.2, 0.002, 1)
        BX(B, c - 0.05, 0.9, Z0 + 0.185, c + 0.05, 0.96, Z0 + 0.19, 0.002, 1)                                   # cash tray
        BX(dk, c + 0.08, 0.86, Z0 + 0.185, c + 0.15, 0.94, Z0 + 0.24, 0.004, 2)                                  # ticket rack
        for k in range(4): BX(M_(f"rtk{k}", ["#e8c86a", "#8ac0e8", "#e88a8a", "#9ae08a"][k], 0.7), c + 0.085 + k * 0.016, 0.855, Z0 + 0.2, c + 0.095 + k * 0.016, 0.858, Z0 + 0.235, 0, 1)
        CY(iron, c - 0.11, 0.88, Z0 + 0.185, Z0 + 0.25, 0.012, None, 16); BX(iron, c - 0.13, 0.86, Z0 + 0.24, c - 0.09, 0.9, Z0 + 0.255, 0.003, 1)   # dating press
        BX(pa, c - 0.04, 0.82, Z0 + 0.185, c + 0.03, 0.87, Z0 + 0.187, 0, 1)
        at(c, 0.7, math.pi / 2, chair, W, iron)
    # roll-top desks under the departure board
    def rolltop(tel):
        desk_sit(W, iron, 0.32, 0.09, 0.3, 0.185, W)
        BX(W, 0.22, -0.16, Z0 + 0.185, 0.3, 0.16, Z0 + 0.31, 0.005, 2); CY(W, 0.26, -0.16, 0.16, Z0 + 0.31, 0.04, None, 32, axis="y") if False else CY(W, 0.26, Z0 + 0.31, -0.16, 0.16, 0.04, None, 32, axis="y")
        for i in range(5):
            for j in range(2): BX(dk, 0.219, -0.13 + i * 0.055, Z0 + 0.2 + j * 0.05, 0.222, -0.09 + i * 0.055, Z0 + 0.24 + j * 0.05, 0.001, 1)
        BX(pa, 0.12, -0.08, Z0 + 0.185, 0.19, 0.0, Z0 + 0.19, 0, 1); CY(dk, 0.2, 0.1, Z0 + 0.185, Z0 + 0.2, 0.01, None, 16)
        if tel:   # a telegraph key and sounder
            BX(W, 0.1, 0.03, Z0 + 0.185, 0.17, 0.09, Z0 + 0.192, 0.002, 1); BX(B, 0.11, 0.055, Z0 + 0.192, 0.16, 0.065, Z0 + 0.198, 0.001, 1); SP(dk, 0.158, 0.06, Z0 + 0.202, 0.006)
            BX(W, 0.15, -0.15, Z0 + 0.185, 0.2, -0.1, Z0 + 0.19, 0.002, 1); CY(B, 0.163, -0.125, Z0 + 0.19, Z0 + 0.22, 0.006, None, 12); CY(B, 0.187, -0.125, Z0 + 0.19, Z0 + 0.22, 0.006, None, 12)
        else:      # a brass lamp
            CY(B, 0.23, 0.12, Z0 + 0.31, Z0 + 0.36, 0.004, None, 12); CY(glow, 0.23, 0.12, Z0 + 0.35, Z0 + 0.38, 0.022, 0.012, 24)
        chair(W, iron)
    for i, y in enumerate((-0.05, 0.3, 0.65)): at(-0.7, y, math.pi, rolltop, i == 1)
    # the departure board: slats of destinations, a clock at its head
    BX(dk, -1.07, -0.25, Z0 + 0.34, -1.04, 0.85, Z0 + 0.58, 0.004, 2); BX(W, -1.075, -0.27, Z0 + 0.33, -1.035, 0.87, Z0 + 0.345, 0.003, 1)
    for r in range(5):
        for c in range(3): BX(pa if c else glow, -1.039, -0.21 + c * (0.12 if c < 2 else 0.18) + (0.3 if c == 2 else 0), Z0 + 0.36 + r * 0.04, -1.037, -0.21 + c * (0.12 if c < 2 else 0.18) + (0.3 if c == 2 else 0) + (0.1 if c == 0 else 0.25), Z0 + 0.39 + r * 0.04, 0, 1)
    CY(P["clock"], Z0 + 0.53, 0.3, -1.04, -1.02, 0.045, None, 40, axis="x"); TO(B, -1.02, 0.3, Z0 + 0.53, 0.046, 0.004, 40, 6, "x")
    # the station clock, double faced, on a bracket from the ceiling
    CY(iron, 0.2, 0.15, Z0 + 0.56, Z0 + 0.66, 0.006, None, 12); CY(B, Z0 + 0.5, 0.15, 0.2 - 0.022, 0.2 + 0.022, 0.065, None, 48, axis="x")
    for s in (-1, 1):
        CY(P["clock"], Z0 + 0.5, 0.15, 0.2 + s * 0.022, 0.2 + s * 0.024, 0.056, None, 48, axis="x")
        for a in (0.0, 2.1): at(0.2 + s * 0.025, 0.15, 0, BX, dk, -0.001, -0.002, Z0 + 0.5, 0.001, 0.002, Z0 + 0.5 + (0.045 if a == 0 else 0.032), 0.0005, 1)
    # the pot-belly stove and its benches
    CY(iron, -0.6, -0.62, Z0, Z0 + 0.04, 0.06, 0.05, 32, 0.006); SP(iron, -0.6, -0.62, Z0 + 0.12, 0.07, 1, 1, 1.25, 40, 20); CY(iron, -0.6, -0.62, Z0 + 0.2, Z0 + 0.66, 0.016, None, 20)
    BX(fire, -0.545, -0.65, Z0 + 0.09, -0.535, -0.59, Z0 + 0.14, 0.003, 1, RZ(-0.6)); TO(B, -0.6, -0.62, Z0 + 0.2, 0.04, 0.005, 32, 6)
    def bench(n):
        for k in range(4): BX(W, -0.065 + k * 0.03, -n * 0.115, Z0 + 0.108, -0.045 + k * 0.03, n * 0.115, Z0 + 0.118, 0.002, 1)
        for k in range(3): BX(W, -0.085, -n * 0.115, Z0 + 0.15 + k * 0.035, -0.075, n * 0.115, Z0 + 0.17 + k * 0.035, 0.002, 1)
        for s in (-1, 1): BX(iron, -0.085, s * n * 0.115 - 0.006, Z0, 0.06, s * n * 0.115 + 0.006, Z0 + 0.12, 0.004, 2); BX(iron, -0.088, s * n * 0.115 - 0.006, Z0 + 0.1, -0.078, s * n * 0.115 + 0.006, Z0 + 0.26, 0.003, 1)
    at(-0.52, -0.9, math.pi / 2, bench, 1.25); at(-0.92, -0.56, 0, bench, 0.82)
    # the request board: a chalk notice board, a brass hand bell, a signal lamp on top
    def notice():
        ask_stand(W, iron, M_("rchalk", "#22302a", 0.9), glow)
        for k in range(5): BX(pa, 0.011, -0.1, Z0 + 0.38 - k * 0.032, 0.012, 0.02 + 0.06 * (k % 2), Z0 + 0.386 - k * 0.032, 0, 1)
        CY(B, 0.03, 0.11, Z0 + 0.2, Z0 + 0.235, 0.016, 0.006, 24); CY(dk, 0.03, 0.11, Z0 + 0.235, Z0 + 0.26, 0.004, None, 10)
    at(ASK_AT[0], ASK_AT[1], ASK_AT[2], notice)
    # parcels: a weighing scale by the E wall; a feature by variant (luggage trolley, mail sacks, a model railway)
    BX(iron, 0.86, 0.2, Z0, 1.02, 0.36, Z0 + 0.03, 0.006, 2); CY(iron, 0.99, 0.28, Z0 + 0.03, Z0 + 0.3, 0.01, None, 16); CY(P["clock"], Z0 + 0.32, 0.28, 0.96, 0.975, 0.04, None, 32, axis="x"); TO(B, 0.96, 0.28, Z0 + 0.32, 0.041, 0.004, 32, 6, "x")
    BX(P["trunk_"], 0.88, 0.22, Z0 + 0.03, 0.96, 0.32, Z0 + 0.09, 0.006, 2)
    if v == 0:
        def trolley():
            BX(iron, -0.14, -0.08, Z0 + 0.04, 0.14, 0.08, Z0 + 0.055, 0.004, 2); BX(iron, 0.135, -0.08, Z0 + 0.04, 0.15, 0.08, Z0 + 0.3, 0.004, 2)
            for s in (-1, 1): TO(dk, 0.08, s * 0.085, Z0 + 0.035, 0.026, 0.008, 24, 8, "y"); TO(dk, -0.1, s * 0.085, Z0 + 0.035, 0.026, 0.008, 24, 8, "y")
            for k, (a0, a1, z) in enumerate(((-0.13, 0.0, 0.055), (0.01, 0.13, 0.055), (-0.11, 0.06, 0.13))):
                BX(P["trunk_"], a0, -0.07, Z0 + z, a1, 0.07, Z0 + z + 0.075, 0.008, 2); BX(B, a0 - 0.002, -0.072, Z0 + z + 0.03, a1 + 0.002, 0.072, Z0 + z + 0.038, 0.001, 1)
        at(0.62, -0.05, 0.3, trolley)
    elif v == 1:
        for k in range(4): SP(M_("rsack", "#a89060", 0.95), 0.55 + (k % 2) * 0.12, -0.05 + (k // 2) * 0.12, Z0 + 0.06, 0.06, 1, 0.9, 1.1, 28, 14)
        BX(W, 0.45, 0.1, Z0, 0.75, 0.2, Z0 + 0.24, 0.006, 2)
        for i in range(6):
            for j in range(3): BX(dk, 0.46 + i * 0.048, 0.099, Z0 + 0.03 + j * 0.07, 0.5 + i * 0.048, 0.1, Z0 + 0.09 + j * 0.07, 0, 1)
    else:   # a model railway on a table: an oval track, a little engine and two coaches
        BX(W, 0.4, -0.2, Z0 + 0.17, 0.84, 0.12, Z0 + 0.185, 0.006, 2); BX(M_("rgrass", "#5a7a3a", 0.9), 0.41, -0.19, Z0 + 0.185, 0.83, 0.11, Z0 + 0.19, 0.002, 1)
        for sx in (0.42, 0.82):
            for sy in (-0.18, 0.1): BX(W, sx - 0.008, sy - 0.008, Z0, sx + 0.008, sy + 0.008, Z0 + 0.17, 0.002, 1)
        TO(P["rail"], 0.62, -0.04, Z0 + 0.192, 0.12, 0.003, 48, 6, sz=0.6); TO(P["rail"], 0.62, -0.04, Z0 + 0.192, 0.1, 0.003, 48, 6, sz=0.6)
        for k in range(3): x, y = 0.62 + 0.11 * math.cos(-0.5 + k * 0.35), -0.04 + 0.11 * math.sin(-0.5 + k * 0.35); at(x, y, -0.5 + k * 0.35 + math.pi / 2, BX, G if k else dk, -0.025, -0.01, Z0 + 0.195, 0.025, 0.01, Z0 + 0.22, 0.003, 2)
    plant(P, -0.88, 0.95, 0.34, kind=1); plant(P, 0.95, 0.85, 0.3, kind=2); plant(P, 0.95, -0.2, 0.26, kind=0)

# the railway hall's five: station staff of the 1920s
RAIL_PEOPLE = {
    "PO":     dict(skin="#e8b896", hair="#5a3a22", hair_style="short", top="#6c4b30", top_kind="waistcoat", under="#f2eee4", pants="#3a3530", acc="#7a5ab0", extra=("eyeshade", "garters"), prop="ledger"),
    "Leader": dict(skin="#d8a27a", hair="#8a8a88", hair_style="short", top="#1f2a44", top_kind="frock", pants="#1f2430", acc="#d2452a", hat="#1f2a44", extra=("peaked_cap", "watch_chain", "beard"), prop="none"),
    "Dev":    dict(skin="#f0c8a8", hair="#2a1a12", hair_style="short", top="#5a5f66", top_kind="waistcoat", under="#e8ecf2", pants="#2c3038", acc="#2f6db0", extra=("headset", "garters", "bow_tie"), prop="none"),
    "DBA":    dict(skin="#8a5a3c", hair="#120e0c", hair_style="short", top="#7a2420", top_kind="uniform", pants="#2a2420", acc="#c8952a", hat="#7a2420", extra=("peaked_cap",), prop="none"),
    "QA":     dict(skin="#f3d1b5", hair="#b0743a", hair_style="bun", top="#22304a", top_kind="uniform", pants="#22304a", acc="#1f8f6e", hat="#22304a", extra=("peaked_cap", "badge"), prop="clipboard"),
}

# ---------- the Fortified warehouse: a military logistics depot (real trade) ----------
# Pallet racks along the W wall; a quartermaster's wire cage on the N wall (2 standing behind its counter, facing the
# room); a sand table in the middle (4 standing round it); folding chairs round a crate table under a camouflage net in
# the near-left corner (rest); a field radio and mission board in the near corner (the request board).
DEPOT_SPOTS = {"desks": [[-0.3, 0.88, -math.pi / 2], [0.1, 0.88, -math.pi / 2], [-0.22, -0.05, 0.0], [0.52, -0.05, math.pi], [0.15, 0.22, -math.pi / 2], [0.15, -0.32, math.pi / 2]],
               "rest": ring_seats(-0.62, -0.62, 0.25, (90, 30, 150, 330, 210))[:5], "ask": ASK_SPOT}
def plan_depot(P, v):
    pal = [dict(c="#5d6a3a", c2="#4f5a32", rack="#d9822b", net="#4a5a32", soil="#7a6a4a"), dict(c="#a8946a", c2="#8a7a52", rack="#2f6db0", net="#a89060", soil="#c8b080"),
           dict(c="#6a7078", c2="#4a5058", rack="#c8331e", net="#d8dcd8", soil="#e8ecee")][v]
    C = M_(f"dc{v}", pal["c"], 0.8); C2 = M_(f"dc2{v}", pal["c2"], 0.7, 0.3); R = M_(f"drk{v}", pal["rack"], 0.45, 0.5); st = P["plate"]; dk = P["dark"]; wd = P["wood"]
    mesh = M_("dmesh", "#8a8f94", 0.4, 0.7); hz = P["hazard"]; red = P["red"]; jer = M_(f"djer{v}", ["#3a4a2a", "#7a6a42", "#3a3f46"][v], 0.5, 0.2)
    def crate_(x, y, z, sx, sy, sz, m=None):
        m = m or C; BX(m, x - sx, y - sy, z, x + sx, y + sy, z + sz, 0.004, 2)
        for s in (-1, 1): BX(wd if m is C else dk, x - sx - 0.002, y + s * (sy - 0.008) - 0.004, z + 0.005, x + sx + 0.002, y + s * (sy - 0.008) + 0.004, z + sz - 0.005, 0.001, 1)
        BX(M_("dsten", "#e8e2c8", 0.8), x - sx * 0.5, y - sy - 0.0015, z + sz * 0.4, x + sx * 0.5, y - sy, z + sz * 0.6, 0, 1)
    # pallet racks on the W wall: uprights, beams at two levels, pallets with crates, ammo cans and jerrycans
    for y in (-0.35, 0.12, 0.6):
        for x in (-1.06, -0.84): BX(R, x - 0.012, y - 0.012, Z0, x + 0.012, y + 0.012, Z0 + 0.52, 0.002, 1)
    for z in (0.0, 0.17, 0.34):
        for x in (-1.06, -0.84): BX(R, x - 0.01, -0.35, Z0 + z + 0.02, x + 0.01, 0.6, Z0 + z + 0.035, 0.002, 1) if z else None
        for b, (y0, y1) in enumerate(((-0.33, 0.1), (0.14, 0.58))):
            BX(wd, -1.05, y0, Z0 + z + 0.035, -0.85, y1, Z0 + z + 0.05, 0.003, 1)
            if (b + int(z * 10)) % 3 == 0: crate_(-0.95, (y0 + y1) / 2, Z0 + z + 0.05, 0.09, 0.19, 0.1)
            elif (b + int(z * 10)) % 3 == 1:
                for k in range(4): BX(C2, -1.03 + (k % 2) * 0.1, y0 + 0.02 + (k // 2) * 0.2, Z0 + z + 0.05, -0.95 + (k % 2) * 0.1, y0 + 0.17 + (k // 2) * 0.2, Z0 + z + 0.11, 0.004, 2)
            else:
                for k in range(6): BX(jer, -1.03 + (k % 2) * 0.09, y0 + 0.03 + (k // 2) * 0.14, Z0 + z + 0.05, -0.95 + (k % 2) * 0.09, y0 + 0.07 + (k // 2) * 0.14, Z0 + z + 0.14, 0.006, 2)
    for k in range(3): BX(hz, -0.82, -0.35 + k * 0.34, Z0, -0.8, -0.2 + k * 0.34, Z0 + 0.003, 0, 1)
    # the quartermaster's cage: a counter facing the room, mesh walls, an open gate, shelves on the N wall behind
    BX(wd, -0.55, 0.62, Z0 + 0.255, 0.35, 0.8, Z0 + 0.27, 0.004, 2); BX(st, -0.55, 0.62, Z0, 0.35, 0.66, Z0 + 0.255, 0.004, 2)
    BX(st, -0.56, 0.62, Z0, -0.54, 1.06, Z0 + 0.5, 0.002, 1); BX(st, 0.34, 0.62, Z0, 0.36, 0.7, Z0 + 0.5, 0.002, 1)   # the W side; the E side is the gate
    BX(st, 0.35, 0.7, Z0 + 0.01, 0.36, 0.78, Z0 + 0.48, 0.002, 1, RZ(0.0))                                             # the gate, swung back against the cage
    for k in range(2): CY(mesh, 0.355, 0.72 + k * 0.04, Z0 + 0.02, Z0 + 0.47, 0.0018, None, 6)
    BX(st, -0.55, 0.62, Z0 + 0.48, 0.35, 0.64, Z0 + 0.5, 0.002, 1); BX(st, -0.56, 0.62, Z0 + 0.48, -0.54, 1.06, Z0 + 0.5, 0.002, 1)
    for k in range(18): CY(mesh, -0.55 + k * 0.05, 0.63, Z0 + 0.39, Z0 + 0.48, 0.0018, None, 6)
    for k in range(9): BX(mesh, -0.56, 0.66 + k * 0.045, Z0 + 0.0, -0.555, 0.662 + k * 0.045, Z0 + 0.48, 0, 1)
    BX(M_("dsign", "#e6b422", 0.5), -0.25, 0.618, Z0 + 0.4, 0.05, 0.62, Z0 + 0.46, 0, 1)
    for z in (0.12, 0.27, 0.42):
        BX(st, -0.5, 0.98, Z0 + z, 0.3, 1.06, Z0 + z + 0.01, 0.002, 1)
        for k in range(7): BX([C, C2, jer][k % 3], -0.48 + k * 0.11, 0.99, Z0 + z + 0.01, -0.4 + k * 0.11, 1.05, Z0 + z + 0.07 - 0.01 * (k % 2), 0.004, 2)
    BX(M_("dpaper", "#efe5cf", 0.8), -0.36, 0.68, Z0 + 0.27, -0.24, 0.76, Z0 + 0.272, 0, 1); BX(dk, 0.02, 0.7, Z0 + 0.27, 0.18, 0.78, Z0 + 0.28, 0.003, 1); BX(P["screen"], 0.03, 0.7, Z0 + 0.28, 0.17, 0.702, Z0 + 0.33, 0, 1, RX(-0.2))
    # the sand table: a framed terrain, a river, hills, units, flags
    BX(wd, -0.13, -0.23, Z0 + 0.24, 0.43, 0.13, Z0 + 0.255, 0.004, 2)
    for sx in (-0.11, 0.41):
        for sy in (-0.21, 0.11): BX(dk, sx - 0.008, sy - 0.008, Z0, sx + 0.008, sy + 0.008, Z0 + 0.24, 0.002, 1)
    BX(M_(f"dsand{v}", pal["soil"], 0.95), -0.12, -0.22, Z0 + 0.255, 0.42, 0.12, Z0 + 0.26, 0.002, 1)
    for k, (x, y, r) in enumerate(((0.0, 0.0, 0.06), (0.25, -0.1, 0.08), (0.32, 0.06, 0.05), (-0.05, -0.15, 0.04))): SP(M_(f"dhill{v}", pal["net"], 0.9), x, y, Z0 + 0.26, r, 1, 1, 0.35, 32, 12)
    BX(M_("driver", "#3a7ab0", 0.2), -0.12, -0.04, Z0 + 0.26, 0.42, -0.02, Z0 + 0.262, 0, 1, RZ(0.25))
    for k in range(6): BX(red if k < 3 else P["b2"], 0.0 + k * 0.06, -0.12 + (k % 3) * 0.08, Z0 + 0.262, 0.02 + k * 0.06, -0.105 + (k % 3) * 0.08, Z0 + 0.272, 0.002, 1)
    for x, y in ((0.12, 0.08), (0.36, -0.16)): CY(dk, x, y, Z0 + 0.26, Z0 + 0.31, 0.0015, None, 6); BX(red, x, y - 0.001, Z0 + 0.29, x + 0.02, y + 0.001, Z0 + 0.305, 0, 1)
    # the rest corner: a crate table, a kettle and mugs, five folding chairs, a camouflage net over it
    crate_(-0.62, -0.62, Z0, 0.09, 0.09, 0.16); CY(P["metal"], -0.6, -0.6, Z0 + 0.16, Z0 + 0.2, 0.02, 0.016, 24, 0.004); CY(P["metal"], -0.6, -0.6, Z0 + 0.2, Z0 + 0.21, 0.006, None, 12)
    for k in range(3): CY(P["mug"], -0.67 + k * 0.03, -0.66, Z0 + 0.16, Z0 + 0.18, 0.008, None, 16, 0.001)
    for x, y, rz in DEPOT_SPOTS["rest"]: at(x, y, rz, chair, C2, dk, True, "folding")
    BX(M_(f"dnet{v}", pal["net"], 1.0), -1.06, -1.06, Z0 + 0.53, -0.2, -0.2, Z0 + 0.535, 0.002, 1)
    for k in range(30): SP(M_(f"dleaf{v}{k % 2}", [pal["net"], pal["c"]][k % 2], 0.95), -1.0 + (k * 0.137) % 0.78, -1.0 + (k * 0.291) % 0.78, Z0 + 0.525, 0.04, 1, 1, 0.3, 16, 6)
    for x, y in ((-0.22, -0.22), (-1.04, -0.22), (-0.22, -1.04)): CY(dk, x, y, Z0, Z0 + 0.535, 0.006, None, 10)
    # the request board: a field radio on a folding table, a mission board with a map, a red beacon on the whip antenna
    def mission():
        ask_stand(M_("dcork", "#a8804a", 0.9), dk, M_("dmap", "#d7c49a", 0.9), red)
        for k in range(5): SP([red, P["b2"], hz][k % 3], 0.011, -0.1 + k * 0.05, Z0 + 0.25 + (k * 37 % 5) * 0.03, 0.006, 1, 1, 1, 10, 6)
        BX(dk, 0.02, 0.17, Z0 + 0.2, 0.1, 0.25, Z0 + 0.25, 0.006, 2); CY(dk, 0.03, 0.24, Z0 + 0.25, Z0 + 0.48, 0.0015, None, 6)
    at(ASK_AT[0], ASK_AT[1], ASK_AT[2], mission)
    # sandbags along the E wall, jerrycans, a feature in the N-E corner by variant (forklift, airdrop, generator)
    for r in range(2):
        for k in range(5 - r): SP(P["sand"], 0.98, -0.15 + k * 0.1 + r * 0.05, Z0 + 0.025 + r * 0.045, 0.06, 0.5, 0.85, 0.4, 20, 10)
    for k in range(3): BX(jer, 0.9 + (k % 2) * 0.07, -0.5 + k * 0.05, Z0, 0.96 + (k % 2) * 0.07, -0.46 + k * 0.05, Z0 + 0.1, 0.006, 2)
    if v == 0:
        def forklift():
            BX(hz, -0.13, -0.08, Z0 + 0.03, 0.12, 0.08, Z0 + 0.13, 0.012, 3); BX(dk, -0.16, -0.08, Z0 + 0.03, -0.1, 0.08, Z0 + 0.16, 0.012, 3)
            for x in (-0.09, 0.07):
                for s in (-1, 1): CY(dk, x, Z0 + 0.04, s * 0.07, s * 0.09, 0.04, None, 24, axis="y"); CY(P["metal"], x, Z0 + 0.04, s * 0.09, s * 0.093, 0.022, None, 16, axis="y")
            BX(dk, -0.03, -0.05, Z0 + 0.13, 0.03, 0.05, Z0 + 0.17, 0.01, 2); BX(dk, -0.06, -0.05, Z0 + 0.13, -0.035, 0.05, Z0 + 0.22, 0.008, 2)
            for s in (-1, 1): BX(P["metal"], 0.12, s * 0.05 - 0.01, Z0 + 0.03, 0.14, s * 0.05 + 0.01, Z0 + 0.4, 0.003, 1); BX(dk, -0.1, s * 0.075 - 0.006, Z0 + 0.13, -0.09, s * 0.075 + 0.006, Z0 + 0.32, 0.002, 1); BX(dk, 0.08, s * 0.075 - 0.006, Z0 + 0.13, 0.09, s * 0.075 + 0.006, Z0 + 0.32, 0.002, 1)
            BX(dk, -0.1, -0.08, Z0 + 0.32, 0.09, 0.08, Z0 + 0.33, 0.003, 1); CY(dk, 0.04, 0.0, Z0 + 0.17, Z0 + 0.2, 0.004, None, 8); TO(dk, 0.04, 0.0, Z0 + 0.205, 0.02, 0.003, 20, 6)
            for s in (-1, 1): BX(P["metal"], 0.14, s * 0.045 - 0.01, Z0 + 0.08, 0.32, s * 0.045 + 0.01, Z0 + 0.09, 0.002, 1)
            BX(wd, 0.15, -0.09, Z0 + 0.09, 0.31, 0.09, Z0 + 0.105, 0.003, 1); crate_(0.23, 0.0, Z0 + 0.105, 0.075, 0.085, 0.11)
        at(0.84, 0.64, -math.pi / 2, forklift)
    elif v == 1:
        for k in range(3): crate_(0.6 + (k % 2) * 0.2, 0.62 + (k // 2) * 0.2, Z0, 0.09, 0.09, 0.15)
        crate_(0.7, 0.68, Z0 + 0.15, 0.08, 0.08, 0.12, C2); SP(M_("dchute", "#e8e2d0", 0.95), 0.86, 0.86, Z0 + 0.06, 0.12, 1.2, 1.0, 0.45, 32, 12)
    else:
        BX(C2, 0.55, 0.62, Z0, 0.85, 0.82, Z0 + 0.18, 0.012, 3); BX(dk, 0.56, 0.61, Z0 + 0.04, 0.84, 0.615, Z0 + 0.14, 0.002, 1)
        for k in range(6): BX(dk, 0.58 + k * 0.045, 0.605, Z0 + 0.05, 0.6 + k * 0.045, 0.61, Z0 + 0.13, 0, 1)
        CY(P["metal"], 0.9, 0.9, Z0, Z0 + 0.56, 0.008, None, 12)
        for k in range(4): x = 0.84 + (k % 2) * 0.12; BX(dk, x - 0.035, 0.87, Z0 + 0.5 + (k // 2) * 0.06, x + 0.035, 0.9, Z0 + 0.55 + (k // 2) * 0.06, 0.004, 2); BX(P["bulb"], x - 0.03, 0.865, Z0 + 0.505 + (k // 2) * 0.06, x + 0.03, 0.87, Z0 + 0.545 + (k // 2) * 0.06, 0, 1)
    CY(dk, -1.0, 0.95, Z0, Z0 + 0.5, 0.005, None, 10); BX(M_(f"dflag{v}", pal["c"], 0.9), -1.0, 0.95, Z0 + 0.38, -0.86, 0.951, Z0 + 0.48, 0, 1); BX(hz, -0.97, 0.949, Z0 + 0.42, -0.89, 0.952, Z0 + 0.44, 0, 1)

# the depot's five: a logistics unit in fatigues and boots
DEPOT_PEOPLE = {
    "PO":     dict(skin="#e8b896", hair="#3a2418", hair_style="bun", top="#5d6a3a", top_kind="uniform", pants="#55603a", acc="#7a5ab0", hat="#6a1e3a", extra=("beret",), prop="tablet", boots=True, shoes="#2a2420"),
    "Leader": dict(skin="#c68a62", hair="#1b1410", hair_style="short", top="#4f5a32", top_kind="uniform", pants="#4a5530", acc="#d2452a", hat="#3a4428", extra=("peaked_cap", "epaulettes"), prop="none", boots=True, shoes="#2a2420"),
    "Dev":    dict(skin="#f0c8a8", hair="#6a4428", hair_style="short", top="#5d6a3a", top_kind="shirt", pants="#55603a", acc="#3a4a5a", hat="#4a5530", extra=("tac_vest", "headset", "helmet"), prop="radio", boots=True, shoes="#2a2420"),
    "DBA":    dict(skin="#8a5a3c", hair="#120e0c", hair_style="short", top="#4a5038", top_kind="shirt", pants="#55603a", acc="#c8952a", extra=("glasses",), prop="clipboard", boots=True, shoes="#2a2420"),
    "QA":     dict(skin="#f3d1b5", hair="#b0743a", hair_style="ponytail", top="#5d6a3a", top_kind="shirt", pants="#55603a", acc="#1f8f6e", hat="#e8c020", extra=("hivis", "helmet"), prop="clipboard", boots=True, shoes="#2a2420"),
}

# ---------- the Arcade: a 1980s arcade (real trade) ----------
# Upright cabinets along the W and N walls (6 players stand at them); a middle feature by variant (two pinball machines,
# air hockey, a sit-down racer); a chrome and red vinyl snack corner with a jukebox in the near-left (rest); the prize
# and change counter in the near corner (the request board). A cosmic carpet, neon tubes high on the walls.
ARC_SPOTS = {"desks": [[-0.66, y, math.pi] for y in (-0.15, 0.2, 0.55)] + [[x, 0.66, math.pi / 2] for x in (-0.15, 0.2, 0.55)],
             "rest": ring_seats(-0.62, -0.64, 0.25, (90, 30, 150, 330, 270)), "ask": ASK_SPOT}
def plan_arcade(P, v):
    pal = [dict(c=("#e83e8c", "#2fc4e8", "#ffd23a", "#7a3cff", "#3ad17a", "#ff7a2a"), neon=("#ff5ad0", "#5affea"), carpet="#1a1430", vinyl="#d22a3a"),
           dict(c=("#2f7de1", "#ffb020", "#3ad17a", "#e83e8c", "#ff4f4f", "#2fe8d0"), neon=("#5affea", "#ffe05a"), carpet="#101a30", vinyl="#2a6ad2"),
           dict(c=("#7a3cff", "#ff4f7a", "#2fe8d0", "#ffd23a", "#2f7de1", "#e83e8c"), neon=("#ffe05a", "#ff5ad0"), carpet="#2a1028", vinyl="#e8a020")][v]
    dk = P["dark"]; mt = P["metal"]; chrome = M_("achrome", "#e8ecf2", 0.12, 1.0)
    BX(M_(f"acarp{v}", pal["carpet"], 1.0), -1.06, -1.06, Z0, 1.06, 1.06, Z0 + 0.003, 0, 1)
    conf = [M_(f"aconf{k}{v}", c, 0.5, 0, c) for k, c in enumerate(pal["neon"] + ("#ffd23a",))]
    for k in range(70):
        x = -1.0 + (k * 0.613) % 2.0; y = -1.0 + (k * 0.377) % 2.0
        at(x, y, k * 0.9, BX, conf[k % 3], -0.02, -0.003, Z0 + 0.003, 0.02, 0.003, Z0 + 0.0045, 0, 1) if k % 2 else TO(conf[k % 3], x, y, Z0 + 0.0035, 0.012, 0.0025, 16, 4, sz=0.3)
    def cabinet(k):
        c = M_(f"acab{k}{v}", pal["c"][k % 6], 0.35); g = M_(f"ascr{k}{v}", pal["c"][(k + 2) % 6], 0.2, 0, pal["c"][(k + 2) % 6])
        BX(dk, 0.14, -0.082, Z0, 0.36, 0.082, Z0 + 0.48, 0.006, 2)
        for s in (-1, 1): BX(c, 0.13, s * 0.082 - 0.006, Z0, 0.37, s * 0.082 + 0.006, Z0 + 0.49, 0.006, 2)
        BX(c, 0.1, -0.08, Z0 + 0.235, 0.16, 0.08, Z0 + 0.265, 0.008, 2, Matrix.Rotation(0.18, 4, "Y"))                      # control panel
        CY(dk, 0.125, -0.035, Z0 + 0.265, Z0 + 0.29, 0.003, None, 10); SP(P["btnr"] if k % 2 else P["btnb"], 0.125, -0.035, Z0 + 0.295, 0.009, 1, 1, 1, 16, 8)
        for j in range(3): CY([P["btnr"], P["btny"], P["btnb"]][j], 0.12 + 0.012 * (j % 2), 0.0 + j * 0.022, Z0 + 0.262, Z0 + 0.27, 0.0065, None, 16)
        BX(dk, 0.15, -0.07, Z0 + 0.28, 0.17, 0.07, Z0 + 0.43, 0.003, 1, Matrix.Rotation(-0.25, 4, "Y")); BX(g, 0.168, -0.06, Z0 + 0.29, 0.172, 0.06, Z0 + 0.41, 0, 1, Matrix.Rotation(-0.25, 4, "Y"))
        BX(g, 0.135, -0.075, Z0 + 0.44, 0.15, 0.075, Z0 + 0.48, 0.002, 1)                                                     # marquee
        BX(dk, 0.135, -0.03, Z0 + 0.07, 0.14, 0.03, Z0 + 0.15, 0.002, 1)
        for s in (-1, 1): BX(P["btnr"], 0.132, s * 0.015 - 0.005, Z0 + 0.12, 0.136, s * 0.015 + 0.005, Z0 + 0.135, 0, 1)
        for j in range(3): BX(M_(f"astripe{j}", ["#ffffff", "#ffd23a", "#ff5ad0"][j], 0.4), 0.15 + j * 0.06, 0.0885, Z0 + 0.05, 0.19 + j * 0.06, 0.0895, Z0 + 0.4 - j * 0.1, 0, 1)
    for i, (x, y, rz) in enumerate(ARC_SPOTS["desks"]): at(x, y, rz, cabinet, i)
    at(-0.5, 0.66, math.pi / 2, cabinet, 7); at(0.85, 0.66, math.pi / 2, cabinet, 8)
    # the middle feature
    if v == 0:   # two pinball machines
        def pinball(k):
            for sx in (0.02, 0.3):
                for sy in (-0.06, 0.06): BX(chrome, sx - 0.006, sy - 0.006, Z0, sx + 0.006, sy + 0.006, Z0 + 0.2, 0.002, 1)
            BX(M_(f"apb{k}{v}", pal["c"][k + 2], 0.35), 0.0, -0.075, Z0 + 0.19, 0.32, 0.075, Z0 + 0.25, 0.006, 2, Matrix.Rotation(-0.1, 4, "Y"))
            BX(M_(f"apf{k}", pal["c"][k + 4], 0.3, 0, pal["c"][k + 4]), 0.01, -0.065, Z0 + 0.251, 0.31, 0.065, Z0 + 0.253, 0, 1, Matrix.Rotation(-0.1, 4, "Y"))
            for j in range(3): CY(conf[j], 0.12 + j * 0.06, -0.03 + j * 0.03, Z0 + 0.25 + 0.012 * j, Z0 + 0.275 + 0.012 * j, 0.012, None, 16)
            BX(dk, 0.3, -0.075, Z0 + 0.27, 0.33, 0.075, Z0 + 0.44, 0.006, 2); BX(conf[k], 0.296, -0.065, Z0 + 0.29, 0.3, 0.065, Z0 + 0.43, 0, 1)
        at(-0.05, -0.15, 0, pinball, 0); at(-0.05, 0.15, 0, pinball, 1)
    elif v == 1:  # air hockey
        BX(M_(f"aah{v}", pal["c"][0], 0.35), -0.2, -0.13, Z0 + 0.16, 0.35, 0.13, Z0 + 0.2, 0.008, 2); BX(M_("aice", "#e8f4ff", 0.1), -0.19, -0.12, Z0 + 0.2, 0.34, 0.12, Z0 + 0.203, 0, 1)
        for sx in (-0.17, 0.32):
            for sy in (-0.1, 0.1): BX(dk, sx - 0.01, sy - 0.01, Z0, sx + 0.01, sy + 0.01, Z0 + 0.16, 0.003, 1)
        TO(conf[0], 0.075, 0, Z0 + 0.204, 0.05, 0.002, 32, 4); BX(conf[1], -0.2, -0.13, Z0 + 0.2, 0.35, -0.12, Z0 + 0.215, 0.002, 1); BX(conf[1], -0.2, 0.12, Z0 + 0.2, 0.35, 0.13, Z0 + 0.215, 0.002, 1)
        CY(P["btnr"], -0.1, 0.02, Z0 + 0.203, Z0 + 0.215, 0.02, None, 24, 0.004); CY(P["btnb"], 0.25, -0.03, Z0 + 0.203, Z0 + 0.215, 0.02, None, 24, 0.004); CY(dk, 0.1, 0.01, Z0 + 0.203, Z0 + 0.207, 0.012, None, 20)
    else:          # a sit-down racer
        def racer():
            BX(M_(f"arc{v}", pal["c"][1], 0.35), -0.05, -0.12, Z0, 0.32, 0.12, Z0 + 0.12, 0.012, 3); BX(dk, -0.05, -0.08, Z0 + 0.12, 0.08, 0.08, Z0 + 0.16, 0.02, 3); BX(dk, -0.06, -0.08, Z0 + 0.12, -0.03, 0.08, Z0 + 0.3, 0.015, 3)
            BX(M_(f"arc2{v}", pal["c"][1], 0.35), 0.22, -0.12, Z0 + 0.12, 0.34, 0.12, Z0 + 0.45, 0.01, 2); BX(conf[0], 0.215, -0.1, Z0 + 0.22, 0.22, 0.1, Z0 + 0.38, 0, 1)
            TO(dk, 0.17, 0.0, Z0 + 0.22, 0.035, 0.006, 32, 8, "x"); BX(conf[1], 0.22, -0.12, Z0 + 0.43, 0.34, 0.12, Z0 + 0.45, 0.002, 1)
        at(-0.05, -0.05, 0, racer)
    # neon tubes high on the far walls
    for k, (a, b) in enumerate((((-1.05, -0.9), (-1.04, 0.9)), ((-0.9, 1.04), (0.95, 1.05)))):
        BX(conf[k], a[0], a[1], Z0 + 0.54, b[0], b[1], Z0 + 0.55, 0.004, 1); BX(conf[1 - k], a[0], a[1], Z0 + 0.57, b[0], b[1], Z0 + 0.578, 0.003, 1)
    # the rest corner: a chrome table, red vinyl stools, a jukebox
    CY(chrome, -0.62, -0.64, Z0, Z0 + 0.012, 0.06, None, 32, 0.004); CY(chrome, -0.62, -0.64, Z0, Z0 + 0.18, 0.012, None, 16); CY(M_("aformica", "#f2eee4", 0.3), -0.62, -0.64, Z0 + 0.18, Z0 + 0.195, 0.11, None, 48, 0.004); TO(chrome, -0.62, -0.64, Z0 + 0.188, 0.11, 0.005, 48, 6)
    CY(P["mug"], -0.6, -0.62, Z0 + 0.195, Z0 + 0.24, 0.012, 0.016, 16); CY(P["btnr"], -0.6, -0.62, Z0 + 0.24, Z0 + 0.245, 0.017, None, 16); CY(P["btny"], -0.66, -0.67, Z0 + 0.195, Z0 + 0.2, 0.03, None, 24)
    for x, y, rz in ARC_SPOTS["rest"]: at(x, y, rz, chair, M_(f"avinyl{v}", pal["vinyl"], 0.3), chrome, False, "stool")
    def jukebox():
        BX(M_("ajwood", "#6a3a22", 0.4), -0.06, -0.09, Z0, 0.06, 0.09, Z0 + 0.3, 0.01, 2); CY(M_("ajwood", "#6a3a22", 0.4), 0.0, Z0 + 0.3, -0.06, 0.06, 0.09, None, 40, axis="x") if False else CY(M_("ajwood", "#6a3a22", 0.4), Z0 + 0.3, 0, -0.06, 0.06, 0.09, None, 40, axis="x")
        TO(conf[0], 0.06, 0, Z0 + 0.3, 0.08, 0.008, 40, 8, "x"); BX(conf[1], 0.061, -0.07, Z0 + 0.05, 0.065, -0.06, Z0 + 0.3, 0, 1); BX(conf[1], 0.061, 0.06, Z0 + 0.05, 0.065, 0.07, Z0 + 0.3, 0, 1)
        BX(M_("ajglass", "#ffe8b0", 0.1, 0, "#ffc060"), 0.059, -0.05, Z0 + 0.2, 0.063, 0.05, Z0 + 0.3, 0, 1); BX(chrome, 0.06, -0.05, Z0 + 0.1, 0.064, 0.05, Z0 + 0.18, 0.002, 1)
    at(-0.98, -0.82, 0, jukebox)
    # the request board: a glass prize case with a CHANGE sign and a bell
    def prize():
        BX(M_("apriz", "#3a2a4a", 0.4), -0.06, -0.17, Z0, 0.06, 0.17, Z0 + 0.13, 0.008, 2); BX(P["glass"], -0.055, -0.165, Z0 + 0.13, 0.055, 0.165, Z0 + 0.24, 0.003, 1)
        for k in range(6): SP(M_(f"aplush{k}", pal["c"][k], 0.9), -0.02 + (k % 2) * 0.04, -0.12 + k * 0.048, Z0 + 0.155, 0.022, 1, 1, 1, 20, 10)
        BX(dk, -0.004, -0.15, Z0 + 0.25, 0.004, 0.15, Z0 + 0.4, 0.003, 1); BX(conf[0], 0.004, -0.13, Z0 + 0.28, 0.008, 0.13, Z0 + 0.37, 0, 1)
        SP(M_("kbell", "#ffb02e", 0.3, 0, "#ffb02e"), 0, 0, Z0 + 0.43, 0.018, 1, 1, 1, 24, 12); SP(chrome, 0.03, 0.1, Z0 + 0.25, 0.015, 1, 1, 0.6, 20, 10)
    at(ASK_AT[0], ASK_AT[1], ASK_AT[2], prize)
    # a token machine by the E wall, a gumball machine
    BX(M_("atok", "#c0c4ca", 0.25, 0.8), 0.92, 0.15, Z0, 1.04, 0.3, Z0 + 0.4, 0.008, 2); BX(conf[0], 0.915, 0.17, Z0 + 0.3, 0.92, 0.28, Z0 + 0.36, 0, 1); BX(dk, 0.915, 0.2, Z0 + 0.12, 0.92, 0.25, Z0 + 0.17, 0.002, 1)
    CY(M_("agum", "#d22a3a", 0.3), 0.95, -0.2, Z0, Z0 + 0.15, 0.025, 0.04, 24); SP(P["glass"], 0.95, -0.2, Z0 + 0.2, 0.05, 1, 1, 1, 32, 16)
    for k in range(8): SP(conf[k % 3], 0.95 + 0.025 * math.cos(k), -0.2 + 0.025 * math.sin(k), Z0 + 0.18 + 0.012 * (k % 3), 0.01, 1, 1, 1, 10, 6)

# the arcade's five: 1980s regulars and the manager
ARC_PEOPLE = {
    "PO":     dict(skin="#e8b896", hair="#3a2418", hair_style="ponytail", top="#8a4be0", top_kind="jacket", under="#f4f2ee", pants="#3a5a8a", acc="#2fe8d0", extra=("headphones",), prop="none", shoes="#f2f2f2"),
    "Leader": dict(skin="#c68a62", hair="#1b1410", hair_style="long", top="#c8202a", top_kind="blazer", under="#1a1a1a", pants="#2a2a30", acc="#ffd23a", extra=("rolled", "bow_tie"), prop="none"),
    "Dev":    dict(skin="#f0c8a8", hair="#6a4428", hair_style="cap", top="#4a6a9a", top_kind="jacket", under="#e8e8e8", pants="#2c3c5c", acc="#2f6db0", extra=(), prop="none", shoes="#e8e8e8"),
    "DBA":    dict(skin="#8a5a3c", hair="#120e0c", hair_style="short", top="#d8a020", top_kind="jacket", under="#f4f2ee", pants="#3a3a42", acc="#7a1e2a", extra=("glasses",), prop="mug", shoes="#f2f2f2"),
    "QA":     dict(skin="#f3d1b5", hair="#b0743a", hair_style="bob", top="#1f8f6e", top_kind="tracksuit", under="#ffffff", pants="#1f8f6e", acc="#ffffff", extra=(), prop="none", shoes="#f2f2f2"),
}

# ---------- the Counting house: a Victorian bank (real trade) ----------
# A mahogany teller counter with brass grilles across the N side (3 tellers seated behind it, facing the room); the
# manager's pedestal desk and a clerk's desk on the W wall; a standing slant ledger desk in the middle; a chesterfield
# and wing chairs by the fireplace in the near-left corner (rest); a writing stand with a brass bell (the request board).
# Marble columns, a chandelier, a grandfather clock, a chequered marble floor.
BANK_SPOTS = {"desks": [[x, 0.84, -math.pi / 2, 1] for x in (-0.3, 0.1, 0.5)] + [[-0.8, -0.02, 0.0, 1], [-0.8, 0.38, 0.0, 1], [0.32, 0.03, math.pi / 2]],
              "rest": [[-0.66, -0.9, math.pi / 2], [-0.44, -0.9, math.pi / 2], [-0.22, -0.9, math.pi / 2], [-0.6, -0.45, -math.pi / 2], [-0.24, -0.45, -math.pi / 2]],
              "ask": ASK_SPOT}
def plan_bank(P, v):
    pal = [dict(w="#5a2a1a", rug="#7a1e2a", lea="#2e4a32", chk="#2a2a2a"), dict(w="#3a2418", rug="#1e3a6a", lea="#6a1e1e", chk="#3a3028"), dict(w="#6a3a22", rug="#2a5a3a", lea="#3a2a1a", chk="#1e2a3a")][v]
    W = M_(f"bw{v}", pal["w"], 0.3); L = M_(f"blea{v}", pal["lea"], 0.55); G = P["gold"]; B = P["brass"]; mb = P["marble"]; pa = P["paper"]; dk = P["dark"]
    gl = P["greenglass"]; fire = M_("bfire", "#ff7a2a", 0.4, 0, "#ff6a1a"); cand = M_("bcand", "#fff0c0", 0.3, 0, "#ffd890")
    chk = M_(f"bchk{v}", pal["chk"], 0.15); P.setdefault("clock", M_("bclock", "#f5f1e6", 0.5))
    for i in range(14):
        for j in range(14):
            if (i + j) % 2: BX(chk, -1.06 + i * 0.152, -1.06 + j * 0.152, Z0, -0.908 + i * 0.152, -0.908 + j * 0.152, Z0 + 0.002, 0, 1)
    BX(M_(f"brug{v}", pal["rug"], 1.0), -0.95, -1.0, Z0 + 0.002, 0.0, -0.32, Z0 + 0.005, 0.002, 1); BX(G, -0.95, -1.0, Z0 + 0.005, 0.0, -0.98, Z0 + 0.006, 0, 1)
    # the teller counter: the public front (marble top), the tellers' working top over knee space, grilles in arched frames
    BX(W, -0.5, 0.5, Z0, 0.72, 0.56, Z0 + 0.26, 0.006, 2); BX(mb, -0.52, 0.48, Z0 + 0.26, 0.74, 0.58, Z0 + 0.275, 0.004, 2)
    for k in range(10): BX(G, -0.46 + k * 0.12, 0.497, Z0 + 0.06, -0.38 + k * 0.12, 0.5, Z0 + 0.2, 0.002, 1)   # gilt panels
    BX(W, -0.5, 0.56, Z0 + 0.172, 0.72, 0.75, Z0 + 0.185, 0.004, 2)
    for x in (-0.5, -0.1, 0.3, 0.72): BX(W, x - 0.02, 0.5, Z0 + 0.275, x + 0.02, 0.56, Z0 + 0.5, 0.004, 2)
    BX(W, -0.52, 0.49, Z0 + 0.46, 0.74, 0.57, Z0 + 0.54, 0.006, 2); BX(G, -0.4, 0.488, Z0 + 0.48, 0.62, 0.49, Z0 + 0.52, 0, 1)
    for c in (-0.3, 0.1, 0.5):
        TO(B, c, 0.53, Z0 + 0.36, 0.1, 0.006, 40, 8, "y")
        for k in range(7): CY(B, c - 0.15 + k * 0.05, 0.53, Z0 + 0.275, Z0 + 0.46, 0.0025, None, 8) if abs(c - 0.15 + k * 0.05 - c) > 0.09 else None
        BX(B, c - 0.06, 0.48, Z0 + 0.275, c + 0.06, 0.53, Z0 + 0.28, 0.002, 1)                     # the brass pass-through tray
        BX(pa, c - 0.06, 0.6, Z0 + 0.185, c + 0.04, 0.68, Z0 + 0.187, 0, 1); CY(dk, c + 0.08, 0.66, Z0 + 0.185, Z0 + 0.2, 0.01, None, 16)
        for k in range(4): CY(G, c + 0.03 + (k % 2) * 0.014, 0.6 + (k // 2) * 0.014, Z0 + 0.185, Z0 + 0.19 + 0.004 * k, 0.006, None, 12)   # coin stacks
        at(c, 0.84, -math.pi / 2, chair, L, W)
    # behind the tellers, by variant: the vault door, ledger shelves, the founder's portrait and a wall clock
    if v == 0:
        BX(mb, -0.4, 1.0, Z0, 0.2, 1.06, Z0 + 0.52, 0.006, 2)
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=64, radius1=0.21, radius2=0.21, depth=0.04); _bev(bm, 0.01, 2)
        _obj(bm, P["steel"], True, Matrix.Translation((-0.1, 0.98, Z0 + 0.26)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
        for a in range(6): at(-0.1, 0.955, 0, BX, G, -0.004, -0.004, Z0 + 0.26, 0.004, 0.004, Z0 + 0.36, 0.002, 1, Matrix.Rotation(a * math.pi / 3, 4, "Y"))
        TO(G, -0.1, 0.955, Z0 + 0.26, 0.04, 0.008, 40, 10, "y"); TO(G, -0.1, 0.958, Z0 + 0.26, 0.19, 0.006, 64, 8, "y")
    elif v == 1:
        BX(W, -0.5, 0.98, Z0, 0.72, 1.06, Z0 + 0.5, 0.006, 2)
        for r in range(4):
            BX(W, -0.49, 0.975, Z0 + 0.06 + r * 0.11, 0.71, 0.98, Z0 + 0.065 + r * 0.11, 0.001, 1)
            for k in range(24): BX([P["ledger"], L, W][(k + r) % 3], -0.48 + k * 0.05, 0.977, Z0 + 0.066 + r * 0.11, -0.44 + k * 0.05, 1.0, Z0 + 0.15 + r * 0.11 - (k % 2) * 0.01, 0.002, 1)
    else:
        BX(G, -0.3, 1.04, Z0 + 0.22, 0.1, 1.06, Z0 + 0.52, 0.006, 2); BX(M_("bport", "#3a2a22", 0.8), -0.28, 1.037, Z0 + 0.24, 0.08, 1.04, Z0 + 0.5, 0, 1)
        SP(M_("bface", "#d8b090", 0.7), -0.1, 1.035, Z0 + 0.4, 0.04, 1, 0.2, 1.2, 24, 12); SP(dk, -0.1, 1.036, Z0 + 0.31, 0.08, 1, 0.2, 0.7, 24, 12)
        CY(P["clock"], 0.45, Z0 + 0.4, 1.04, 1.06, 0.07, None, 48, axis="y"); TO(G, 0.45, 1.04, Z0 + 0.4, 0.072, 0.006, 48, 8, "y")
    # the W wall: the manager's pedestal desk with a banker's lamp, a clerk's desk, a bookcase and the founder's frame
    def manager(big):
        desk_sit(W, dk, 0.4 if big else 0.32, 0.09, 0.32 if big else 0.28, 0.185, W)
        BX(L, 0.12, -0.14 if big else -0.1, Z0 + 0.185, 0.29 if big else 0.25, 0.14 if big else 0.1, Z0 + 0.1865, 0, 1)
        CY(B, 0.27, 0.13 if big else 0.1, Z0 + 0.185, Z0 + 0.19, 0.022, None, 24); CY(B, 0.27, 0.13 if big else 0.1, Z0 + 0.19, Z0 + 0.25, 0.004, None, 10)
        at(0.27, 0.13 if big else 0.1, 0, CY, gl, 0, 0, Z0 + 0.24, Z0 + 0.27, 0.035, 0.03, 32, axis="y") if False else BX(gl, 0.25, 0.085 if big else 0.055, Z0 + 0.245, 0.29, 0.175 if big else 0.145, Z0 + 0.27, 0.012, 3)
        BX(P["ledger"], 0.14, -0.06, Z0 + 0.1865, 0.22, 0.04, Z0 + 0.2, 0.002, 2); BX(pa, 0.145, -0.055, Z0 + 0.2, 0.215, 0.035, Z0 + 0.201, 0, 1)
        CY(dk, 0.25, -0.1, Z0 + 0.1865, Z0 + 0.2, 0.012, None, 16); CY(G, 0.25, -0.1, Z0 + 0.2, Z0 + 0.23, 0.002, None, 6)
        if not big:   # a brass adding machine
            BX(B, 0.16, -0.1, Z0 + 0.1865, 0.25, -0.02, Z0 + 0.23, 0.006, 2)
            for k in range(8): CY(dk, 0.17 + (k % 4) * 0.02, -0.09 + (k // 4) * 0.03, Z0 + 0.23, Z0 + 0.24, 0.005, None, 10)
        chair(L, W, True, "leather" if big else "wood")
    at(-0.8, -0.02, 0, manager, True); at(-0.8, 0.38, 0, manager, False)
    BX(W, -1.06, -0.2, Z0, -1.0, 0.6, Z0 + 0.5, 0.006, 2)
    for r in range(4):
        for k in range(16): BX([P["ledger"], L, W, pa][(k * 3 + r) % 4], -1.0, -0.18 + k * 0.048, Z0 + 0.04 + r * 0.115, -0.985, -0.145 + k * 0.048, Z0 + 0.13 + r * 0.115 - (k % 3) * 0.01, 0.001, 1)
    # the slant ledger desk (standing), a ledger open on it
    def slant():
        for sx in (0.09, 0.25):
            for sy in (-0.13, 0.13): BX(W, sx - 0.008, sy - 0.008, Z0, sx + 0.008, sy + 0.008, Z0 + 0.26, 0.002, 1)
        BX(W, 0.08, -0.15, Z0 + 0.24, 0.27, 0.15, Z0 + 0.26, 0.004, 2, Matrix.Rotation(0.22, 4, "Y")); BX(W, 0.24, -0.15, Z0 + 0.26, 0.27, 0.15, Z0 + 0.3, 0.004, 2)
        for s in (-1, 1): BX(pa, 0.1, s * 0.002, Z0 + 0.262, 0.22, s * 0.1, Z0 + 0.266, 0.001, 1, Matrix.Rotation(0.22, 4, "Y"))
        BX(W, 0.1, -0.13, Z0 + 0.06, 0.24, 0.13, Z0 + 0.07, 0.002, 1)
    at(0.32, 0.03, math.pi / 2, slant)
    # the fireplace on the W wall, a mirror over it, the chesterfield and two wing chairs round a tea table
    BX(mb, -1.06, -0.82, Z0, -0.98, -0.42, Z0 + 0.3, 0.006, 2); BX(dk, -0.99, -0.72, Z0, -0.975, -0.52, Z0 + 0.18, 0.003, 1); BX(fire, -0.985, -0.7, Z0 + 0.02, -0.97, -0.54, Z0 + 0.08, 0.004, 2)
    BX(mb, -1.06, -0.86, Z0 + 0.3, -0.95, -0.38, Z0 + 0.32, 0.004, 2); BX(G, -1.06, -0.78, Z0 + 0.34, -1.04, -0.46, Z0 + 0.55, 0.006, 2); BX(P["glass"], -1.04, -0.76, Z0 + 0.36, -1.038, -0.48, Z0 + 0.53, 0, 1)
    CY(G, -0.99, -0.62, Z0 + 0.32, Z0 + 0.38, 0.02, 0.025, 24)
    def chesterfield():
        BX(L, -0.07, -0.33, Z0 + 0.03, 0.07, 0.33, Z0 + 0.118, 0.02, 3); BX(L, -0.09, -0.35, Z0 + 0.03, -0.055, 0.35, Z0 + 0.24, 0.02, 3)
        for s in (-1, 1): TO(L, 0, s * 0.34, Z0 + 0.15, 0.03, 0.025, 24, 12, "y") if False else CY(L, 0.0, Z0 + 0.15, s * 0.31, s * 0.37, 0.05, None, 32, 0.01, axis="y")
        for k in range(12): SP(dk, -0.074, -0.27 + (k % 6) * 0.11, Z0 + 0.15 + (k // 6) * 0.06, 0.004, 1, 1, 1, 8, 4)
        for sx in (-0.06, 0.06):
            for sy in (-0.32, 0.32): SP(dk, sx, sy, Z0 + 0.015, 0.012, 1, 1, 1.2, 12, 6)
    at(-0.44, -0.9, math.pi / 2, chesterfield)
    for x, y, rz in BANK_SPOTS["rest"][3:]: at(x, y, rz, chair, L, dk, True, "leather")
    BX(W, -0.55, -0.72, Z0 + 0.09, -0.3, -0.62, Z0 + 0.1, 0.006, 2)
    for sx in (-0.53, -0.32):
        for sy in (-0.7, -0.64): CY(W, sx, sy, Z0, Z0 + 0.09, 0.006, None, 10)
    CY(P["mug"], -0.45, -0.67, Z0 + 0.1, Z0 + 0.13, 0.016, 0.012, 20); CY(P["mug"], -0.38, -0.66, Z0 + 0.1, Z0 + 0.11, 0.012, None, 16)
    # two marble columns, a chandelier, a grandfather clock
    for x, y in ((-0.3, 0.36), (0.88, 0.1)):
        CY(mb, x, y, Z0, Z0 + 0.62, 0.035, None, 40, 0.004); CY(mb, x, y, Z0, Z0 + 0.03, 0.05, None, 40, 0.006); CY(G, x, y, Z0 + 0.03, Z0 + 0.04, 0.042, None, 40)
        for k in range(12): at(x, y, k * math.pi / 6, CY, mb, 0.034, 0, Z0 + 0.05, Z0 + 0.6, 0.006, None, 8)
    CY(G, 0.1, -0.1, Z0 + 0.58, Z0 + 0.66, 0.004, None, 10); TO(G, 0.1, -0.1, Z0 + 0.56, 0.12, 0.006, 48, 8); TO(G, 0.1, -0.1, Z0 + 0.6, 0.06, 0.005, 32, 8); SP(G, 0.1, -0.1, Z0 + 0.55, 0.025, 1, 1, 1.4, 20, 10)
    for k in range(8): x, y = pol(k * 45, 0.12); CY(cand, 0.1 + x, -0.1 + y, Z0 + 0.565, Z0 + 0.59, 0.006, None, 10); SP(cand, 0.1 + x, -0.1 + y, Z0 + 0.597, 0.008, 1, 1, 1.4, 10, 6)
    BX(W, 0.92, 0.94, Z0, 1.04, 1.04, Z0 + 0.52, 0.008, 2); CY(P["clock"], Z0 + 0.43, 0.98, 0.91, 0.92, 0.04, None, 40, axis="x"); TO(G, 0.91, 0.98, Z0 + 0.43, 0.042, 0.004, 40, 6, "x"); BX(P["glass"], 0.915, 0.95, Z0 + 0.12, 0.92, 1.01, Z0 + 0.34, 0, 1)
    CY(G, Z0 + 0.2, 0.98, 0.93, 0.935, 0.025, None, 24, axis="x")
    # the request board: a writing stand with a brass bell, a "please ring" card, an amber lamp
    def bellstand():
        CY(W, 0, 0, Z0, Z0 + 0.02, 0.05, None, 32, 0.004); CY(W, 0, 0, Z0 + 0.02, Z0 + 0.25, 0.012, None, 16)
        BX(W, -0.07, -0.14, Z0 + 0.25, 0.07, 0.14, Z0 + 0.27, 0.006, 2, Matrix.Rotation(-0.25, 4, "Y")); BX(mb, -0.06, -0.12, Z0 + 0.27, 0.06, 0.12, Z0 + 0.274, 0, 1, Matrix.Rotation(-0.25, 4, "Y"))
        SP(B, 0.0, 0.07, Z0 + 0.3, 0.025, 1, 1, 0.75, 32, 14); CY(dk, 0.0, 0.07, Z0 + 0.315, Z0 + 0.33, 0.004, None, 8); BX(pa, -0.02, -0.08, Z0 + 0.28, 0.0, -0.02, Z0 + 0.32, 0.001, 1)
        CY(B, 0.0, -0.12, Z0 + 0.27, Z0 + 0.44, 0.004, None, 10); SP(M_("kbell", "#ffb02e", 0.3, 0, "#ffb02e"), 0, -0.12, Z0 + 0.46, 0.018, 1, 1, 1, 24, 12)
    at(ASK_AT[0], ASK_AT[1], ASK_AT[2], bellstand)
    plant(P, 0.95, -0.95, 0.32, "brass", kind=1); plant(P, -0.92, 0.95, 0.32, "brass", kind=1)

# the counting house's five: Victorian bank staff
BANK_PEOPLE = {
    "PO":     dict(skin="#e8b896", hair="#5a3a22", hair_style="short", top="#6a1e2a", top_kind="waistcoat", under="#f4f0e6", pants="#2a2622", acc="#7a5ab0", extra=("eyeshade", "garters"), prop="ledger"),
    "Leader": dict(skin="#d8a27a", hair="#6a6a68", hair_style="short", top="#1a1a1e", top_kind="frock", under="#f4f0e6", pants="#3a3a40", acc="#c8202a", extra=("watch_chain", "beard"), prop="none"),
    "Dev":    dict(skin="#f0c8a8", hair="#2a1a12", hair_style="short", top="#5a5a62", top_kind="waistcoat", under="#eef0f4", pants="#2c2c34", acc="#2f6db0", extra=("bow_tie", "garters", "glasses"), prop="none"),
    "DBA":    dict(skin="#8a5a3c", hair="#120e0c", hair_style="bun", top="#b89ac8", top_kind="shirt", pants="#2a2430", acc="#c8952a", extra=("glasses", "badge"), prop="ledger"),
    "QA":     dict(skin="#f3d1b5", hair="#b0743a", hair_style="short", top="#55575c", top_kind="coat", under="#f4f0e6", pants="#3a3a40", acc="#1f8f6e", hat="#1a1a1e", extra=("monocle", "bowler"), prop="clipboard"),
}

# ---------- the Control tower: an air traffic control cab (real trade, round) ----------
# Six seated console positions round the far half of the glass cab, facing out over the airfield; a centre feature by
# variant (a signal light gun on its tripod, a radar plot table, a glowing airfield map table); weather screens hang
# over the consoles; a curved bench by the near windows (rest); a strip printer and hotline board (the request board).
ATC_DEG = (50, 80, 110, 140, 170, 200)
ATC_SPOTS = {"desks": [[*pol(a, 0.58), math.radians(a), 1] for a in ATC_DEG],
             "rest": [[*pol(a, 0.8), math.radians(a) + math.pi] for a in (245, 260, 275, 290, 305)], "ask": [*pol(335, 0.6), math.radians(335)]}
def plan_atc(P, v):
    pal = [dict(c="#3a4452", s="#2aff8a", hi="#ff7a1a"), dict(c="#2f3a46", s="#3ad1ff", hi="#ffd23a"), dict(c="#22282f", s="#ffb03a", hi="#3ad1ff")][v]
    C = M_(f"ac{v}", pal["c"], 0.4, 0.3); S = M_(f"as{v}", pal["s"], 0.2, 0, pal["s"]); Hh = M_(f"ahi{v}", pal["hi"], 0.4); dk = P["dark"]; mt = P["metal"]
    BX(M_(f"afl{v}", ["#4a525c", "#3e4650", "#2e343b"][v], 0.8), -1.0, -1.0, Z0, 1.0, 1.0, Z0 + 0.001, 0, 1) if False else None
    TO(Hh, 0, 0, Z0 + 0.002, 0.92, 0.008, 96, 4, sz=0.2)
    def console(k):
        BX(C, 0.09, -0.17, Z0 + 0.172, 0.33, 0.17, Z0 + 0.185, 0.004, 2); BX(C, 0.2, -0.17, Z0, 0.33, 0.17, Z0 + 0.172, 0.006, 2)
        BX(C, 0.26, -0.17, Z0 + 0.185, 0.33, 0.17, Z0 + 0.26, 0.006, 2, Matrix.Rotation(-0.35, 4, "Y"))
        for s in (-1, 1):
            BX(dk, 0.24, s * 0.08 - 0.07, Z0 + 0.25, 0.26, s * 0.08 + 0.07, Z0 + 0.36, 0.003, 1, Matrix.Rotation(-0.2, 4, "Y"))
            BX(S if (k + s) % 2 else P["screen"], 0.238, s * 0.08 - 0.064, Z0 + 0.256, 0.24, s * 0.08 + 0.064, Z0 + 0.354, 0, 1, Matrix.Rotation(-0.2, 4, "Y"))
        CY(dk, 0.3, Z0 + 0.0, 0.0, 0.0, 0.0, None) if False else None
        for j in range(12): CY([P["btng"], P["btny"], P["btnr"]][(j + k) % 3], 0.27 + (j // 6) * 0.025, -0.14 + (j % 6) * 0.055, Z0 + 0.2 + (j // 6) * 0.02, Z0 + 0.206 + (j // 6) * 0.02, 0.006, None, 12)
        for j in range(6): BX(M_(f"astrip{j % 3}", ["#f2e8c8", "#c8e8f2", "#f2c8c8"][j % 3], 0.8), 0.13 + (j % 2) * 0.05, -0.15 + (j // 2) * 0.03, Z0 + 0.185, 0.175 + (j % 2) * 0.05, -0.128 + (j // 2) * 0.03, Z0 + 0.188, 0.0005, 1)
        BX(dk, 0.12, 0.08, Z0 + 0.185, 0.18, 0.14, Z0 + 0.2, 0.006, 2); BX(dk, 0.13, 0.09, Z0 + 0.2, 0.17, 0.13, Z0 + 0.21, 0.004, 2)   # a phone
        BX(dk, 0.1, -0.05, Z0 + 0.185, 0.16, 0.05, Z0 + 0.19, 0.002, 1)                                                                     # keyboard
        chair(M_("achair", "#2a3038", 0.6), mt, True, "swivel")
    for i, (x, y, rz, _) in enumerate(ATC_SPOTS["desks"]): at(x, y, rz, console, i)
    for a in ATC_DEG[::2]:   # weather and traffic screens hang over the consoles
        x, y = pol(a + 15, 0.78); CY(mt, x, y, Z0 + 0.6, Z0 + 0.68, 0.004, None, 8)
        at(x, y, math.radians(a + 15) + math.pi, BX, dk, -0.012, -0.11, Z0 + 0.5, 0.012, 0.11, Z0 + 0.6, 0.004, 2); at(x, y, math.radians(a + 15) + math.pi, BX, S, 0.012, -0.1, Z0 + 0.51, 0.014, 0.1, Z0 + 0.59, 0, 1)
    # the centre by variant
    if v == 0:   # a signal light gun on its tripod, binoculars on a stand
        for k in range(3): at(0.1, 0.12, k * 2.094, BX, mt, -0.004, -0.004, Z0, 0.004, 0.004, Z0 + 0.27, 0.002, 1, Matrix.Rotation(0.25, 4, "X"))
        CY(dk, Z0 + 0.3, 0.12, 0.04, 0.18, 0.03, 0.04, 32, 0.004, axis="x"); CY(M_("alamp", "#ff3a2a", 0.2, 0, "#ff3a2a"), Z0 + 0.3, 0.12, 0.18, 0.185, 0.038, None, 32, axis="x")
        CY(mt, -0.15, -0.1, Z0, Z0 + 0.28, 0.008, None, 12); CY(dk, Z0 + 0.3, -0.1, -0.2, -0.1, 0.018, None, 20, axis="x") if False else (CY(dk, -0.15, Z0 + 0.3, -0.13, -0.07, 0.016, None, 20, axis="y"), CY(dk, -0.15, Z0 + 0.3, -0.13 - 0.0, -0.07, 0.016, None, 20, axis="y"))
    elif v == 1:  # a round radar plot table
        CY(C, 0, 0, Z0, Z0 + 0.17, 0.17, 0.15, 64, 0.01); CY(S, 0, 0, Z0 + 0.17, Z0 + 0.175, 0.15, None, 64)
        for r_ in (0.05, 0.1): TO(P["btng"], 0, 0, Z0 + 0.177, r_, 0.002, 48, 6)
        BX(P["btng"], 0, -0.002, Z0 + 0.176, 0.14, 0.002, Z0 + 0.179, 0, 1, RZ(0.6))
        for k in range(5): SP(Hh, 0.1 * math.cos(k * 1.3), 0.1 * math.sin(k * 1.7), Z0 + 0.18, 0.006, 1, 1, 1, 10, 6)
    else:          # a glowing airfield map table
        BX(C, -0.25, -0.15, Z0, 0.25, 0.15, Z0 + 0.17, 0.01, 2); BX(S, -0.23, -0.13, Z0 + 0.17, 0.23, 0.13, Z0 + 0.174, 0.002, 1)
        for k in range(2): at(0, 0, 0.25 - 0.5 * k, BX, dk, -0.2, -0.012, Z0 + 0.174, 0.2, 0.012, Z0 + 0.177, 0, 1)
        for k in range(4): SP(Hh, -0.15 + k * 0.1, 0.06 * (-1) ** k, Z0 + 0.18, 0.008, 1, 1, 1, 10, 6)
    # the curved bench by the near windows, a coffee cart
    for a in (245, 260, 275, 290, 305):
        x, y = pol(a, 0.8); at(x, y, math.radians(a) + math.pi, BX, M_(f"abench{v}", pal["hi"], 0.6), -0.06, -0.075, Z0 + 0.09, 0.06, 0.075, Z0 + 0.118, 0.012, 3)
        at(x, y, math.radians(a) + math.pi, BX, M_(f"abench{v}", pal["hi"], 0.6), -0.09, -0.075, Z0 + 0.118, -0.065, 0.075, Z0 + 0.25, 0.01, 3)
        at(x, y, math.radians(a) + math.pi, BX, mt, -0.03, -0.01, Z0, 0.03, 0.01, Z0 + 0.09, 0.003, 1)
    def cart():
        BX(mt, -0.06, -0.08, Z0 + 0.03, 0.06, 0.08, Z0 + 0.18, 0.006, 2); BX(dk, -0.04, -0.03, Z0 + 0.18, 0.03, 0.03, Z0 + 0.28, 0.008, 2); BX(S, 0.03, -0.015, Z0 + 0.24, 0.032, 0.015, Z0 + 0.26, 0, 1)
        for k in range(3): CY(P["mug"], -0.03 + k * 0.025, 0.055, Z0 + 0.18, Z0 + 0.2, 0.008, None, 14, 0.001)
        for sx in (-0.05, 0.05):
            for sy in (-0.07, 0.07): SP(dk, sx, sy, Z0 + 0.015, 0.014, 1, 1, 1, 12, 6)
    at(*pol(225, 0.82), math.radians(225) + math.pi, cart)
    # the request board: a strip printer on a stand, the hotline phone, a red light on top
    def hotline():
        ask_stand(dk, mt, M_("aboard", "#1a1f24", 0.5), M_("ared", "#ff3a2a", 0.3, 0, "#ff3a2a"))
        for k in range(6): BX(M_(f"astrip{k % 3}", ["#f2e8c8", "#c8e8f2", "#f2c8c8"][k % 3], 0.8), 0.011, -0.12 + (k % 2) * 0.13, Z0 + 0.38 - (k // 2) * 0.05, 0.013, -0.01 + (k % 2) * 0.13, Z0 + 0.4 - (k // 2) * 0.05, 0, 1)
        BX(M_("ahot", "#c8201a", 0.3), 0.01, 0.06, Z0 + 0.22, 0.05, 0.12, Z0 + 0.25, 0.006, 2)
    xa, ya = pol(335, 0.84); at(xa, ya, math.radians(335) + math.pi, hotline)
    plant(P, *pol(15, 0.85), 0.3, kind=1)

ATC_PEOPLE = {
    "PO":     dict(skin="#e8b896", hair="#3a2418", hair_style="bob", top="#bcd4ec", top_kind="shirt", pants="#22304a", acc="#7a5ab0", extra=("epaulettes", "lanyard"), prop="tablet"),
    "Leader": dict(skin="#c68a62", hair="#1b1410", hair_style="short", top="#1f2a44", top_kind="blazer", pants="#22304a", acc="#d2452a", extra=("tie", "headset"), prop="none"),
    "Dev":    dict(skin="#f0c8a8", hair="#6a4428", hair_style="short", top="#f4f4f2", top_kind="shirt", pants="#22304a", acc="#2f6db0", extra=("epaulettes", "headset", "tie"), prop="none"),
    "DBA":    dict(skin="#8a5a3c", hair="#120e0c", hair_style="bun", top="#c8952a", top_kind="cardigan", pants="#4a3a2c", acc="#c0392b", extra=("glasses",), prop="mug"),
    "QA":     dict(skin="#f3d1b5", hair="#b0743a", hair_style="ponytail", top="#3a4452", top_kind="shirt", pants="#2a3038", acc="#1f8f6e", extra=("hivis", "headset"), prop="radio"),
}

# ---------- the Robot lab: a mecha hangar (genre, round) ----------
# A kneeling mecha in its yellow gantry on the far side; a holo table in the middle (4 standing round it); two
# workbenches by the walls; lockers between them; the pilots' curved ready bench by the near windows (rest); a holo
# comm pillar in the near corner (the request board). Hazard rings on the floor, a crane hook over the mecha.
HANGAR_SPOTS = {"desks": [[-0.06, -0.02, 0.0], [0.22, 0.26, -math.pi / 2], [0.5, -0.02, math.pi], [0.22, -0.3, math.pi / 2], [*pol(35, 0.6), math.radians(35)], [*pol(215, 0.6), math.radians(215)]],
                "rest": [[*pol(a, 0.8), math.radians(a) + math.pi] for a in (245, 260, 275, 290, 305)], "ask": [*pol(335, 0.6), math.radians(335)]}
def plan_hangar(P, v):
    pal = [dict(m="#eef2f6", m2="#2f6db0", glow="#6fd6ff", y="#f2c230"), dict(m="#e86a2a", m2="#2a2e33", glow="#ff9a4a", y="#f2c230"), dict(m="#5a4aa8", m2="#e8e8f0", glow="#5affc8", y="#e8e8f0")][v]
    A = M_(f"hm{v}", pal["m"], 0.25, 0.2); A2 = M_(f"hm2{v}", pal["m2"], 0.3, 0.3); H = M_(f"hh{v}", pal["glow"], 0.1, 0, pal["glow"]); Y = M_(f"hy{v}", pal["y"], 0.4, 0.3)
    dk = P["dark"]; mt = P["metal"]; vis = M_("hvis", "#0b0f18", 0.05, 0.5)
    TO(Y, 0, 0, Z0 + 0.002, 0.95, 0.01, 96, 4, sz=0.2); TO(Y, -0.48, 0.48, Z0 + 0.002, 0.36, 0.008, 72, 4, sz=0.2)
    for k in range(16): at(-0.48, 0.48, k * math.pi / 8, BX, dk, 0.33, -0.015, Z0 + 0.001, 0.39, 0.015, Z0 + 0.003, 0, 1)
    # the mecha, kneeling (faces +x before it is turned to the room): legs, hips, torso, shoulders, arms, head
    def mecha():
        for s in (-1, 1):
            y = s * 0.09
            if s > 0:   # the knee down: thigh forward, shin flat on the floor
                BX(A, -0.08, y - 0.04, Z0 + 0.0, 0.16, y + 0.04, Z0 + 0.07, 0.015, 3); BX(A2, 0.12, y - 0.045, Z0, 0.2, y + 0.045, Z0 + 0.09, 0.02, 3)
                at(0.08, y, 0, BX, A, -0.035, -0.045, Z0 + 0.07, 0.035, 0.045, Z0 + 0.2, 0.015, 3, Matrix.Rotation(0.6, 4, "Y"))
            else:       # the other foot planted, knee up
                BX(A2, 0.04, y - 0.05, Z0, 0.2, y + 0.05, Z0 + 0.05, 0.015, 3); BX(A, 0.08, y - 0.04, Z0 + 0.05, 0.16, y + 0.04, Z0 + 0.2, 0.015, 3)
                SP(A2, 0.12, y, Z0 + 0.21, 0.045, 1, 1, 1, 32, 16); at(0.04, y, 0, BX, A, -0.04, -0.045, Z0 + 0.15, 0.08, 0.045, Z0 + 0.22, 0.015, 3, Matrix.Rotation(-0.2, 4, "Y"))
        BX(A2, -0.07, -0.12, Z0 + 0.17, 0.07, 0.12, Z0 + 0.24, 0.02, 3)                                    # hips
        BX(A, -0.08, -0.1, Z0 + 0.24, 0.07, 0.1, Z0 + 0.34, 0.02, 3); BX(A, -0.09, -0.13, Z0 + 0.32, 0.1, 0.13, Z0 + 0.43, 0.025, 4)   # waist, chest
        BX(H, 0.1, -0.04, Z0 + 0.37, 0.104, 0.04, Z0 + 0.41, 0.004, 1)                                       # chest core
        for s in (-1, 1):
            BX(A2, 0.06, s * 0.07 - 0.03, Z0 + 0.34, 0.11, s * 0.07 + 0.03, Z0 + 0.42, 0.01, 2)               # vents
            SP(A, -0.01, s * 0.17, Z0 + 0.42, 0.065, 1.1, 0.9, 0.8, 40, 20); BX(A2, -0.05, s * 0.17 - 0.06, Z0 + 0.45, 0.06, s * 0.17 + 0.06, Z0 + 0.47, 0.01, 2)   # shoulders
            BX(A, -0.03, s * 0.19 - 0.035, Z0 + 0.25, 0.04, s * 0.19 + 0.035, Z0 + 0.4, 0.015, 3)             # upper arm
            BX(A2, 0.0, s * 0.19 - 0.04, Z0 + 0.2, 0.2, s * 0.19 + 0.04, Z0 + 0.27, 0.015, 3)                  # forearm resting forward
            SP(dk, 0.21, s * 0.19, Z0 + 0.23, 0.035, 1, 1, 1, 24, 12)
        CY(A2, 0.3, -0.19, Z0 + 0.2, Z0 + 0.25, 0.02, None, 24) if False else CY(dk, Z0 + 0.235, -0.19, 0.2, 0.42, 0.018, None, 24, axis="x")   # a rifle barrel on the right arm
        CY(dk, 0, 0, Z0 + 0.43, Z0 + 0.46, 0.025, None, 24); BX(A, -0.04, -0.045, Z0 + 0.46, 0.05, 0.045, Z0 + 0.53, 0.02, 3)   # head
        BX(vis, 0.045, -0.035, Z0 + 0.485, 0.054, 0.035, Z0 + 0.51, 0.004, 2); BX(H, 0.054, -0.025, Z0 + 0.492, 0.056, 0.025, Z0 + 0.5, 0, 1)
        for s in (-1, 1): at(0.0, s * 0.03, 0, BX, A2, -0.004, -0.003, Z0 + 0.53, 0.004, 0.003, Z0 + 0.58, 0.002, 1, Matrix.Rotation(s * 0.4 - 0.3, 4, "Y") @ RX(s * 0.3))   # antenna horns
        BX(A2, -0.14, -0.09, Z0 + 0.3, -0.08, 0.09, Z0 + 0.44, 0.015, 3)                                     # back pack
        for s in (-1, 1): CY(dk, -0.14, s * 0.05, Z0 + 0.28, Z0 + 0.32, 0.02, 0.026, 24)                  # thrusters
    at(-0.48, 0.48, -math.pi / 4, mecha)
    # the gantry either side, a catwalk behind, a crane hook from the ceiling
    def gantry():
        for s in (-1, 1):
            for x in (-0.22, 0.16): BX(Y, x - 0.012, s * 0.3 - 0.012, Z0, x + 0.012, s * 0.3 + 0.012, Z0 + 0.58, 0.003, 1)
            for z in (0.15, 0.3, 0.45): BX(Y, -0.22, s * 0.3 - 0.006, Z0 + z, 0.16, s * 0.3 + 0.006, Z0 + z + 0.012, 0.002, 1)
            for k in range(3): at(-0.03, s * 0.3, 0, BX, Y, -0.19, -0.004, Z0 + 0.15 * k + 0.07, 0.19, 0.004, Z0 + 0.15 * k + 0.08, 0.001, 1, Matrix.Rotation(0.65 * (-1) ** k, 4, "Y"))
        BX(Y, -0.25, -0.3, Z0 + 0.45, -0.18, 0.3, Z0 + 0.462, 0.003, 1)
        for k in range(8): BX(dk, -0.25, -0.28 + k * 0.08, Z0 + 0.462, -0.18, -0.25 + k * 0.08, Z0 + 0.464, 0, 1)
    at(-0.48, 0.48, -math.pi / 4, gantry)
    CY(mt, 0.0, 0.0, Z0 + 0.6, Z0 + 0.66, 0.003, None, 6) if False else None
    for k in range(6): TO(mt, -0.3, 0.3, Z0 + 0.6 - k * 0.013, 0.006, 0.0018, 12, 6, "x" if k % 2 else "y")
    TO(Y, -0.3, 0.3, Z0 + 0.51, 0.018, 0.005, 20, 8, "y")
    # the holo table: a round base, a glowing disc, a wireframe mecha turning in the air over it
    CY(A2, 0.22, -0.02, Z0, Z0 + 0.25, 0.15, 0.13, 64, 0.01); CY(H, 0.22, -0.02, Z0 + 0.25, Z0 + 0.255, 0.13, None, 64); TO(A, 0.22, -0.02, Z0 + 0.255, 0.14, 0.008, 64, 8)
    for k in range(3): TO(H, 0.22, -0.02, Z0 + 0.3 + k * 0.045, 0.05 - k * 0.01, 0.0015, 40, 4)
    SP(H, 0.22, -0.02, Z0 + 0.42, 0.018, 1, 1, 1.2, 20, 10); CY(H, 0.22, -0.02, Z0 + 0.255, Z0 + 0.42, 0.002, None, 8)
    # two workbenches: a pegboard, a vice, a mecha hand under repair, a screen
    def bench():
        desk_stand(M_("hbench", "#5a6068", 0.4, 0.5), dk, 0.36, 0.08, 0.27, 0.27)
        BX(dk, 0.27, -0.18, Z0 + 0.27, 0.29, 0.18, Z0 + 0.5, 0.004, 2)
        for i in range(8):
            for j in range(4): CY(mt, 0.268, -0.16 + i * 0.045, Z0 + 0.3 + j * 0.05, Z0 + 0.3 + j * 0.05, 0.0, None) if False else None
        for k in range(5): BX(mt, 0.262, -0.15 + k * 0.07, Z0 + 0.34 + (k % 2) * 0.06, 0.268, -0.14 + k * 0.07, Z0 + 0.42 + (k % 2) * 0.06, 0.001, 1)
        BX(A, 0.12, -0.06, Z0 + 0.27, 0.22, 0.04, Z0 + 0.3, 0.01, 2)
        for k in range(4): at(0.2, -0.045 + k * 0.025, 0, BX, A2, 0.0, -0.008, Z0 + 0.3, 0.05, 0.008, Z0 + 0.315, 0.004, 2, Matrix.Rotation(-0.3 - 0.1 * k, 4, "Y"))
        BX(mt, 0.1, 0.1, Z0 + 0.27, 0.16, 0.16, Z0 + 0.3, 0.004, 2); BX(dk, 0.2, 0.08, Z0 + 0.27, 0.26, 0.16, Z0 + 0.36, 0.003, 1); BX(H, 0.198, 0.09, Z0 + 0.29, 0.2, 0.15, Z0 + 0.35, 0, 1)
    for x, y, rz in HANGAR_SPOTS["desks"][4:]: at(x, y, rz, bench)
    # lockers between the bench and the mecha, the pilots' ready bench with helmets on hooks
    for k, a in enumerate((70, 82, 94)):
        x, y = pol(a, 0.9); at(x, y, math.radians(a) + math.pi, BX, A2, -0.05, -0.055, Z0, 0.05, 0.055, Z0 + 0.5, 0.006, 2)
        at(x, y, math.radians(a) + math.pi, BX, dk, 0.05, -0.04, Z0 + 0.38, 0.052, -0.01, Z0 + 0.42, 0.001, 1); at(x, y, math.radians(a) + math.pi, BX, A, 0.05, 0.02, Z0 + 0.1, 0.052, 0.035, Z0 + 0.3, 0.001, 1)
    for a in (245, 260, 275, 290, 305):
        x, y = pol(a, 0.8); at(x, y, math.radians(a) + math.pi, BX, A, -0.06, -0.075, Z0 + 0.09, 0.06, 0.075, Z0 + 0.118, 0.012, 3)
        at(x, y, math.radians(a) + math.pi, BX, A2, -0.09, -0.075, Z0 + 0.118, -0.065, 0.075, Z0 + 0.25, 0.01, 3); at(x, y, math.radians(a) + math.pi, BX, mt, -0.03, -0.01, Z0, 0.03, 0.01, Z0 + 0.09, 0.003, 1)
    for a in (252, 282): x, y = pol(a, 0.93); SP(A, x, y, Z0 + 0.32, 0.035, 1, 1, 1.05, 32, 16); SP(vis, x * 0.97, y * 0.97, Z0 + 0.325, 0.028, 1, 1, 0.6, 24, 12)
    # the request board: a holo comm pillar
    def pillar():
        CY(A2, 0, 0, Z0, Z0 + 0.03, 0.07, None, 48, 0.006); CY(A, 0, 0, Z0 + 0.03, Z0 + 0.36, 0.03, 0.025, 32, 0.004)
        BX(dk, -0.008, -0.12, Z0 + 0.22, 0.008, 0.12, Z0 + 0.4, 0.004, 2); BX(H, 0.008, -0.11, Z0 + 0.23, 0.01, 0.11, Z0 + 0.39, 0, 1)
        SP(M_("kbell", "#ffb02e", 0.3, 0, "#ffb02e"), 0, 0, Z0 + 0.44, 0.018, 1, 1, 1, 24, 12); TO(H, 0, 0, Z0 + 0.44, 0.03, 0.002, 32, 4)
    xa, ya = pol(335, 0.84); at(xa, ya, math.radians(335) + math.pi, pillar)
    # a tool cart and a spare mecha arm on its stand
    def tcart():
        BX(M_("hcart", "#c8331e", 0.4), -0.07, -0.05, Z0 + 0.03, 0.07, 0.05, Z0 + 0.2, 0.008, 2)
        for k in range(4): BX(dk, 0.07, -0.04, Z0 + 0.05 + k * 0.035, 0.072, 0.04, Z0 + 0.07 + k * 0.035, 0.001, 1)
        for sx in (-0.06, 0.06):
            for sy in (-0.04, 0.04): SP(dk, sx, sy, Z0 + 0.015, 0.013, 1, 1, 1, 12, 6)
    at(*pol(180, 0.82), 0, tcart)
    x, y = pol(10, 0.82); CY(mt, x, y, Z0, Z0 + 0.03, 0.06, None, 32, 0.004); CY(mt, x, y, Z0 + 0.03, Z0 + 0.2, 0.01, None, 12); at(x, y, 0.8, BX, A, -0.03, -0.12, Z0 + 0.2, 0.03, 0.12, Z0 + 0.26, 0.015, 3); at(x, y, 0.8, SP, dk, 0, 0.13, Z0 + 0.23, 0.03, 1, 1, 1, 20, 10)

HANGAR_PEOPLE = {
    "PO":     dict(skin="#e8b896", hair="#3a2418", hair_style="bob", top="#6c4bb0", top_kind="plugsuit", pants="#6c4bb0", acc="#f4f4f8", extra=(), prop="helmet", shoes="#f4f4f8", boots=True),
    "Leader": dict(skin="#c68a62", hair="#1b1410", hair_style="short", top="#1f2a44", top_kind="coat", under="#f4f4f2", pants="#1f2a44", acc="#d2452a", hat="#f4f4f2", extra=("peaked_cap", "epaulettes"), prop="tablet", boots=True),
    "Dev":    dict(skin="#f0c8a8", hair="#6a4428", hair_style="cap", top="#2f6db0", top_kind="jumpsuit", pants="#2f6db0", acc="#1f2a38", extra=("tool_belt", "rolled"), prop="wrench", boots=True),
    "DBA":    dict(skin="#8a5a3c", hair="#120e0c", hair_style="short", top="#e8862a", top_kind="jumpsuit", pants="#e8862a", acc="#c8952a", leather="#3a2a1a", extra=("goggles",), prop="tablet", boots=True),
    "QA":     dict(skin="#f3d1b5", hair="#b0743a", hair_style="ponytail", top="#1f8f6e", top_kind="plugsuit", pants="#1f8f6e", acc="#1a1a1e", extra=(), prop="helmet", shoes="#1a1a1e", boots=True),
}

# ---------- the Temple hall: a tu tien sect hall (genre) ----------
# The ancestor altar on a stone dais at the W wall (tablet shrine, bronze ding incense burner, candle stands, the sect
# banner); six scripture desks in two rows facing the altar (seated); scroll shelves on the N wall; a pill furnace in the
# N-E corner; a stone tea table with drum stools by a bonsai in the near-left corner (rest); a bronze bell on a wooden
# frame in the near corner (the request board). Red lacquer pillars, hanging lanterns, a spirit array with a flying sword.
SECT_SPOTS = {"desks": [[x, y, math.pi, 1] for x in (-0.22, 0.33) for y in (-0.3, 0.12, 0.54)],
              "rest": ring_seats(-0.66, -0.7, 0.24, (90, 30, 150, 330, 270)), "ask": ASK_SPOT}
def plan_sect(P, v):
    pal = [dict(r="#a52a1e", g="#d8a93a", silk="#8e2a22", jade="#4fae8a", glow="#ff9a3a"), dict(r="#2a6a5a", g="#c8d8c0", silk="#1e4a40", jade="#8ae0c8", glow="#7affd0"),
           dict(r="#4a2a6a", g="#d8a93a", silk="#2a1a3a", jade="#b08ae0", glow="#c08aff")][v]
    R = M_(f"sr{v}", pal["r"], 0.3); Gd = M_(f"sg{v}", pal["g"], 0.3, 0.9); S = M_(f"ss{v}", pal["silk"], 0.8); J = M_(f"sj{v}", pal["jade"], 0.15); Gl = M_(f"sgl{v}", pal["glow"], 0.2, 0, pal["glow"])
    wd = P["wood"]; br = P["bronze"]; pa = P["paper"]; ink = P["ink"]; st = M_("sstone", "#8a8178", 0.9); dk = P["dark"]; fire = M_("sfire", "#ff7a2a", 0.4, 0, "#ff6a1a")
    for i in range(8):
        for j in range(8): BX(M_("sflag%d" % ((i + j) % 2), ["#9a9288", "#8a8278"][(i + j) % 2], 0.9), -1.06 + i * 0.265, -1.06 + j * 0.265, Z0, -0.8 + i * 0.265, -0.8 + j * 0.265, Z0 + 0.002, 0.002, 1)
    # the altar: a stone dais, the ancestor tablet shrine, the incense ding, candle stands, the sect banner
    BX(st, -1.06, -0.3, Z0, -0.76, 0.55, Z0 + 0.04, 0.008, 2); BX(st, -0.78, -0.25, Z0, -0.72, 0.5, Z0 + 0.02, 0.006, 2)
    BX(R, -1.05, 0.02, Z0 + 0.04, -0.95, 0.22, Z0 + 0.36, 0.006, 2); BX(Gd, -0.951, 0.05, Z0 + 0.1, -0.948, 0.19, Z0 + 0.32, 0, 1)
    BX(dk, -1.07, -0.02, Z0 + 0.36, -0.93, 0.26, Z0 + 0.38, 0.006, 2); at(-1.0, 0.12, 0, BX, dk, -0.08, -0.16, Z0 + 0.38, 0.08, 0.16, Z0 + 0.4, 0.008, 2, RX(0)); CY(Gd, -1.0, 0.12, Z0 + 0.4, Z0 + 0.43, 0.012, 0.004, 16)
    SP(br, -0.86, 0.12, Z0 + 0.12, 0.06, 1, 1, 0.75, 40, 20); TO(br, -0.86, 0.12, Z0 + 0.155, 0.058, 0.006, 40, 8)
    for k in range(3): x, y = pol(k * 120, 0.045); CY(br, -0.86 + x, 0.12 + y, Z0 + 0.04, Z0 + 0.1, 0.007, 0.005, 12)
    for s in (-1, 1): TO(br, -0.86, 0.12 + s * 0.055, Z0 + 0.18, 0.018, 0.004, 20, 6, "x")
    for k in range(3): CY(M_("sinc", "#7a3a22", 0.8), -0.86 + (k - 1) * 0.015, 0.12, Z0 + 0.15, Z0 + 0.26, 0.0015, None, 6); SP(fire, -0.86 + (k - 1) * 0.015, 0.12, Z0 + 0.262, 0.003, 1, 1, 1, 8, 4)
    for y in (-0.2, 0.44): CY(br, -0.88, y, Z0 + 0.04, Z0 + 0.3, 0.008, None, 12); CY(br, -0.88, y, Z0 + 0.3, Z0 + 0.31, 0.03, None, 20); CY(M_("scandle", "#f2ead8", 0.5), -0.88, y, Z0 + 0.31, Z0 + 0.35, 0.01, None, 14); SP(Gl, -0.88, y, Z0 + 0.36, 0.008, 1, 1, 1.6, 10, 6)
    BX(S, -1.06, -0.15, Z0 + 0.38, -1.05, 0.39, Z0 + 0.6, 0.002, 1); TO(Gd, -1.048, 0.12, Z0 + 0.5, 0.06, 0.008, 48, 8, "x"); SP(Gd, -1.048, 0.12, Z0 + 0.5, 0.025, 0.3, 1, 1, 20, 10)
    for y in (-0.15, 0.39): CY(Gd, Z0 + 0.6, y, -1.06, -1.0, 0.008, None, 12, axis="x")
    # red lacquer pillars on the dais corners
    for x, y in ((-0.84, -0.32), (-0.84, 0.6)):
        CY(st, x, y, Z0, Z0 + 0.03, 0.055, None, 40, 0.006); CY(R, x, y, Z0 + 0.03, Z0 + 0.62, 0.035, None, 40, 0.004)
        for z in (0.1, 0.5): TO(Gd, x, y, Z0 + z, 0.036, 0.005, 40, 8)
    # scripture desks in two rows facing the altar: brush, ink stone, talisman paper, an oil lamp
    def scripture():
        desk_sit(M_(f"sdesk{v}", ["#5a2018", "#2b1d14", "#3a1a2a"][v], 0.35), P["leg"], 0.32, 0.09, 0.28, 0.185)
        for s in (-1, 1): at(0.28, s * 0.16, 0, BX, P["leg"], -0.19, -0.004, Z0 + 0.185, 0.0, 0.004, Z0 + 0.195, 0.003, 2) if False else None
        BX(pa, 0.12, -0.08, Z0 + 0.185, 0.22, 0.04, Z0 + 0.187, 0, 1); BX(M_("stalis", "#f2d040", 0.7), 0.13, 0.06, Z0 + 0.185, 0.17, 0.13, Z0 + 0.187, 0, 1); BX(R, 0.145, 0.08, Z0 + 0.187, 0.155, 0.11, Z0 + 0.188, 0, 1)
        BX(ink, 0.22, 0.06, Z0 + 0.185, 0.27, 0.12, Z0 + 0.195, 0.004, 2); CY(wd, 0.2, -0.12, Z0 + 0.185, Z0 + 0.25, 0.015, None, 16)
        for k in range(3): CY(wd, 0.195 + k * 0.006, -0.12, Z0 + 0.25, Z0 + 0.3, 0.0015, None, 6)
        CY(br, 0.25, -0.12, Z0 + 0.185, Z0 + 0.2, 0.012, 0.016, 16); SP(Gl, 0.25, -0.12, Z0 + 0.212, 0.006, 1, 1, 1.6, 10, 6)
        chair(wd, P["leg"])
    for x, y, rz, _ in SECT_SPOTS["desks"]: at(x, y, rz, scripture)
    # scroll shelves on the N wall, jade pieces
    BX(wd, -0.5, 0.98, Z0, 0.45, 1.06, Z0 + 0.48, 0.006, 2)
    for r in range(4):
        BX(dk, -0.49, 0.975, Z0 + 0.05 + r * 0.11, 0.44, 0.98, Z0 + 0.055 + r * 0.11, 0.001, 1)
        for k in range(9):
            if (k + r) % 4 == 3: SP(J, -0.44 + k * 0.105, 0.99, Z0 + 0.08 + r * 0.11, 0.022, 1, 1, 1.2, 20, 10); continue
            for j in range(3): CY(pa if j % 2 else M_("sscr2", "#e8d8b0", 0.8), -0.46 + k * 0.105, Z0 + 0.07 + r * 0.11 + j * 0.022, 0.982, 1.05, 0.01, None, 14, axis="y")
    # the N-E corner by variant: a pill furnace, a sword rack, a rock with a pond
    if v == 0:
        cx, cy = 0.78, 0.78
        for k in range(3): x, y = pol(k * 120 + 30, 0.09); CY(br, cx + x, cy + y, Z0, Z0 + 0.08, 0.016, 0.012, 16)
        CY(br, cx, cy, Z0 + 0.06, Z0 + 0.3, 0.13, 0.12, 48, 0.012); SP(br, cx, cy, Z0 + 0.3, 0.12, 1, 1, 0.45, 48, 16); SP(Gd, cx, cy, Z0 + 0.36, 0.02, 1, 1, 1.4, 20, 10)
        for s in (-1, 1): TO(br, cx + s * 0.13, cy, Z0 + 0.26, 0.025, 0.006, 20, 6, "y")
        CY(fire, cx, cy, Z0 + 0.03, Z0 + 0.06, 0.08, 0.05, 32); BX(fire, cx - 0.12, cy - 0.03, Z0 + 0.12, cx - 0.115, cy + 0.03, Z0 + 0.18, 0.002, 1, RZ(0.8))
        for k in range(4): x, y = pol(k * 90 + 45, 0.124); SP(Gd, cx + x, cy + y, Z0 + 0.2, 0.012, 1, 1, 1, 12, 6)
    elif v == 1:
        BX(wd, 0.6, 0.94, Z0, 1.0, 1.04, Z0 + 0.04, 0.006, 2); BX(wd, 0.6, 1.0, Z0 + 0.32, 1.0, 1.04, Z0 + 0.35, 0.004, 2)
        for s in (0.62, 0.98): BX(wd, s - 0.012, 0.99, Z0, s + 0.012, 1.04, Z0 + 0.4, 0.004, 2)
        for k in range(6): x = 0.66 + k * 0.06; BX(P["metal"], x - 0.004, 0.975, Z0 + 0.05, x + 0.004, 0.98, Z0 + 0.3, 0.001, 1); BX(Gd, x - 0.012, 0.97, Z0 + 0.29, x + 0.012, 0.985, Z0 + 0.3, 0.002, 1); CY(R, x, 0.977, Z0 + 0.3, Z0 + 0.36, 0.006, None, 10)
    else:
        CY(M_(f"spond{v}", "#2a4a6a", 0.05, 0, "#1a2a4a"), 0.75, 0.75, Z0, Z0 + 0.008, 0.22, None, 48, smooth=False); TO(st, 0.75, 0.75, Z0 + 0.01, 0.22, 0.02, 48, 8)
        SP(st, 0.86, 0.86, Z0 + 0.15, 0.1, 1, 0.9, 1.8, 32, 16); SP(st, 0.72, 0.9, Z0 + 0.06, 0.06, 1.2, 1, 1, 24, 12)
        for k in range(3): SP(M_(f"skoi{k}", ["#ff6a2a", "#f4f4f4", "#ffb030"][k], 0.3), 0.66 + k * 0.07, 0.7 - k * 0.03, Z0 + 0.01, 0.016, 1.8, 0.8, 0.4, 16, 8)
    # the spirit array on the floor with a flying sword over it (both pass under a worker: flat, or high)
    TO(Gl, 0.6, -0.15, Z0 + 0.003, 0.2, 0.004, 64, 4, sz=0.3); TO(Gl, 0.6, -0.15, Z0 + 0.003, 0.13, 0.003, 48, 4, sz=0.3)
    for k in range(8): at(0.6, -0.15, k * math.pi / 4, BX, Gl, 0.14, -0.012, Z0 + 0.002, 0.19, 0.012, Z0 + 0.004, 0, 1)
    at(0.6, -0.15, 0.6, BX, P["metal"], -0.14, -0.006, Z0 + 0.5, 0.1, 0.006, Z0 + 0.504, 0.002, 1); at(0.6, -0.15, 0.6, BX, Gd, 0.1, -0.018, Z0 + 0.497, 0.11, 0.018, Z0 + 0.507, 0.002, 1); at(0.6, -0.15, 0.6, BX, R, 0.11, -0.005, Z0 + 0.498, 0.16, 0.005, Z0 + 0.506, 0.002, 1)
    # hanging lanterns
    for x, y in ((-0.5, -0.1), (0.05, 0.35), (0.05, -0.45), (0.6, 0.45)):
        CY(dk, x, y, Z0 + 0.6, Z0 + 0.66, 0.002, None, 6); SP(M_(f"slant{v}", pal["r"], 0.6, 0, pal["glow"]), x, y, Z0 + 0.56, 0.035, 1, 1, 1.25, 28, 14); CY(Gd, x, y, Z0 + 0.595, Z0 + 0.605, 0.018, None, 16); CY(Gd, x, y, Z0 + 0.515, Z0 + 0.525, 0.018, None, 16)
    # the rest corner: a stone tea table, drum stools, a tea set, a bonsai pine, rocks
    CY(st, -0.66, -0.7, Z0, Z0 + 0.17, 0.1, 0.08, 40, 0.012); CY(st, -0.66, -0.7, Z0 + 0.17, Z0 + 0.185, 0.11, None, 40, 0.006)
    SP(M_("steapot", "#7a3a22", 0.4), -0.66, -0.7, Z0 + 0.205, 0.025, 1, 1, 0.8, 24, 12); CY(M_("steapot", "#7a3a22", 0.4), -0.64, -0.7, Z0 + 0.2, Z0 + 0.22, 0.003, None, 8)
    for k in range(4): x, y = pol(k * 90 + 20, 0.06); CY(M_("scup", "#e8e4dc", 0.2), -0.66 + x, -0.7 + y, Z0 + 0.185, Z0 + 0.2, 0.01, 0.008, 16)
    for x, y, rz in SECT_SPOTS["rest"]: at(x, y, rz, chair, st, Gd, False, "drum")
    BX(M_("sbpot", "#3a5a6a", 0.3), -1.0, -1.0, Z0, -0.86, -0.9, Z0 + 0.05, 0.008, 2); CY(P["trunk"], -0.93, -0.95, Z0 + 0.05, Z0 + 0.16, 0.01, 0.006, 12)
    for k in range(4): SP(P["leaf"], -0.93 + 0.05 * math.cos(k * 1.6), -0.95 + 0.03 * math.sin(k * 1.6), Z0 + 0.14 + 0.03 * (k % 2), 0.045, 1.4, 1, 0.45, 20, 8)
    for x, y, r in ((-0.3, -1.0, 0.035), (-1.0, -0.78, 0.03)): SP(st, x, y, Z0 + r * 0.6, r, 1, 0.9, 0.8, 20, 10)
    # the request board: a bronze bell on a wooden frame, a glowing talisman under it
    def bellframe():
        for s in (-1, 1): BX(wd, -0.012, s * 0.14 - 0.012, Z0, 0.012, s * 0.14 + 0.012, Z0 + 0.44, 0.003, 1)
        BX(wd, -0.016, -0.18, Z0 + 0.43, 0.016, 0.18, Z0 + 0.46, 0.004, 2); BX(R, -0.017, -0.19, Z0 + 0.455, 0.017, 0.19, Z0 + 0.47, 0.004, 2)
        CY(br, 0, 0, Z0 + 0.22, Z0 + 0.38, 0.06, 0.045, 40, 0.006); SP(br, 0, 0, Z0 + 0.38, 0.045, 1, 1, 0.4, 32, 12); CY(dk, 0, 0, Z0 + 0.39, Z0 + 0.43, 0.006, None, 10)
        for k in range(8): SP(Gd, 0.06 * math.cos(k * 0.785), 0.06 * math.sin(k * 0.785), Z0 + 0.3, 0.005, 1, 1, 1, 8, 4)
        BX(M_("stalis", "#f2d040", 0.7), 0.06, -0.02, Z0 + 0.12, 0.062, 0.02, Z0 + 0.2, 0, 1); SP(M_("kbell", "#ffb02e", 0.3, 0, "#ffb02e"), 0, 0, Z0 + 0.5, 0.018, 1, 1, 1, 24, 12)
        CY(wd, 0.0, Z0 + 0.32, 0.07, 0.22, 0.008, None, 12, axis="y")
    at(ASK_AT[0], ASK_AT[1], ASK_AT[2], bellframe)

SECT_PEOPLE = {
    "PO":     dict(skin="#f0d0b0", hair="#1a1210", hair_style="topknot", top="#6c4bb0", top_kind="robe", under="#f4f0e8", pants="#2a2430", acc="#d8a93a", extra=(), prop="scroll"),
    "Leader": dict(skin="#d8b090", hair="#e8e4dc", hair_style="topknot", top="#8e1e1a", top_kind="robe", under="#1a1a1e", pants="#1a1a1e", acc="#1a1a1e", extra=("beard",), prop="none"),
    "Dev":    dict(skin="#f0c8a8", hair="#1a1210", hair_style="topknot", top="#2f5db0", top_kind="robe", under="#f4f0e8", pants="#1e2a44", acc="#c8d8f0", extra=("sword_back",), prop="none"),
    "DBA":    dict(skin="#c89a74", hair="#1a1210", hair_style="bun", top="#c8952a", top_kind="robe", under="#f4f0e8", pants="#4a3a22", acc="#7a2a1e", extra=(), prop="gourd"),
    "QA":     dict(skin="#f3d1b5", hair="#1a1210", hair_style="ponytail", top="#1f8f6e", top_kind="robe", under="#f4f0e8", pants="#1e3a30", acc="#d8e8d8", extra=(), prop="talisman"),
}

# ---------- the Wasteland keep: a dieselpunk fort (genre) ----------
# A great diesel engine on the W wall (cylinders, flywheel, exhaust stacks, gauges, a glowing firebox); three valve
# radio sets on a riveted iron desk under the war map on the N wall (seated, facing the map); a plotting table with
# model tanks and an airship in the middle (3 standing); a fire barrel ringed by crate seats in the near-left corner
# (rest); a siren on a pole with a tally board (the request board). Pipes and caged bulbs overhead, riveted floor plates.
FORT_SPOTS = {"desks": [[x, 0.68, math.pi / 2, 1] for x in (-0.3, 0.05, 0.4)] + [[-0.08, -0.05, 0.0], [0.48, -0.05, math.pi], [0.2, -0.3, math.pi / 2]],
              "rest": ring_seats(-0.64, -0.66, 0.26, (90, 30, 150, 330, 270)), "ask": ASK_SPOT}
def plan_fort(P, v):
    pal = [dict(st="#6a5a48", ru="#9a5a2e", ol="#5a6038", gl="#ff8a20"), dict(st="#3a4048", ru="#5a6a7a", ol="#2a3038", gl="#3ab0ff"), dict(st="#a8906a", ru="#b8622e", ol="#7a5a3a", gl="#ff4a2a")][v]
    S = M_(f"fs{v}", pal["st"], 0.45, 0.7); Ru = M_(f"fr{v}", pal["ru"], 0.7, 0.6); O = M_(f"fo{v}", pal["ol"], 0.6, 0.3); Gl = M_(f"fg{v}", pal["gl"], 0.3, 0, pal["gl"])
    dk = P["dark"]; br = M_("fbrass", "#c8a24a", 0.3, 0.9); pl = P["plank"]; mp = P["map"]; cg = M_("fcage", "#2a2826", 0.5, 0.6); bulb = P["bulb"]
    for i in range(6):
        for j in range(6):
            BX(S if (i + j) % 2 else Ru, -1.06 + i * 0.353, -1.06 + j * 0.353, Z0, -0.712 + i * 0.353, -0.712 + j * 0.353, Z0 + 0.003, 0.002, 1)
            for a, b in ((0.02, 0.02), (0.33, 0.02), (0.02, 0.33), (0.33, 0.33)): SP(dk, -1.06 + i * 0.353 + a, -1.06 + j * 0.353 + b, Z0 + 0.003, 0.004, 1, 1, 0.5, 8, 4)
    # the diesel engine: a block, six cylinder heads with rocker covers, a flywheel, exhaust stacks to the roof, gauges, the firebox
    BX(O, -1.06, -0.25, Z0, -0.78, 0.6, Z0 + 0.26, 0.012, 3); BX(dk, -1.06, -0.27, Z0, -0.76, 0.62, Z0 + 0.03, 0.006, 2)
    for k in range(6):
        y = -0.18 + k * 0.13; CY(S, -0.92, y, Z0 + 0.26, Z0 + 0.34, 0.045, None, 32, 0.006); BX(Ru, -0.96, y - 0.04, Z0 + 0.34, -0.88, y + 0.04, Z0 + 0.37, 0.008, 2)
        CY(Ru, -0.85, y, Z0 + 0.3, Z0 + 0.3, 0.0, None) if False else CY(Ru, Z0 + 0.3, y, -0.88, -0.8, 0.015, None, 16, axis="x")
        CY(Ru, -0.8, y, Z0 + 0.3, Z0 + 0.62, 0.016, None, 16) if k % 2 == 0 else None
    CY(dk, Z0 + 0.2, -0.32, -1.04, -0.84, 0.0, None) if False else CY(dk, -0.94, Z0 + 0.2, -0.34, -0.3, 0.18, None, 56, 0.01, axis="y")
    TO(Ru, -0.94, -0.36, Z0 + 0.2, 0.15, 0.014, 56, 8, "y")
    for k in range(6): at(-0.94, -0.36, 0, BX, Ru, -0.004, -0.008, Z0 + 0.2, 0.004, 0.008, Z0 + 0.34, 0.002, 1, Matrix.Rotation(k * math.pi / 3, 4, "Y")) if False else None
    for k, z in enumerate((0.1, 0.17)):
        for j in range(3): CY(M_("fgauge", "#f2ead8", 0.4), Z0 + z, 0.1 + j * 0.12, -0.78, -0.77, 0.025, None, 24, axis="x"); TO(br, -0.77, 0.1 + j * 0.12, Z0 + z, 0.026, 0.004, 24, 6, "x")
    BX(dk, -0.79, 0.44, Z0 + 0.04, -0.77, 0.58, Z0 + 0.16, 0.004, 2); BX(Gl, -0.772, 0.46, Z0 + 0.06, -0.768, 0.56, Z0 + 0.14, 0, 1)
    for y in (-0.1, 0.4): CY(Ru, -1.0, y, Z0 + 0.37, Z0 + 0.62, 0.03, 0.035, 24)
    # overhead pipes and caged bulbs
    for y, z in ((1.02, 0.58), (0.98, 0.6)): CY(Ru, Z0 + z, y, -1.06, 1.0, 0.014, None, 16, axis="x")      # pipes run along the far walls, never across the view
    for x, z in ((-1.02, 0.58), (-0.98, 0.6)): CY(S, x, Z0 + z, -1.06, 1.0, 0.012, None, 16, axis="y")
    for x, y in ((-0.6, -0.6), (0.2, -0.05), (0.05, 0.6), (0.6, 0.5)):
        CY(dk, x, y, Z0 + 0.56, Z0 + 0.66, 0.002, None, 6); SP(bulb, x, y, Z0 + 0.53, 0.016, 1, 1, 1.3, 16, 8)
        for k in range(4): at(x, y, k * math.pi / 4, BX, cg, -0.002, -0.022, Z0 + 0.51, 0.002, 0.022, Z0 + 0.555, 0.001, 1) if True else None
    # the war map on the N wall and the radio desk under it
    BX(S, -0.55, 1.0, Z0 + 0.2, 0.6, 1.06, Z0 + 0.56, 0.006, 2); BX(mp, -0.52, 0.995, Z0 + 0.24, 0.57, 1.0, Z0 + 0.53, 0, 1)
    for k in range(14): SP(dk, -0.53 + k * 0.085, 0.995, Z0 + 0.215, 0.006, 1, 0.5, 1, 8, 4); SP(dk, -0.53 + k * 0.085, 0.995, Z0 + 0.545, 0.006, 1, 0.5, 1, 8, 4)
    for k in range(9): SP([M_("fpinr", "#c8331e", 0.4), M_("fpinb", "#2a5a9a", 0.4)][k % 2], -0.4 + k * 0.11, 0.993, Z0 + 0.3 + (k * 37 % 7) * 0.03, 0.008, 1, 1, 1, 10, 6)
    for k in range(3): BX(Ru, -0.35 + k * 0.32, 0.994, Z0 + 0.33 + k * 0.04, -0.1 + k * 0.32, 0.995, Z0 + 0.335 + k * 0.04, 0, 1, RZ(0) @ Matrix.Rotation(0.3 - 0.3 * k, 4, "Y"))
    def radio_desk():
        desk_sit(S, dk, 0.34, 0.09, 0.3, 0.185)
        BX(O, 0.2, -0.12, Z0 + 0.185, 0.3, 0.12, Z0 + 0.32, 0.008, 2); BX(dk, 0.198, -0.11, Z0 + 0.2, 0.2, 0.11, Z0 + 0.31, 0.002, 1)
        for j in range(3): CY(M_("fdial", "#f2ead8", 0.4, 0, "#a89060"), Z0 + 0.28, -0.07 + j * 0.07, 0.196, 0.2, 0.02, None, 20, axis="x")
        for j in range(5): CY(br, Z0 + 0.22, -0.08 + j * 0.04, 0.19, 0.2, 0.007, None, 12, axis="x")
        for j in range(3): CY(Gl, 0.25 + (j - 1) * 0.03, 0.06, Z0 + 0.32, Z0 + 0.36, 0.009, None, 12); SP(Gl, 0.25 + (j - 1) * 0.03, 0.06, Z0 + 0.36, 0.009, 1, 1, 1, 10, 6)
        CY(br, 0.13, 0.1, Z0 + 0.185, Z0 + 0.25, 0.004, None, 8); SP(dk, 0.13, 0.1, Z0 + 0.26, 0.014, 1, 1, 1.2, 14, 8)   # microphone
        TO(dk, 0.21, -0.14, Z0 + 0.3, 0.03, 0.004, 24, 6, "x")                                                                # headphones on a hook
        BX(mp, 0.11, -0.12, Z0 + 0.185, 0.18, -0.04, Z0 + 0.187, 0, 1)
        chair(Ru, dk, True, "wood")
    for x, y, rz, _ in FORT_SPOTS["desks"][:3]: at(x, y, rz, radio_desk)
    # the plotting table: a map, model tanks, an airship on a stand, a compass, a lamp over it
    BX(pl, -0.0, -0.2, Z0 + 0.24, 0.4, 0.1, Z0 + 0.255, 0.006, 2)
    for sx in (0.02, 0.38):
        for sy in (-0.18, 0.08): BX(S, sx - 0.01, sy - 0.01, Z0, sx + 0.01, sy + 0.01, Z0 + 0.24, 0.003, 1)
    BX(mp, 0.02, -0.18, Z0 + 0.255, 0.38, 0.08, Z0 + 0.257, 0, 1)
    for k in range(4):
        x, y = 0.08 + k * 0.08, -0.12 + (k % 2) * 0.12
        BX(O, x - 0.02, y - 0.013, Z0 + 0.257, x + 0.02, y + 0.013, Z0 + 0.27, 0.003, 2); CY(O, x, y, Z0 + 0.27, Z0 + 0.28, 0.009, None, 12); CY(dk, Z0 + 0.276, y, x, x + 0.03, 0.002, None, 6, axis="x")
    CY(dk, 0.32, 0.0, Z0 + 0.257, Z0 + 0.34, 0.002, None, 6); SP(Ru, 0.32, 0.0, Z0 + 0.36, 0.022, 2.4, 1, 1, 24, 12); BX(dk, 0.3, -0.005, Z0 + 0.335, 0.34, 0.005, Z0 + 0.342, 0.001, 1)
    CY(br, 0.06, 0.04, Z0 + 0.257, Z0 + 0.262, 0.018, None, 20)
    CY(dk, 0.2, -0.05, Z0 + 0.5, Z0 + 0.66, 0.002, None, 6); CY(Ru, 0.2, -0.05, Z0 + 0.48, Z0 + 0.51, 0.04, 0.015, 24); SP(bulb, 0.2, -0.05, Z0 + 0.48, 0.012, 1, 1, 1, 12, 6)
    # the rest corner: a fire barrel, crate seats, a hanging kettle
    CY(Ru, -0.64, -0.66, Z0, Z0 + 0.18, 0.06, None, 32, 0.004); TO(dk, -0.64, -0.66, Z0 + 0.06, 0.061, 0.004, 32, 6); TO(dk, -0.64, -0.66, Z0 + 0.13, 0.061, 0.004, 32, 6)
    SP(Gl, -0.64, -0.66, Z0 + 0.2, 0.05, 1, 1, 1.3, 24, 12); SP(M_("fflame2", "#ffe060", 0.3, 0, "#ffd040"), -0.64, -0.66, Z0 + 0.22, 0.028, 1, 1, 1.6, 16, 8)
    for x, y, rz in FORT_SPOTS["rest"]: at(x, y, rz, chair, P["crate"], dk, False, "crate")
    # the request board: a siren horn on a pole, a tally board, a red beacon
    def siren():
        ask_stand(pl, dk, M_("fchalk", "#22302a", 0.9), M_("fbeacon", "#ff3a2a", 0.3, 0, "#ff3a2a"))
        for k in range(4): BX(M_("fchalkw", "#e8e2d0", 0.9), 0.011, -0.11 + k * 0.03, Z0 + 0.25, 0.012, -0.105 + k * 0.03, Z0 + 0.36, 0, 1)
        BX(M_("fchalkw", "#e8e2d0", 0.9), 0.012, -0.12, Z0 + 0.3, 0.013, 0.0, Z0 + 0.305, 0, 1, RX(0.3))
        CY(dk, 0.0, 0.2, Z0, Z0 + 0.5, 0.008, None, 10); CY(br, Z0 + 0.5, 0.2, 0.0, 0.12, 0.012, 0.05, 32, 0.002, axis="x")
    at(ASK_AT[0], ASK_AT[1], ASK_AT[2], siren)
    # the N-E corner and E wall by variant: a motorcycle with a sidecar, a shell pile with a gun barrel, a gas mask bench
    for k in range(3): CY(P["barrel"], 0.9 - (k % 2) * 0.12, 0.9 - (k // 2) * 0.12, Z0, Z0 + 0.17, 0.05, None, 32, 0.004); TO(dk, 0.9 - (k % 2) * 0.12, 0.9 - (k // 2) * 0.12, Z0 + 0.06, 0.051, 0.003, 32, 6)
    if v == 0:
        def moto():
            for x in (-0.13, 0.13): TO(dk, x, 0, Z0 + 0.05, 0.04, 0.012, 32, 10, "y"); CY(S, x, Z0 + 0.05, -0.01, 0.01, 0.018, None, 16, axis="y")
            BX(O, -0.1, -0.02, Z0 + 0.07, 0.1, 0.02, Z0 + 0.11, 0.01, 2); SP(Ru, 0.04, 0, Z0 + 0.13, 0.04, 1.5, 0.7, 0.6, 24, 12); BX(dk, -0.08, -0.02, Z0 + 0.12, -0.0, 0.02, Z0 + 0.135, 0.006, 2)
            CY(S, 0.11, 0, Z0 + 0.1, Z0 + 0.18, 0.004, None, 8); BX(S, 0.105, -0.05, Z0 + 0.175, 0.115, 0.05, Z0 + 0.185, 0.002, 1); SP(bulb, 0.135, 0, Z0 + 0.15, 0.014, 1, 1, 1, 12, 6)
            BX(O, -0.1, 0.06, Z0 + 0.03, 0.08, 0.16, Z0 + 0.12, 0.03, 3); TO(dk, 0.0, 0.18, Z0 + 0.04, 0.035, 0.01, 24, 8, "y")
        at(0.92, 0.2, -math.pi / 2, moto)
    elif v == 1:
        for k in range(9): CY(br, 0.85 + (k % 3) * 0.04, 0.15 + (k // 3) * 0.04, Z0, Z0 + 0.09, 0.016, None, 16); SP(br, 0.85 + (k % 3) * 0.04, 0.15 + (k // 3) * 0.04, Z0 + 0.1, 0.016, 1, 1, 1.6, 14, 8)
        BX(S, 0.82, 0.3, Z0, 0.96, 0.4, Z0 + 0.08, 0.006, 2); CY(dk, 0.89, Z0 + 0.12, 0.25, 0.6, 0.02, 0.016, 24, axis="y")
    else:
        BX(pl, 0.86, 0.05, Z0 + 0.17, 1.04, 0.45, Z0 + 0.185, 0.004, 2)
        for y in (0.07, 0.43): BX(dk, 0.88, y - 0.01, Z0, 1.02, y + 0.01, Z0 + 0.17, 0.003, 1)
        for k in range(3): SP(dk, 0.95, 0.12 + k * 0.12, Z0 + 0.21, 0.03, 0.9, 1, 1.1, 20, 10); CY(O, 0.95, 0.12 + k * 0.12 - 0.03, Z0 + 0.19, Z0 + 0.21, 0.015, None, 14, axis="z")
        CY(dk, 0.75, 0.75, Z0, Z0 + 0.4, 0.008, None, 10); CY(Ru, Z0 + 0.42, 0.75, 0.68, 0.82, 0.05, 0.06, 32, 0.004, axis="x"); CY(bulb, Z0 + 0.42, 0.75, 0.67, 0.68, 0.045, None, 32, axis="x")

FORT_PEOPLE = {
    "PO":     dict(skin="#e8b896", hair="#3a2418", hair_style="bob", top="#7a4a2a", top_kind="jacket", under="#c8b890", pants="#4a3a2a", acc="#8a5ab0", leather="#3a2418", extra=("goggles", "scarf"), prop="none", boots=True),
    "Leader": dict(skin="#c68a62", hair="#1b1410", hair_style="mohawk", top="#2a2420", top_kind="coat", under="#5a4a3a", pants="#2a2622", acc="#c8331e", leather="#4a3424", extra=("pauldron", "bandolier"), prop="none", boots=True),
    "Dev":    dict(skin="#f0c8a8", hair="#6a4428", hair_style="short", top="#4a5a5a", top_kind="jumpsuit", pants="#4a5a5a", acc="#2f6db0", leather="#3a2a1a", extra=("goggles", "tool_belt", "rolled"), prop="wrench", boots=True),
    "DBA":    dict(skin="#8a5a3c", hair="#120e0c", hair_style="shaved", top="#6a4a2a", top_kind="vest", under="#a89a7a", pants="#3a3a30", acc="#c8952a", leather="#4a3424", extra=("bandolier", "scarf"), prop="ledger", boots=True),
    "QA":     dict(skin="#f3d1b5", hair="#b0743a", hair_style="ponytail", top="#a8906a", top_kind="coat", under="#6a5a4a", pants="#5a4a3a", acc="#1f8f6e", hat="#4a5038", extra=("helmet", "scarf"), prop="radio", boots=True),
}

PLANS = {"core": (plan_core, CORE_SPOTS), "doantau": (plan_rail, RAIL_SPOTS), "toangtown": (plan_depot, DEPOT_SPOTS), "falling": (plan_arcade, ARC_SPOTS),
         "kpi": (plan_bank, BANK_SPOTS), "ivss": (plan_atc, ATC_SPOTS), "hayaku": (plan_hangar, HANGAR_SPOTS), "choinao": (plan_sect, SECT_SPOTS), "phetho": (plan_fort, FORT_SPOTS)}
PEOPLE = {"core": CORE_PEOPLE, "doantau": RAIL_PEOPLE, "toangtown": DEPOT_PEOPLE, "falling": ARC_PEOPLE, "kpi": BANK_PEOPLE, "ivss": ATC_PEOPLE,
          "hayaku": HANGAR_PEOPLE, "choinao": SECT_PEOPLE, "phetho": FORT_PEOPLE}
