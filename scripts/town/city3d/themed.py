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

def human(tag, look):
    """one worker as 9 parts: body, ua/fa (upper arm, forearm) and th/sh (thigh, shin) left and right.
    look: skin, hair, hair_style (short, bob, bun, long, cap), top, top_kind (blazer, hoodie, cardigan, polo, shirt,
    vest, coat, uniform), under (shirt under), pants, shoes, extra (tie, lanyard, glasses, headset, headphones, badge,
    cap_peak, waistcoat, watch), prop (tablet, mug, clipboard, laptop, none) held in the right hand."""
    M = {k: M_(f"h{tag}{k}", c, r) for k, c, r in (("skin", look["skin"], 0.55), ("hair", look["hair"], 0.5), ("top", look["top"], 0.75),
         ("under", look.get("under", "#f4f2ee"), 0.7), ("pants", look["pants"], 0.8), ("shoe", look.get("shoes", "#2a2522"), 0.4),
         ("eye", "#1b1b20", 0.2), ("lip", "#b5655a", 0.5), ("acc", look.get("acc", "#c0392b"), 0.4), ("metal", "#c9ccd1", 0.3), ("dark", "#24272c", 0.4))}
    tk = look.get("top_kind", "shirt"); ex = look.get("extra", ())
    out = {}
    # body: torso, hips, neck, head, face, hair, clothes details
    CY(M["pants"], 0, 0, HP[2] - 0.02, HP[2] + 0.03, 0.043, 0.046, 48, 0.012)                       # hips
    CY(M["top"], 0, 0, HP[2] + 0.01, SH[2] + 0.005, 0.046, 0.055, 48, 0.014)                          # torso
    SP(M["top"], 0, 0, SH[2] + 0.002, 0.056, 1, 1, 0.38, 48, 16)                                       # shoulders
    if tk in ("blazer", "coat", "uniform", "cardigan", "vest", "waistcoat"):
        # the open front: a narrow V of shirt from the collar down to the top button, the jacket edges either side
        for s in (-1, 1): BX(M["under"], 0.044, s * 0.001, SH[2] - 0.055, 0.0505, s * 0.012, SH[2] - 0.002, 0.002, 1, RX(s * 0.18))
        BX(M["dark"], 0.0495, -0.002, HP[2] + 0.07, 0.0515, 0.002, HP[2] + 0.074, 0.001, 1)             # top button
        if tk == "coat": CY(M["top"], 0, 0, HP[2] - 0.08, HP[2] + 0.02, 0.05, 0.047, 48, 0.01)          # coat skirt
    if tk == "hoodie":
        TO(M["top"], -0.01, 0, SH[2] + 0.012, 0.035, 0.012, 40, 12)                                    # hood rim
        BX(M["top"], 0.04, -0.03, HP[2] + 0.04, 0.05, 0.03, HP[2] + 0.07, 0.006, 2)                   # front pocket
    if tk == "polo": BX(M["under"], 0.035, -0.02, SH[2] - 0.01, 0.052, 0.02, SH[2] + 0.006, 0.004, 2)  # collar
    CY(M["skin"], 0, 0, SH[2], SH[2] + 0.03, 0.016, None, 32)                                          # neck
    hz = SH[2] + 0.065
    SP(M["skin"], 0.002, 0, hz, 0.039, 1, 0.95, 1.12, 56, 28)                                           # head
    for s in (-1, 1):
        SP(M["eye"], 0.035, s * 0.014, hz + 0.004, 0.0055, 0.6, 1, 1.3, 20, 10)                       # eyes
        SP(M["hair"], 0.033, s * 0.015, hz + 0.014, 0.008, 0.4, 1.3, 0.35, 16, 8)                     # brows
        SP(M["skin"], 0, s * 0.038, hz, 0.008, 0.6, 0.5, 1, 16, 8)                                     # ears
    SP(M["skin"], 0.04, 0, hz - 0.004, 0.006, 1, 0.8, 1, 16, 8)                                          # nose
    BX(M["lip"], 0.036, -0.008, hz - 0.019, 0.04, 0.008, hz - 0.015, 0.0015, 1)                          # mouth
    hs = look.get("hair_style", "short")
    SP(M["hair"], -0.006, 0, hz + 0.012, 0.042, 1, 1.0, 0.9, 56, 28)                                     # crown
    SP(M["hair"], 0.016, 0, hz + 0.028, 0.03, 1, 1.15, 0.45, 40, 16)                                     # fringe
    if hs in ("bob", "long"): CY(M["hair"], -0.01, 0, hz - (0.05 if hs == "long" else 0.03), hz + 0.01, 0.04, 0.043, 48, 0.01)
    if hs == "bun": SP(M["hair"], -0.035, 0, hz + 0.035, 0.018, 1, 1, 1, 32, 16)
    if hs == "cap" or "cap_peak" in ex:
        SP(M["acc"], -0.004, 0, hz + 0.018, 0.044, 1, 1, 0.6, 48, 20); BX(M["acc"], 0.02, -0.03, hz + 0.012, 0.07, 0.03, hz + 0.018, 0.004, 2)
    if "glasses" in ex:
        for s in (-1, 1): TO(M["dark"], 0.041, s * 0.015, hz + 0.004, 0.009, 0.0015, 24, 6, "x")
        BX(M["dark"], 0.04, -0.006, hz + 0.004, 0.042, 0.006, hz + 0.006, 0.0005, 1)
    if "headset" in ex:
        TO(M["dark"], 0, 0, hz + 0.004, 0.043, 0.003, 40, 8, "x"); SP(M["dark"], 0, -0.042, hz, 0.012, 0.6, 1, 1, 20, 10)
        BX(M["dark"], 0.0, -0.044, hz - 0.012, 0.036, -0.04, hz - 0.008, 0.002, 1)                     # mic boom
    if "headphones" in ex: TO(M["acc"], 0, 0, SH[2] + 0.02, 0.03, 0.007, 32, 10)                       # round the neck
    if "tie" in ex: BX(M["acc"], 0.05, -0.006, HP[2] + 0.06, 0.056, 0.006, SH[2] - 0.006, 0.002, 1)
    if "lanyard" in ex:
        TO(M["acc"], 0.005, 0, SH[2] - 0.01, 0.042, 0.0025, 40, 6, "y", 1.6); BX(M["under"], 0.05, -0.012, HP[2] + 0.06, 0.054, 0.012, HP[2] + 0.095, 0.002, 1)
    if "badge" in ex: BX(M["metal"], 0.054, 0.02, SH[2] - 0.04, 0.057, 0.034, SH[2] - 0.028, 0.001, 1)
    out["body"] = take()
    for s, sd in ((1, "L"), (-1, "R")):
        sx, sy, sz = SH[0], s * SH[1], SH[2]
        capsule(M["top"], sx, sy, sz - UA + 0.01, sz - 0.004, 0.016, 0.018); out["ua" + sd] = part(take(), (sx, sy, sz))
        ez = sz - UA; sleeve = tk not in ("polo", "vest")
        capsule(M["top"] if sleeve else M["skin"], sx, sy, ez - FA + 0.02, ez, 0.014, 0.015)
        if sleeve: CY(M["under"], sx, sy, ez - FA + 0.012, ez - FA + 0.022, 0.0145, None, 24)       # cuff
        SP(M["skin"], sx, sy, ez - FA + 0.002, 0.014, 0.85, 0.7, 1.2, 28, 14)                              # hand
        if "watch" in ex and s == 1: CY(M["metal"], sx, sy, ez - FA + 0.016, ez - FA + 0.022, 0.0152, None, 24)
        pr = look.get("prop", "none")
        if s == -1 and pr != "none":                                                                         # held in the right hand
            hz_ = ez - FA - 0.004
            if pr == "tablet": BX(M["dark"], sx - 0.002, sy - 0.035, hz_ - 0.05, sx + 0.004, sy + 0.01, hz_ + 0.01, 0.003, 2)
            elif pr == "clipboard": BX(M["acc"], sx - 0.003, sy - 0.04, hz_ - 0.055, sx + 0.002, sy + 0.005, hz_ + 0.005, 0.002, 1); BX(M["under"], sx + 0.002, sy - 0.036, hz_ - 0.05, sx + 0.003, sy + 0.001, hz_, 0.0005, 1)
            elif pr == "mug": CY(M["acc"], sx + 0.012, sy, hz_ - 0.025, hz_ + 0.002, 0.011, None, 24, 0.002)
            elif pr == "laptop": BX(M["metal"], sx - 0.002, sy - 0.05, hz_ - 0.045, sx + 0.01, sy + 0.012, hz_ + 0.012, 0.003, 2)
        out["fa" + sd] = part(take(), (sx, sy, ez))
        hx, hy, hzz = HP[0], s * HP[1], HP[2]
        capsule(M["pants"], hx, hy, hzz - TH, hzz - 0.005, 0.021, 0.024); out["th" + sd] = part(take(), (hx, hy, hzz))
        kz = hzz - TH
        capsule(M["pants"], hx, hy, 0.03, kz, 0.017, 0.02)
        SP(M["shoe"], hx + 0.012, hy, 0.014, 0.024, 1.3, 0.75, 0.6, 32, 14)                              # shoe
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
PLANS = {"core": (plan_core, CORE_SPOTS)}
PEOPLE = {"core": CORE_PEOPLE}
