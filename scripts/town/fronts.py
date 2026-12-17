# Cuts the rendered house fronts (build_fronts.py) into the pieces the building view stacks: web/public/town/fronts/*.webp,
# web/src/office3d/fronts.css (which picture goes where) and web/src/office3d/fronts.json (sizes, signs, lamps).
# The owner, 2026-12-17 (question 21d4a043): "look ok but I want high poly style with very detail building, not just
# blank like this, redo all building with more details and better effect"; then "Build as shown" (question 5a29b22e).
# storey render = outer pier + 3 bays + outer pier, 1.8 units high: top band 0.25, glass 1.2, slab and sill 0.35.
# pieces: tl t tr / l m r / bl b br; m (the middle bay) comes in three states: idle, work, closed.
# Run: python scripts/town/fronts.py <render_dir>
import sys, json, pathlib
from PIL import Image

R = pathlib.Path(sys.argv[1])
ROOT = pathlib.Path(__file__).resolve().parents[2]
PICS = ROOT / "web" / "public" / "town" / "fronts"; PICS.mkdir(parents=True, exist_ok=True)
PPU, B, TOP, BOT, H = 200, 2.8, 0.25, 0.35, 1.8
meta = json.loads((R / "meta.json").read_text())
SIGN_INK = {"choinao": "#f3d27a", "kpi": "#ffffff"}   # sign text colour: plates are light, except ChoiNao lacquer and KPI navy

def save(im, name, q=80):
    im.save(PICS / name, "WEBP", quality=q, method=6); return (PICS / name).stat().st_size

css, out, size = [], {}, 0
for hid, m in meta.items():
    need = [f"{hid}-{t}-{k}.png" for t in ("noon", "night") for k in ("crown", "base", "storey-idle", "storey-work", "storey-closed")]
    if any(not (R / n).exists() for n in need) or "storey" not in m: print("skip", hid); continue
    st = m["storey"]; P = st["P"]
    p = lambda u: round(u * PPU)
    o = out[hid] = {"P": P, "W": m["base"]["W"], "Wup": m["crown"]["W"]}   # core: the upper block is narrower
    for kind in ("crown", "base", "setback"):
        if kind in m:
            c = m[kind]; o[kind] = {"x0": c["x0"], "x1": c["x1"], "h": c["z1"] - c["z0"], "W": c["W"]}
            if kind == "base":
                wpx, hpx = (c["x1"] - c["x0"]) * PPU, (c["z1"] - c["z0"]) * PPU
                o["signs"] = [[s[0] / wpx * 100, s[1] / hpx * 100, (s[2] - s[0]) / wpx * 100, (s[3] - s[1]) / hpx * 100, (s[3] - s[1]) / PPU] for s in c["signs"]]
                o["lamps"] = [[l[0] / wpx * 100, l[1] / hpx * 100] for l in c["lamps"]]
    o["ink"] = SIGN_INK.get(hid, "#1a1a1a")
    for tod in ("noon", "night"):
        sel = f".hd.h-{hid}.{tod}"; url = lambda n: f"url(/town/fronts/{n})"
        idle = Image.open(R / f"{hid}-{tod}-storey-idle.png").convert("RGBA")
        wpx = idle.width; y1, y2 = p(TOP), p(H - BOT); xb0, xb1 = p(P + B), p(P + 2 * B); xr = wpx - p(P)
        parts = {"tl": (0, 0, p(P), y1), "t": (xb0, 0, xb1, y1), "tr": (xr, 0, wpx, y1),
                 "l": (0, y1, p(P), y2), "r": (xr, y1, wpx, y2),
                 "bl": (0, y2, p(P), idle.height), "b": (xb0, y2, xb1, idle.height), "br": (xr, y2, wpx, idle.height)}
        for k, box in parts.items():
            n = f"{hid}-{tod}-{k}.webp"; size += save(idle.crop(box), n); css.append(f"{sel} .st>.{k}{{background-image:{url(n)}}}")
        for state in ("idle", "work", "closed"):
            im = Image.open(R / f"{hid}-{tod}-storey-{state}.png").convert("RGBA")
            n = f"{hid}-{tod}-bay-{state}.webp"; size += save(im.crop((xb0, y1, xb1, y2)), n, 82); css.append(f"{sel} .st>.m.{state}{{background-image:{url(n)}}}")
        for kind in ("crown", "base", "setback"):
            f = R / f"{hid}-{tod}-{kind}.png"
            if not f.exists(): continue
            im = Image.open(f).convert("RGBA")
            if tod == "night": im = im.resize(Image.open(R / f"{hid}-noon-{kind}.png").size, Image.LANCZOS)
            im = im.resize((round(im.width * 0.75), round(im.height * 0.75)), Image.LANCZOS)   # 150 px per unit: sharp at 1.5x
            n = f"{hid}-{tod}-{kind}.webp"; size += save(im, n); css.append(f"{sel} .{kind}>.pic{{background-image:{url(n)}}}")
head = "/* made by scripts/town/fronts.py from the house front renders (scripts/town/build_fronts.py); do not edit by hand */\n"
(ROOT / "web" / "src" / "office3d" / "fronts.css").write_text(head + "\n".join(css) + "\n", encoding="utf8")
(ROOT / "web" / "src" / "office3d" / "fronts.json").write_text(json.dumps(out, indent=1), encoding="utf8")
print("pictures", round(size / 1e6, 2), "MB", len(list(PICS.glob("*.webp"))), "files", list(out))
