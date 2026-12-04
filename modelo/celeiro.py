"""CELEIRO - modelo parametrico em mm, dividido em pecas para impressao 3D."""
import math, json, sys
import bpy, bmesh
from mathutils import Vector

# ---------------- PARAMETROS (mm) ----------------
BASE = dict(x0=0, x1=200, y0=0, y1=130, h=6)
X_L, X_M, X_R = 5, 125, 195          # parede esq., divisao celeiro/alpendre, canto dir.
Y_F, Y_B = 5, 125                    # frente / fundo (faces externas)
Z0 = BASE["h"]
EAVE_L = 95                          # beiral esquerdo (topo parede)
RIDGE = (65, 150)                    # cumeeira teorica (antes do arredondamento)
EAVE_R = 70                          # beiral direito (alpendre)
TANG = 12                            # comprimento da curvatura em cada agua (mm)
ROOF_T = 4                           # espessura do telhado
OVH = 12                             # beiral (balanco lateral)
ROOF_Y = (-10, 135)                  # profundidade do telhado (balanco frente/fundo)
FRONT_T = 6                          # espessura da fachada frontal
WALL_T = 5
INS = 2.0            # recuo da parede esq. e da cerca (cria cantoneira e afasta furos da borda)
POST_C = 9.0         # largura dos postes de canto da fachada
SIDE_T = 5.0         # espessura da cerca lateral
MIN_WALL = 1.6       # parede minima em volta de furos (4 linhas de 0,4 mm)

def norm(v):
    l = math.hypot(*v); return (v[0]/l, v[1]/l)

A = (X_L, EAVE_L); R = RIDGE; C = (X_R, EAVE_R)
d1 = norm((A[0]-R[0], A[1]-R[1]))   # da cumeeira para a esquerda
d2 = norm((C[0]-R[0], C[1]-R[1]))   # da cumeeira para a direita
theta = math.acos(d1[0]*d2[0] + d1[1]*d2[1])
RAD = TANG * math.tan(theta/2)                      # raio da curvatura (face inferior)
bis = norm((d1[0]+d2[0], d1[1]+d2[1]))
dc = RAD / math.sin(theta/2)
CEN = (R[0]+bis[0]*dc, R[1]+bis[1]*dc)
T1 = (R[0]+d1[0]*TANG, R[1]+d1[1]*TANG)
T2 = (R[0]+d2[0]*TANG, R[1]+d2[1]*TANG)
a1 = math.atan2(T1[1]-CEN[1], T1[0]-CEN[0]); a2 = math.atan2(T2[1]-CEN[1], T2[0]-CEN[0])
APEX = (CEN[0], CEN[1]+RAD)

def arc(radius, n=28):
    return [(CEN[0]+radius*math.cos(a1+(a2-a1)*i/n), CEN[1]+radius*math.sin(a1+(a2-a1)*i/n)) for i in range(n+1)]

s1 = (R[1]-A[1])/(R[0]-A[0]); s2 = (R[1]-C[1])/(C[0]-R[0])
def under(x):
    """altura da face inferior do telhado em x"""
    if x <= T1[0]: return A[1] + s1*(x-A[0])
    if x >= T2[0]: return C[1] - s2*(x-C[0])
    return CEN[1] + math.sqrt(max(RAD**2-(x-CEN[0])**2, 0))

PL = (X_L-OVH, under(X_L-OVH)); PR = (X_R+OVH, under(X_R+OVH))
n1 = (-d1[1], d1[0]) if (-d1[1]*1 + d1[0]*0) else None
# normais "para cima" de cada agua
e1 = norm((R[0]-A[0], R[1]-A[1])); N1 = (-e1[1], e1[0])
e2 = norm((C[0]-R[0], C[1]-R[1])); N2 = (-e2[1], e2[0])
def off(p, n, d): return (p[0]+n[0]*d, p[1]+n[1]*d)

