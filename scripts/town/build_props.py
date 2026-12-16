# Street props in the same 3D style as the towers: a full tree and a street lamp, one render each (they look the same
# from every turn). Run: blender -b -P build_props.py -- <out_dir> <spec.json>
import bpy, math, sys, os, random
sys.argv += []
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
argv = sys.argv[sys.argv.index("--") + 1:]
out, spec_path = argv[0], argv[1]
import importlib.util
spec = importlib.util.spec_from_file_location("bt", os.path.join(here, "build_town_lib.py"))

import json
SPEC = json.load(open(spec_path, encoding="utf-8"))
exec(open(os.path.join(here, "build_town.py"), encoding="utf-8").read().split("for s in SPEC[\"buildings\"]:")[0].replace(
    "argv = sys.argv[sys.argv.index(\"--\") + 1:]\nOUT, SPEC = argv[0], json.load(open(argv[1], encoding=\"utf-8\"))", "OUT = out"))

def tree(sc):
    random.seed(4)
    trunk = mat("trunk", "#7a5534", 0.8); leaves = [mat(f"leaf{k}", c, 0.7) for k, c in enumerate(["#5e9e45", "#6aad4e", "#78bd5a", "#8fcf6c"])]
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.05, depth=0.5, location=(0, 0, 0.25)); bpy.context.object.data.materials.append(trunk)
    for k in range(14):
        a = random.uniform(0, 2 * math.pi); r = random.uniform(0, 0.18); z = random.uniform(0.5, 0.85); s = random.uniform(0.13, 0.22)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=s, location=(r * math.cos(a), r * math.sin(a), z))
        o = bpy.context.object; o.data.materials.append(leaves[k % 4])
        bpy.ops.object.shade_smooth()

def lamp(sc):
    metal = mat("lampm", "#5e5348", 0.4, 0.5); glow = mat("glow", "#fff1c2", 0.2, 0, "#ffe6a0")
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.03, depth=1.0, location=(0, 0, 0.5)); bpy.context.object.data.materials.append(metal)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.06, depth=0.06, location=(0, 0, 0.03)); bpy.context.object.data.materials.append(metal)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0.09, 0, 1.0)); o = bpy.context.object; o.scale = (0.2, 0.03, 0.03); o.data.materials.append(metal)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.055, location=(0.18, 0, 0.97)); bpy.context.object.data.materials.append(glow)

for name, fn in [("tree", tree), ("lamp", lamp)]:
    sc = reset(); fn(sc)
    sc.render.filepath = os.path.join(out, f"{name}_00.png"); bpy.ops.render.render(write_still=True)
print("DONE props")
