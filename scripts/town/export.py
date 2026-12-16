# Turns the Blender renders into the files the live town loads: web/public/town/<style>-<light>_<turn>.webp (trimmed)
# and web/public/town/town.json ({name: [[file, origin x, origin y, w, h], ...]}). Usage: python export.py <render_dir>
import json, pathlib, sys
from PIL import Image
src = pathlib.Path(sys.argv[1]); out = pathlib.Path(__file__).resolve().parents[2] / "web" / "public" / "town"
out.mkdir(parents=True, exist_ok=True)
spec = json.loads((pathlib.Path(__file__).parent / "spec.json").read_text())
res, shift = spec["res"], spec["shift_y"]; ox, oy = res / 2, res / 2 + shift * res
old = out / "town.json"
man = json.loads(old.read_text()) if old.exists() else {"px_per_unit": spec["px_per_unit"], "sprites": {}}
for f in src.glob("*_*.png"): man["sprites"].pop(f.stem.rsplit("_", 1)[0], None)
for f in sorted(src.glob("*_*.png")):
    name, k = f.stem.rsplit("_", 1); im = Image.open(f).convert("RGBA"); bb = im.getbbox()
    if not bb: continue
    c = im.crop(bb); fn = f"{f.stem}.webp"; c.save(out / fn, "WEBP", quality=88, method=4)
    man["sprites"].setdefault(name, []).append([fn, round(ox - bb[0], 1), round(oy - bb[1], 1), c.width, c.height])
(out / "town.json").write_text(json.dumps(man, separators=(",", ":")))
print(len(list(out.glob("*.webp"))), "files", round(sum(p.stat().st_size for p in out.iterdir()) / 1e6, 2), "MB")
