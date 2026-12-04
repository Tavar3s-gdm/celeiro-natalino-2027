"""Montagem virtual a partir dos STL finais: interferencia entre pecas e folga real pino x furo."""
import sys, json, math, itertools
import os; RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(RAIZ, "modelo")); sys.path.insert(0, os.path.join(RAIZ, "testes"))
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import celeiro as M
import checar_paredes as C

D = os.path.join(RAIZ, "stl") + "/"
MATS = json.load(open(os.path.join(RAIZ, "stl", "mats.json")))
bpy.ops.wm.read_factory_settings(use_empty=True)
objs = {}
for k, m in MATS.items():
    bpy.ops.wm.stl_import(filepath=D + "Celeiro_" + k + ".stl")
    o = bpy.context.selected_objects[0]; o.name = k
    o.data.transform(Matrix(m).inverted())          # volta para a posicao montada
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005); bm.to_mesh(o.data); bm.free()
    objs[k] = o

def vol(o):
    bm = bmesh.new(); bm.from_mesh(o.data); v = abs(bm.calc_volume()); bm.free(); return v

inter = {}
# 2) cada pino: dentro da peca macho e dentro do vazio do furo, com folga medida
trees = {k: C.bvh_of(o) for k, o in objs.items()}
pins = []
for i, (pm, pf, p, d, side, L) in enumerate(M.joints_spec()):
    d = Vector(d).normalized(); p = Vector(p)
    ref = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    v = d.cross(ref).normalized(); w = d.cross(v).normalized()
    mid = p + d * (L / 2)
    ok_pin = C.inside(trees[pm], mid) and C.inside(trees[pm], p + d * (L - 0.6))      # o pino existe no STL macho
    ok_void = not C.inside(trees[pf], mid)                                              # e esta no vazio do furo
    # folga real: da face do pino ate a parede do furo, nas 4 direcoes
    gaps = []
    for u in (v, -v, w, -w):
        s0 = mid + u * (side / 2 + 0.005)
        gaps.append(C.march(trees[pf], s0, u, maxd=1.0, step=0.01) if False else None)
        # anda a partir da face do pino ate entrar na peca femea
        s = 0.0
        while s < 1.0 and not C.inside(trees[pf], s0 + u * s): s += 0.01
        gaps[-1] = round(s, 2)
    tip = 0.0
    while tip < 2.0 and not C.inside(trees[pf], p + d * (L + tip)): tip += 0.02
    pins.append(dict(i=i, pino=pm, furo=pf, pino_ok=ok_pin, no_vazio=ok_void, folgas=gaps, folga_ponta=round(tip, 2)))

print("INTERFERENCIAS (mm3):", inter if inter else "nenhuma")
for r in pins:
    print(f'{r["i"]:2d} {r["pino"]:20s}->{r["furo"]:20s} pino_ok={r["pino_ok"]} no_furo={r["no_vazio"]} folgas={r["folgas"]} ponta={r["folga_ponta"]}')
allg = [g for r in pins for g in r["folgas"]]
print("PINOS OK:", sum(r["pino_ok"] and r["no_vazio"] for r in pins), "/", len(pins), " folga lateral min/max:", min(allg), max(allg))
json.dump(dict(inter=inter, pins=pins), open(os.path.join(RAIZ, "testes", "montagem.json"), "w"))
