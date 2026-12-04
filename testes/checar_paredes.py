"""Mede a parede real em volta de cada furo (e o fundo) na peca ja furada."""
import sys, json, math
import os; RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(RAIZ, "modelo")); sys.path.insert(0, os.path.join(RAIZ, "testes"))
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import celeiro as M

def bvh_of(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    t = BVHTree.FromBMesh(bm); bm.free(); return t

DIRS = [Vector(v).normalized() for v in ((0.577, 0.573, 0.581), (-0.61, 0.33, 0.72), (0.21, -0.83, -0.51))]
def _par(t, p, d):
    n = 0; q = p.copy(); last = None
    for _ in range(300):
        hit = t.ray_cast(q, d)
        if hit[0] is None: break
        if last is None or (hit[0] - last).length > 1e-5: n += 1
        last = hit[0]; q = hit[0] + d * 2e-4
    return n % 2 == 1
def inside(t, p):
    return sum(_par(t, p, d) for d in DIRS) >= 2

def march(t, p, d, maxd=8.0, step=0.04):
    s = 0.0
    while s < maxd:
        s += step
        if not inside(t, p + d * s): return s
    return maxd

def run(parts_with_holes):
    res = []
    for i, (pm, pf, p, d, side, L) in enumerate(M.joints_spec()):
        t = bvh_of(parts_with_holes[pf])
        d = Vector(d).normalized(); p = Vector(p)
        ref = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
        v = d.cross(ref).normalized(); w = d.cross(v).normalized()
        hs = side + 2 * M.FOLGA; depth = L + M.EXTRA
        walls = []
        for s in (1.0, depth / 2, depth - 0.1):     # ao longo da profundidade
            for a in range(8):
                ang = a * math.pi / 4
                u = v * math.cos(ang) + w * math.sin(ang)
                # ponto na parede do furo (quadrado): escala ate a borda
                k = (hs / 2) / max(abs(math.cos(ang)), abs(math.sin(ang)))
                start = p + d * s + u * (k + 0.01)
                walls.append(march(t, start, u))
        bottom = march(t, p + d * (depth + 0.01), d)
        res.append(dict(i=i, pino=pm, furo=pf, lado=side, parede_min=round(min(walls), 2), fundo=round(bottom, 2)))
    return res

if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts = M.build()
    pins = M.add_joints(parts, keep_pins_separate=True)
    M.cleanup(parts)
    res = run(parts)
    bad = [r for r in res if r["parede_min"] < M.MIN_WALL or r["fundo"] < 1.2]
    for r in res:
        flag = "  <-- FINO" if r in bad else ""
        print(f'{r["i"]:2d} {r["pino"]:22s} -> {r["furo"]:22s} parede {r["parede_min"]:.2f}  fundo {r["fundo"]:.2f}{flag}')
    print("MENOR PAREDE:", min(r["parede_min"] for r in res), " MENOR FUNDO:", min(r["fundo"] for r in res), " problemas:", len(bad))
    json.dump(res, open(os.path.join(RAIZ, "testes", "paredes_v4.json"), "w"))
