"""Exporta os 8 STL do CELEIRO, cada peca ja deitada na posicao de impressao."""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Matrix
import importlib; M = importlib.import_module(os.environ.get("MODELO", "celeiro"))

OUT = os.environ.get("SAIDA", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "stl") + "/")
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
parts = M.build()
M.add_joints(parts)
print("arestas abertas:", M.cleanup(parts))

N1 = Vector((M.N1[0], 0, M.N1[1])); N2 = Vector((M.N2[0], 0, M.N2[1]))
# direcao (no modelo montado) que deve ficar apoiada na mesa
DOWN = {"01_Base": Vector((0, 0, -1)),
        "02_Parede_Fundo": Vector((0, 1, 0)),      # face externa na mesa, furos/tabuas para cima
        "03_Parede_Esquerda": Vector((-1, 0, 0)),  # face externa na mesa
        "04_Fachada_Frontal": Vector((0, -1, 0)),  # face da frente na mesa
        "05_Cerca_Lateral": Vector((1, 0, 0)),     # face externa na mesa
        "06_Telhado_Esquerdo": -N1,                # face de baixo (furos) na mesa
        "07_Cumeeira_Curva": Vector((0, 0, -1)),   # arco para cima
        "08_Telhado_Direito": -N2}
NOMES = {"01_Base": "01_Base", "02_Parede_Fundo": "02_Parede_Fundo", "03_Parede_Esquerda": "03_Parede_Esquerda",
         "04_Fachada_Frontal": "04_Fachada_Frontal", "05_Cerca_Lateral": "05_Cerca_Lateral",
         "06_Telhado_Esquerdo": "06_Telhado_Esquerdo", "07_Cumeeira_Curva": "07_Cumeeira_Curva",
         "08_Telhado_Direito": "08_Telhado_Direito"}
rep = {}; MATS = {}
for k, o in parts.items():
    Mtot = Matrix.Identity(4)
    q = DOWN[k].normalized().rotation_difference(Vector((0, 0, -1)))
    o.data.transform(q.to_matrix().to_4x4()); Mtot = q.to_matrix().to_4x4() @ Mtot
    vs = [v.co for v in o.data.vertices]
    lo = Vector([min(v[i] for v in vs) for i in range(3)]); hi = Vector([max(v[i] for v in vs) for i in range(3)])
    size = hi - lo
    if size.y > size.x:   # eixo maior em X
        Rz = Matrix.Rotation(math.pi / 2, 4, 'Z'); o.data.transform(Rz); Mtot = Rz @ Mtot
        vs = [v.co for v in o.data.vertices]
        lo = Vector([min(v[i] for v in vs) for i in range(3)]); hi = Vector([max(v[i] for v in vs) for i in range(3)])
    c = (lo + hi) / 2
    Tr = Matrix.Translation(Vector((128 - c.x, 128 - c.y, -lo.z))); o.data.transform(Tr); Mtot = Tr @ Mtot
    MATS[k] = [list(r) for r in Mtot]
    o.location = (0, 0, 0)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    path = OUT + "Celeiro_" + NOMES[k] + ".stl"
    bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True, ascii_format=False, apply_modifiers=True)
    bm = bmesh.new(); bm.from_mesh(o.data)
    vs = [v.co for v in bm.verts]
    sz = [round(max(v[i] for v in vs) - min(v[i] for v in vs), 1) for i in range(3)]
    rep[k] = dict(tamanho_xyz_mm=sz, volume_cm3=round(bm.calc_volume() / 1000, 1),
                  abertas=sum(1 for e in bm.edges if not e.is_manifold), cabe_na_A1=max(sz[0], sz[1]) <= 250 and sz[2] <= 250)
    bm.free()

# reimporta cada STL para conferir
for k in parts:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.stl_import(filepath=OUT + "Celeiro_" + NOMES[k] + ".stl")
    o = bpy.context.selected_objects[0]
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    rep[k]["reimport_abertas"] = sum(1 for e in bm.edges if not e.is_manifold)
    rep[k]["reimport_tris"] = len(bm.faces)
    bm.free()
print(json.dumps(rep, indent=1, ensure_ascii=False))
json.dump(MATS, open(OUT + 'mats.json', 'w'))
