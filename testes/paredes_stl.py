import sys, json; import os; RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(RAIZ, "modelo")); sys.path.insert(0, os.path.join(RAIZ, "testes"))
import bpy
from mathutils import Matrix
import checar_paredes as C, celeiro as M
D = os.path.join(RAIZ, "stl") + "/"
MATS = json.load(open(os.path.join(RAIZ, "stl", "mats.json")))
bpy.ops.wm.read_factory_settings(use_empty=True)
objs = {}
for k, m in MATS.items():
    bpy.ops.wm.stl_import(filepath=D + "Celeiro_" + k + ".stl"); o = bpy.context.selected_objects[0]
    o.data.transform(Matrix(m).inverted()); objs[k] = o
r = C.run(objs)
import collections
agg = collections.defaultdict(list)
for x in r: agg[(x["pino"], x["furo"])].append((x["parede_min"], x["fundo"]))
for k, v in agg.items(): print("   %-20s -> %-20s parede min %.2f  fundo min %.2f" % (k[0], k[1], min(a for a, b in v), min(b for a, b in v)))
print("PAREDES (STL): menor parede", min(x["parede_min"] for x in r), "| menor fundo", min(x["fundo"] for x in r), "| furos abaixo de 1,6 mm:", sum(x["parede_min"] < 1.6 for x in r))
