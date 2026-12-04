"""Interferencia por amostragem: pontos em grade dentro das duas pecas ao mesmo tempo."""
import sys, json, itertools
import os; RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(RAIZ, "modelo")); sys.path.insert(0, os.path.join(RAIZ, "testes"))
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

D = os.path.join(RAIZ, "stl") + "/"
MATS = json.load(open(os.path.join(RAIZ, "stl", "mats.json")))
bpy.ops.wm.read_factory_settings(use_empty=True)
T = {}; BB = {}
for k, m in MATS.items():
    bpy.ops.wm.stl_import(filepath=D + "Celeiro_" + k + ".stl")
    o = bpy.context.selected_objects[0]
    o.data.transform(Matrix(m).inverted())
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    T[k] = BVHTree.FromBMesh(bm)
    vs = [v.co for v in bm.verts]
    BB[k] = (Vector([min(v[i] for v in vs) for i in range(3)]), Vector([max(v[i] for v in vs) for i in range(3)]))
    bm.free()

def inside_fast(t, p):
    loc, nor, idx, dist = t.find_nearest(p)
    return loc is not None and (p - loc).dot(nor) < -1e-6, dist

DIRS = [Vector(v).normalized() for v in ((0.577, 0.573, 0.581), (-0.61, 0.33, 0.72), (0.21, -0.83, -0.51))]
def parity(t, p, d):
    n = 0; q = p.copy(); last = None
    for _ in range(300):
        h = t.ray_cast(q, d)
        if h[0] is None: break
        if last is None or (h[0] - last).length > 1e-5: n += 1
        last = h[0]; q = h[0] + d * 2e-4
    return n % 2 == 1
def inside(t, p): return sum(parity(t, p, d) for d in DIRS) >= 2

STEP = 0.5; OFF = 0.173; MARGIN = 0.05   # pontos a menos de 0,05 mm de uma superficie sao "contato", nao interferencia
res = {}
for a, b in itertools.combinations(T, 2):
    lo = Vector([max(BB[a][0][i], BB[b][0][i]) for i in range(3)])
    hi = Vector([min(BB[a][1][i], BB[b][1][i]) for i in range(3)])
    if any(hi[i] - lo[i] <= 0.1 for i in range(3)): continue
    n = 0; worst = 0.0; where = None
    x = lo.x + OFF
    while x < hi.x:
        y = lo.y + OFF
        while y < hi.y:
            z = lo.z + OFF
            while z < hi.z:
                p = Vector((x, y, z))
                ia, da = inside_fast(T[a], p)
                if ia and da > MARGIN:
                    ib, db = inside_fast(T[b], p)
                    if ib and db > MARGIN and inside(T[a], p) and inside(T[b], p):
                        n += 1; dep = min(da, db)
                        if dep > worst: worst, where = dep, tuple(round(c, 1) for c in p)
                z += STEP
            y += STEP
        x += STEP
    if n: res[f"{a} x {b}"] = dict(volume_mm3=round(n * STEP ** 3, 2), penetracao_max_mm=round(worst, 2), ponto=where)
print("INTERFERENCIA REAL:", json.dumps(res, indent=1) if res else "nenhuma")
json.dump(res, open(os.path.join(RAIZ, "testes", "interf.json"), "w"))
