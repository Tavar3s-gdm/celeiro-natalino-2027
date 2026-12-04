"""Teste 3 - sequencia de montagem: cada peca (ou grupo) percorre os ultimos 6 mm na direcao de encaixe
e nao pode atravessar nenhuma peca ja montada. Usa os STL finais na posicao montada."""
import sys, json, math
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import os; RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(RAIZ, "modelo")); sys.path.insert(0, os.path.join(RAIZ, "testes"))
import celeiro as M

D = sys.argv[sys.argv.index("--") + 1]
MATS = json.load(open(os.path.join(RAIZ, "stl", "mats.json")))
bpy.ops.wm.read_factory_settings(use_empty=True)
BM = {}
for k, m in MATS.items():
    bpy.ops.wm.stl_import(filepath=D + "Celeiro_" + k + ".stl")
    o = bpy.context.selected_objects[0]
    o.data.transform(Matrix(m).inverted())
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    BM[k] = bm

def tree(k, off=Vector()):
    b = BM[k].copy(); b.transform(Matrix.Translation(off)); t = BVHTree.FromBMesh(b)
    vs = [v.co.copy() for v in b.verts]; b.free()
    lo = Vector([min(v[i] for v in vs) for i in range(3)]); hi = Vector([max(v[i] for v in vs) for i in range(3)])
    return t, lo, hi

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
def deep(t, p, margin):
    loc, nor, idx, dist = t.find_nearest(p)
    return loc is not None and (p - loc).dot(nor) < 0 and dist > margin

def penetration(A, B, step=0.4, margin=0.05):
    """volume (mm3) de pontos que estao dentro de A e de B ao mesmo tempo (a mais de margin das superficies)."""
    (ta, la, ha), (tb, lb, hb) = A, B
    lo = Vector([max(la[i], lb[i]) for i in range(3)]); hi = Vector([min(ha[i], hb[i]) for i in range(3)])
    if any(hi[i] - lo[i] <= 0.1 for i in range(3)): return 0.0, None
    n = 0; where = None; x = lo.x + 0.137
    while x < hi.x:
        y = lo.y + 0.137
        while y < hi.y:
            z = lo.z + 0.137
            while z < hi.z:
                p = Vector((x, y, z))
                if deep(ta, p, margin) and deep(tb, p, margin) and inside(ta, p) and inside(tb, p):
                    n += 1; where = where or tuple(round(c, 1) for c in p)
                z += step
            y += step
        x += step
    return n * step ** 3, where

def move_test(moving, placed, direction, label, dist=6.0, ds=0.5):
    d = Vector(direction).normalized()
    PL = [tree(k) for k in placed]
    worst = (0.0, None, None)
    s = ds
    while s <= dist + 1e-9:
        off = -d * s                                     # recuado s mm do encaixe final
        for k in moving:
            A = tree(k, off)
            for kp, B in zip(placed, PL):
                v, w = penetration(A, B)
                if v > worst[0]: worst = (v, f"{k} x {kp} a {s:.1f} mm", w)
        s += ds
    ok = worst[0] == 0.0
    print(f"{'OK   ' if ok else 'BATE '} {label}" + ("" if ok else f"  -> {worst[0]:.1f} mm3, {worst[1]}, ponto {worst[2]}"), flush=True)
    return ok, worst

N1 = Vector((M.N1[0], 0, M.N1[1])); N2 = Vector((M.N2[0], 0, M.N2[1]))
res = {}
print("=== Sequencia proposta ===")
seq = [(["03_Parede_Esquerda"], ["02_Parede_Fundo"], (0, 1, 0), "1. Parede esquerda (03) entra na parede de fundo (02) — empurrar para tras"),
       (["05_Cerca_Lateral"], ["02_Parede_Fundo", "03_Parede_Esquerda"], (0, 1, 0), "2. Cerca lateral (05) entra na parede de fundo (02) — empurrar para tras"),
       (["04_Fachada_Frontal"], ["02_Parede_Fundo", "03_Parede_Esquerda", "05_Cerca_Lateral"], (0, 1, 0), "3. Fachada (04) fecha o quadro: encaixa na 03 e na 05 — empurrar para tras"),
       (["02_Parede_Fundo", "03_Parede_Esquerda", "04_Fachada_Frontal", "05_Cerca_Lateral"], ["01_Base"], (0, 0, -1), "4. Quadro das 4 paredes desce na base (01)"),
       (["07_Cumeeira_Curva"], ["01_Base", "02_Parede_Fundo", "03_Parede_Esquerda", "04_Fachada_Frontal", "05_Cerca_Lateral"], (0, 0, -1), "5. Cumeeira curva (07) desce nos 2 pinos do topo"),
       (["06_Telhado_Esquerdo"], ["01_Base", "02_Parede_Fundo", "03_Parede_Esquerda", "04_Fachada_Frontal", "05_Cerca_Lateral", "07_Cumeeira_Curva"], -N1, "6. Telhado esquerdo (06) assenta perpendicular a agua"),
       (["08_Telhado_Direito"], ["01_Base", "02_Parede_Fundo", "03_Parede_Esquerda", "04_Fachada_Frontal", "05_Cerca_Lateral", "07_Cumeeira_Curva", "06_Telhado_Esquerdo"], -N2, "7. Telhado direito (08) assenta perpendicular a agua")]
res["proposta"] = [dict(passo=l, ok=move_test(m, p, d, l)[0]) for m, p, d, l in seq]
print("=== Ordens que NAO funcionam (para o manual) ===")
alt = [(["03_Parede_Esquerda"], ["01_Base", "02_Parede_Fundo"], (0, 0, -1), "X. Parede esq. descendo na base com o fundo ja montado"),
       (["03_Parede_Esquerda"], ["01_Base", "02_Parede_Fundo"], (0, 1, 0), "X. Parede esq. empurrada para o fundo com a base ja montada"),
       (["07_Cumeeira_Curva"], ["02_Parede_Fundo", "04_Fachada_Frontal", "06_Telhado_Esquerdo", "08_Telhado_Direito"], (0, 0, -1), "X. Cumeeira colocada por ultimo (depois dos telhados)")]
res["erradas"] = [dict(passo=l, ok=move_test(m, p, d, l)[0]) for m, p, d, l in alt]
json.dump(res, open(os.path.join(RAIZ, "testes", "r3.json"), "w"), ensure_ascii=False, indent=1)