# ---------------- MALHAS ----------------
def prism(name, poly, axis, a0, a1_):
    """poly: lista 2D. axis 'y' -> poly em (x,z), extrusao em y; axis 'x' -> poly em (y,z)."""
    bm = bmesh.new()
    def P(u, v, w):
        return (u, w, v) if axis == 'y' else (w, u, v)
    vs0 = [bm.verts.new(P(u, v, a0)) for u, v in poly]
    vs1 = [bm.verts.new(P(u, v, a1_)) for u, v in poly]
    bm.faces.new(vs0); bm.faces.new(list(reversed(vs1)))
    n = len(poly)
    for i in range(n):
        j = (i+1) % n
        bm.faces.new([vs0[i], vs0[j], vs1[j], vs1[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    return ob

def box(name, x0, x1, y0, y1, z0, z1):
    return prism(name, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], 'y', y0, y1)

def join(obs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join(); obs[0].name = name; return obs[0]

def cut(target, cutters):
    c = join(cutters, target.name+"_cut") if len(cutters) > 1 else cutters[0]
    m = target.modifiers.new("bool", 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.object = c
    m.use_self = True
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(c, do_unlink=True)

def union(obs, name):
    base = obs[0]
    for o in obs[1:]:
        m = base.modifiers.new("u", 'BOOLEAN'); m.operation = 'UNION'; m.solver = 'EXACT'; m.object = o
        bpy.context.view_layer.objects.active = base
        bpy.ops.object.modifier_apply(modifier=m.name)
        bpy.data.objects.remove(o, do_unlink=True)
    base.name = name; return base

def strut(p, q, w):
    d = norm((q[0]-p[0], q[1]-p[1])); n = (-d[1]*w/2, d[0]*w/2)
    return [(p[0]+n[0], p[1]+n[1]), (p[0]-n[0], p[1]-n[1]), (q[0]-n[0], q[1]-n[1]), (q[0]+n[0], q[1]+n[1])]

GV, GW = 0.6, 0.8   # profundidade / largura dos sulcos das tabuas

def build():
    parts = {}
    # 1 BASE com tabuas do piso
    b = box("01_Base", BASE["x0"], BASE["x1"], BASE["y0"], BASE["y1"], 0, BASE["h"])
    cut(b, [box("g", x-GW/2, x+GW/2, 2, 128, Z0-GV, Z0+1) for x in range(10, 200, 10)])
    parts["01_Base"] = b

    # 2 PAREDE DE FUNDO (empena) - celeiro + alpendre
    und = [A, T1] + arc(RAD)[1:-1] + [T2, C]
    poly = [(X_L, Z0), (X_R, Z0)] + list(reversed(und))
    w = prism("02_Parede_Fundo", poly, 'y', Y_B-WALL_T, Y_B)
    cut(w, [box("g", x-GW/2, x+GW/2, Y_B-WALL_T-1, Y_B-WALL_T+GV, Z0+1, 170) for x in range(13, 192, 8)])
    cut(w, [box("g", x-GW/2, x+GW/2, Y_B-GV, Y_B+1, Z0+1, 170) for x in range(13, 192, 8)])          # v5: ripas na face externa
    parts["02_Parede_Fundo"] = w

    # 3 PAREDE LATERAL ESQUERDA
    xw0 = X_L + INS; xw1 = xw0 + WALL_T; ztop = under(xw0) - 0.2
    w = prism("03_Parede_Esquerda", [(Y_F+FRONT_T, Z0), (Y_B-WALL_T, Z0), (Y_B-WALL_T, ztop), (Y_F+FRONT_T, ztop)], 'x', xw0, xw1)
    cut(w, [prism("g", [(y-GW/2, Z0+1), (y+GW/2, Z0+1), (y+GW/2, 120), (y-GW/2, 120)], 'x', xw1-GV, xw1+1) for y in range(19, 120, 8)])
    cut(w, [prism("g", [(y-GW/2, Z0+1), (y+GW/2, Z0+1), (y+GW/2, 120), (y-GW/2, 120)], 'x', xw0-1, xw0+GV) for y in range(19, 120, 8)])   # v5: ripas na face externa
    parts["03_Parede_Esquerda"] = w

    # 4 FACHADA FRONTAL (portico + tesoura + cerca do alpendre) - peca unica, impressa deitada
    y0, y1 = Y_F, Y_F+FRONT_T
    pc = []
    for xa, xb in ((X_L, X_L+POST_C), (X_M-6, X_M), (X_R-POST_C, X_R)):
        pc.append(prism("p", [(xa, Z0), (xb, Z0), (xb, under(xb)-1), (xa, under(xa)-1)], 'y', y0, y1))
    # testeira (acompanha o telhado, inclusive a curvatura)
    bb_top = [A, T1] + arc(RAD)[1:-1] + [T2, C]
    bb_bot = [off(A, N1, -7), off(T1, N1, -7)] + arc(RAD-7)[1:-1] + [off(T2, N2, -7), off(C, N2, -7)]
    pc.append(prism("bb", bb_top + list(reversed(bb_bot)), 'y', y0, y1))
    pc.append(box("tie", X_L+POST_C-0.5, X_M-5.5, y0, y1, EAVE_L-7, EAVE_L))
    kx = APEX[0]
    pc.append(box("king", kx-3, kx+3, y0, y1, EAVE_L-1, APEX[1]-3))
    for xs in (kx-30, kx+30):
        pc.append(prism("st", strut((kx, EAVE_L-2), (xs, under(xs)-3), 5), 'y', y0, y1))
    for zr in (18, 33, 48):
        pc.append(box("rail", X_M-1, X_R-POST_C+1, Y_F, Y_F+4, zr, zr+6))
    parts["04_Fachada_Frontal"] = union(pc, "04_Fachada_Frontal")

    # 5 CERCA LATERAL DIREITA (alpendre)
    pc = []
    ya, yb = Y_F+FRONT_T, Y_B-WALL_T
    xf1 = X_R - INS; xf0 = xf1 - SIDE_T
    pc.append(box("post", xf0, xf1, (ya+yb)/2-3, (ya+yb)/2+3, Z0, EAVE_R))
    pc.append(box("top", xf0, xf1, ya, yb, EAVE_R-6, EAVE_R))
    for zr in (18, 33, 48):
        pc.append(box("rail", xf0, xf1, ya, yb, zr, zr+6))
    parts["05_Cerca_Lateral"] = union(pc, "05_Cerca_Lateral")

    # 6/7/8 TELHADO: agua esquerda + cumeeira curva + agua direita
    def grooves_line(top_pts, normals):
        cs = []
        if len(top_pts) == 2:   # estende alem das pontas p/ evitar faces coplanares
            (ax_, az_), (bx_, bz_) = top_pts; dd = norm((bx_-ax_, bz_-az_))
            top_pts = [(ax_-dd[0]*2, az_-dd[1]*2), (bx_+dd[0]*2, bz_+dd[1]*2)]
        lo = [off(p, n, -GV) for p, n in zip(top_pts, normals)]
        hi = [off(p, n, 1.5) for p, n in zip(top_pts, normals)]
        band = lo + list(reversed(hi))
        for y in range(-5, 135, 10):
            cs.append(prism("g", band, 'y', y-GW/2, y+GW/2))
        return cs
    # agua esquerda
    poly = [PL, T1, off(T1, N1, ROOF_T), off(PL, N1, ROOF_T)]
    r = prism("06_Telhado_Esquerdo", poly, 'y', *ROOF_Y)
    cut(r, grooves_line([off(PL, N1, ROOF_T), off(T1, N1, ROOF_T)], [N1, N1]))
    parts["06_Telhado_Esquerdo"] = r
    # cumeeira curva (a curvatura pedida)
    inner = arc(RAD); outer = arc(RAD+ROOF_T)
    r = prism("07_Cumeeira_Curva", inner + list(reversed(outer)), 'y', *ROOF_Y)
    rad_n = [norm((p[0]-CEN[0], p[1]-CEN[1])) for p in outer]
    cut(r, grooves_line(outer, rad_n))
    parts["07_Cumeeira_Curva"] = r
    # agua direita
    poly = [T2, PR, off(PR, N2, ROOF_T), off(T2, N2, ROOF_T)]
    r = prism("08_Telhado_Direito", poly, 'y', *ROOF_Y)
    cut(r, grooves_line([off(T2, N2, ROOF_T), off(PR, N2, ROOF_T)], [N2, N2]))
    parts["08_Telhado_Direito"] = r
    return parts

def info():
    return dict(theta=math.degrees(theta), RAD=RAD, APEX=APEX, T1=T1, T2=T2, CEN=CEN,
                pitch_left=math.degrees(math.atan(s1)), pitch_right=math.degrees(math.atan(s2)),
                PL=PL, PR=PR, top_apex=APEX[1]+ROOF_T)

if __name__ == "__main__":
    print(json.dumps(info(), indent=1))

# ================= ENCAIXES: PINOS QUADRADOS =================
FOLGA = 0.16          # folga por lado (furo = pino + 0,32 mm)
CH_PIN = 0.5          # chanfro 45 graus na ponta do pino (entrada guiada)
CH_HOLE = 0.4         # chanfro 45 graus na boca do furo (absorve pe-de-elefante)
ROOF_PIN_L = 2.5      # v5: pinos do telhado/cumeeira (era 2.0)
EXTRA = 0.5           # furo mais profundo que o pino
P_L, P_S = 4.0, 3.0   # pino grande (postes) e pino padrao

def obox(name, p, d, side, length, start=0.0):
    """caixa de secao quadrada 'side', do ponto p ao longo da direcao d."""
    d = Vector(d).normalized(); p = Vector(p)
    ref = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    v = d.cross(ref).normalized(); w = d.cross(v).normalized(); h = side / 2
    bm = bmesh.new()
    for s in (start, start + length):
        for a in (-h, h):
            for b in (-h, h):
                bm.verts.new(p + d * s + v * a + w * b)
    bmesh.ops.convex_hull(bm, input=bm.verts)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    return ob

def frustum(name, p, d, sections):
    """solido convexo com secoes quadradas: sections = [(s, lado), ...] ao longo de d."""
    d = Vector(d).normalized(); p = Vector(p)
    ref = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    v = d.cross(ref).normalized(); w = d.cross(v).normalized()
    bm = bmesh.new()
    for s_, side in sections:
        h = side / 2
        for a in (-h, h):
            for b in (-h, h):
                bm.verts.new(p + d * s_ + v * a + w * b)
    bmesh.ops.convex_hull(bm, input=bm.verts)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    return ob

def pin_obj(name, p, d, side, L):
    # corpo reto + ponta chanfrada (piramide truncada)
    return frustum(name, p, d, [(-0.3, side), (L - CH_PIN, side), (L, side - 2 * CH_PIN)])

def hole_obj(name, p, d, side, L):
    """furo = corpo reto (secao constante) + chanfro curto so na boca.
    Sao dois solidos convexos separados (o casco convexo unico virava um funil)."""
    hs = side + 2 * FOLGA
    body = frustum(name + "_corpo", p, d, [(-0.3, hs), (L + EXTRA, hs)])
    mouth = frustum(name + "_boca", p, d, [(-0.6, hs + 2 * (CH_HOLE + 0.6)), (CH_HOLE, hs)])
    return [body, mouth]

def joints_spec():
    """lista de encaixes: (peca_com_pino, peca_com_furo, ponto, direcao, lado, comprimento)"""
    J = []
    yb = Y_B - WALL_T / 2; yf = Y_F + FRONT_T / 2; xl = X_L + INS + WALL_T / 2; xc = X_R - INS - SIDE_T / 2
    down = (0, 0, -1)
    # paredes -> base
    for x in (20, 65, 110, 150, 182):
        J.append(("02_Parede_Fundo", "01_Base", (x, yb, Z0), down, P_S, 4))
    for y in (35, 95):
        J.append(("03_Parede_Esquerda", "01_Base", (xl, y, Z0), down, P_S, 4))
    for x in (X_L + POST_C / 2, X_M - 3, X_R - POST_C / 2):
        J.append(("04_Fachada_Frontal", "01_Base", (x, yf, Z0), down, P_L, 4))
    ym = (Y_F + FRONT_T + Y_B - WALL_T) / 2
    J.append(("05_Cerca_Lateral", "01_Base", (xc, ym, Z0), down, P_L, 4))
    # parede esquerda -> poste frontal e parede de fundo
    for z in (30, 70):
        J.append(("03_Parede_Esquerda", "04_Fachada_Frontal", (xl, Y_F + FRONT_T, z), (0, -1, 0), P_S, 2.5))
        J.append(("03_Parede_Esquerda", "02_Parede_Fundo", (xl, Y_B - WALL_T, z), (0, 1, 0), P_S, 2.5))
    # cerca lateral -> poste frontal direito e parede de fundo
    # 4 travessas (3 trilhos + viga superior), pinos nas duas pontas de cada uma
    trav = [(xc, z + 3) for z in (18, 33, 48)] + [(xc, EAVE_R - 3)]
    for x, z in trav:
        J.append(("05_Cerca_Lateral", "04_Fachada_Frontal", (x, Y_F + FRONT_T, z), (0, -1, 0), P_S, 2.5))
        J.append(("05_Cerca_Lateral", "02_Parede_Fundo", (x, Y_B - WALL_T, z), (0, 1, 0), P_S, 2.5))
    # paredes (topo) -> telhado: pinos perpendiculares a cada agua
    roof = [("06_Telhado_Esquerdo", 30, N1), ("08_Telhado_Direito", 110, N2), ("08_Telhado_Direito", 165, N2)]
    for piece, x, n in roof:
        for y, wall in ((yf, "04_Fachada_Frontal"), (yb, "02_Parede_Fundo")):
            J.append((wall, piece, (x, y, under(x)), (n[0], 0, n[1]), P_S, ROOF_PIN_L))
    for y, wall in ((yf, "04_Fachada_Frontal"), (yb, "02_Parede_Fundo")):
        J.append((wall, "07_Cumeeira_Curva", (APEX[0], y, APEX[1]), (0, 0, 1), P_S, ROOF_PIN_L))
    return J

def add_joints(parts, keep_pins_separate=False):
    J = joints_spec()
    holes = {}; pins = {}
    for i, (pm, pf, p, d, side, L) in enumerate(J):
        pins.setdefault(pm, []).append(pin_obj("pin%d" % i, p, d, side, L))
        holes.setdefault(pf, []).extend(hole_obj("hole%d" % i, p, d, side, L))
    for k, hs in holes.items():
        bm = bmesh.new(); bm.from_mesh(parts[k].data)
        bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(parts[k].data); bm.free()
        cut(parts[k], hs)
    if keep_pins_separate:
        return pins
    for k, ps in pins.items():
        parts[k] = union([parts[k]] + ps, k)
    return {}

def cleanup(parts):
    """funde vertices coincidentes e corrige normais (resolve juncoes em T do booleano)."""
    rep = {}
    for k, o in parts.items():
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=0.001)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        rep[k] = sum(1 for e in bm.edges if not e.is_manifold)
        bm.to_mesh(o.data); bm.free()
    return rep
