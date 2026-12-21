"""Kit low-poly para decor de Cannons (Blender headless).

Se modela en coordenadas de Unity (x, y arriba, z): asi las piezas del muelle salen ya en su lugar de Game.
El color sale de la paleta 8x8 de CatBorg (K4DvOYlE.png): cada cara apunta su UV al centro de una celda y
reusa el material del pack, o sea que no agrega texturas al build.
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

# celda (columna, fila desde arriba) de la paleta
DARK, BROWN, WOOD, TAN = (7, 4), (6, 4), (5, 4), (4, 4)
WARM, OAK, PALE, CREAM = (7, 3), (6, 3), (5, 3), (4, 3)
ROPE, YELLOW, ORANGE = (4, 2), (0, 3), (1, 3)

WHITE, SILVER, GREY, STONE, SLATE, BLACK = (0, 0), (2, 0), (3, 0), (4, 0), (5, 0), (7, 0)
RED, DEEPRED, BLUE, NAVY = (2, 2), (3, 2), (2, 1), (3, 1)
LIME, GREEN, LEAF = (5, 1), (6, 1), (7, 1)
GOLD, MUSTARD, CLAY, RUST = (6, 2), (7, 2), (3, 4), (3, 3)
LINEN = (4, 2)
IRON = (6, 0)

rng = random.Random(7)


def to_blender(v):
    # OBJ export (-Z adelante, Y arriba) + Unity que invierte X = vuelve a (x, y, z) de Unity
    return Vector((-v[0], -v[2], v[1]))


class Model:
    """Acumula piezas con color de paleta; build() crea el objeto de Blender."""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.part = self.bm.verts.layers.int.new("part")   # ver mark()
        self.parts = 0

    def paint(self, faces, color):
        u, v = (color[0] + .5) / 8, 1 - (color[1] + .5) / 8
        for f in faces:
            for loop in f.loops:
                loop[self.uv].uv = (u, v)

    def mesh(self, verts, faces, color, matrix=None):
        vs = [self.bm.verts.new(matrix @ Vector(v) if matrix else Vector(v)) for v in verts]
        fs = [self.bm.faces.new([vs[i] for i in f]) for f in faces]
        self.paint(fs, color)
        return fs

    def box(self, center, size, color, yaw=0, pitch=0, roll=0, chamfer=.012, edge=None, jitter=0., taper=1.):
        """Caja biselada; edge = color del bisel (canto gastado). yaw/pitch/roll en grados."""
        m = Matrix.Translation(Vector(center)) @ Euler(
            (math.radians(pitch), math.radians(yaw), math.radians(roll)), 'ZXY').to_matrix().to_4x4()
        sx, sy, sz = (s / 2 for s in size)
        verts = []
        for y in (-sy, sy):
            t = taper if y > 0 else 1.
            for x, z in ((-sx, -sz), (sx, -sz), (sx, sz), (-sx, sz)):
                verts.append((x * t + rng.uniform(-jitter, jitter), y + rng.uniform(-jitter, jitter) * .4,
                              z * t + rng.uniform(-jitter, jitter)))
        fs = self.mesh(verts, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)],
                       color, m)
        if chamfer:
            edges = list({e for f in fs for e in f.edges})
            res = bmesh.ops.bevel(self.bm, geom=edges, offset=chamfer, segments=1, affect='EDGES', clamp_overlap=True)
            self.paint(res['faces'], edge or color)

    def tube(self, points, radius, color, sides=6, caps=True, cap_color=None, twist=0.):
        """Tubo por una lista de puntos; radius numero o lista (uno por punto)."""
        pts = [Vector(p) for p in points]
        radii = radius if isinstance(radius, (list, tuple)) else [radius] * len(pts)
        rings, normal = [], None
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            if normal is None:
                normal = d.orthogonal().normalized()
            normal = (normal - d * normal.dot(d)).normalized()  # sin torsion entre anillos
            side = d.cross(normal)
            rings.append([self.bm.verts.new(p + (normal * math.cos(a) + side * math.sin(a)) * radii[i])
                          for a in (2 * math.pi * k / sides + twist for k in range(sides))])
        fs = [self.bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
              for a, b in zip(rings, rings[1:]) for k in range(sides)]
        self.paint(fs, color)
        if caps:
            self.paint([self.bm.faces.new(rings[0]), self.bm.faces.new(rings[-1])], cap_color or color)

    def log(self, base, height, radius, color=BROWN, top=OAK, lean=.02, sides=8):
        """Poste de madera: irregular, un poco inclinado, corte superior claro."""
        x, y, z = base
        dx, dz = rng.uniform(-lean, lean), rng.uniform(-lean, lean)
        pts, rad = [], []
        for t, r in ((0, 1.08), (.45, .95), (.9, 1.0), (.97, .98), (1, .8)):
            pts.append((x + dx * t, y + height * t, z + dz * t))
            rad.append(radius * r * rng.uniform(.96, 1.04))
        self.tube(pts, rad, color, sides=sides, cap_color=top, twist=rng.random())
        return Vector(pts[-1])

    def wrap(self, center, radius, turns=3, thick=.016, color=ROPE):
        """Vueltas de cuerda alrededor de un poste vertical."""
        n = 10 * turns
        self.tube([(center[0] + math.cos(2 * math.pi * k / 10) * radius, center[1] + thick * 1.7 * k / 10,
                    center[2] + math.sin(2 * math.pi * k / 10) * radius) for k in range(n + 1)], thick, color, sides=5)

    def sag(self, a, b, drop, thick=.012, color=ROPE, steps=10):
        """Cuerda colgando entre dos puntos."""
        a, b = Vector(a), Vector(b)
        self.tube([a.lerp(b, t) - Vector((0, drop * 4 * t * (1 - t), 0)) for t in (i / steps for i in range(steps + 1))],
                  thick, color, sides=5)

    def coil(self, center, radius=.11, turns=4, thick=.018, color=ROPE):
        """Rollo de cuerda sobre el piso."""
        pts = []
        for k in range(turns * 10 + 1):
            t = k / (turns * 10)
            r = radius * (1 - .25 * t) + .008 * math.sin(k * 1.7)
            pts.append((center[0] + math.cos(2 * math.pi * k / 10) * r, center[1] + thick + thick * 1.5 * turns * t,
                        center[2] + math.sin(2 * math.pi * k / 10) * r))
        pts.insert(0, (center[0] + radius * 1.5, center[1] + thick, center[2] - radius * .9))
        self.tube(pts, thick, color, sides=5)

    def mark(self):
        """Punto de partida de una sub-pieza: pasarlo a transform_from para moverla/rotarla entera."""
        # Sello por vertice y no indice: el bisel borra vertices y Blender reusa esos lugares para los nuevos,
        # asi que "del indice N en adelante" mezclaba piezas viejas con la nueva.
        self.parts += 1
        for v in self.bm.verts:
            if v[self.part] == 0:
                v[self.part] = self.parts
        return self.parts

    def transform_from(self, start, matrix):
        """Aplica matrix a todo lo agregado desde mark() (sillas volcadas, piezas armadas en el origen)."""
        for v in self.bm.verts:
            if v[self.part] == 0 or v[self.part] > start:
                v.co = matrix @ v.co

    def fix_inside_out(self):
        """Da vuelta las piezas cerradas que quedaron al reves (volumen negativo): recalc_face_normals adivina y
        falla con algunas formas (montones, piezas torneadas), y Unity no dibuja la cara de atras."""
        seen = set()
        for first in self.bm.faces:
            if first in seen:
                continue
            seen.add(first)
            piece, closed, volume = [first], True, 0.
            for f in piece:                        # la lista crece mientras se recorre: caras vecinas de la pieza
                for e in f.edges:
                    closed &= len(e.link_faces) == 2
                    for g in e.link_faces:
                        if g not in seen:
                            seen.add(g)
                            piece.append(g)
                a = f.verts[0].co
                volume += sum(a.dot(b.co.cross(c.co)) for b, c in zip(f.verts[1:], f.verts[2:]))
            if closed and volume < 0:
                bmesh.ops.reverse_faces(self.bm, faces=piece)

    def build(self):
        for v in self.bm.verts:
            v.co = to_blender(v.co)
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        self.fix_inside_out()
        me = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(me)
        me.materials.append(palette_material())
        obj = bpy.data.objects.new(self.name, me)
        bpy.context.collection.objects.link(obj)
        print(f"[ok] {self.name}: {sum(len(p.vertices) - 2 for p in me.polygons)} tris")
        return obj


def ball(m, c, r, color, squash=1.):
    """Fruta: esfera facetada barata."""
    m.tube([(c[0], c[1] + r * squash * y, c[2]) for y in (-.95, -.45, .45, .95)],
           [r * .35, r * .95, r * .95, r * .35], color, sides=6, twist=rng.random())


def lathe(m, c, profile, color, sides=10, cap=None):
    """Pieza torneada: profile = [(radio, altura), ...] desde abajo."""
    m.tube([(c[0], c[1] + y, c[2]) for _, y in profile], [r for r, _ in profile], color, sides=sides, cap_color=cap)


def hoop_k(t):
    """Panza del barril: radio relativo en t (-.5 tapa .. .5 tapa)."""
    return 1 - .56 * t * t


def cask(m, c, axis, length, r, wood=WOOD, hoop=IRON, head=OAK, hoops=(-.42, -.2, .2, .42), sides=12):
    """Barrica con panza y flejes, a lo largo de axis (cualquier direccion); c = centro."""
    ax, C = Vector(axis).normalized(), Vector(c)
    ts = (-.5, -.45, -.3, -.12, .12, .3, .45, .5)
    m.tube([C + ax * t * length for t in ts], [r * hoop_k(t) for t in ts], wood, sides=sides, cap_color=head)
    for t in hoops:
        m.tube([C + ax * (t - .022) * length, C + ax * (t + .022) * length], r * hoop_k(t) + .009, hoop, sides=sides, caps=False)


def chalk_x(m, c, size, yaw=0):
    """Marca de tiza en la tapa de una barrica que mira a +z (girada yaw)."""
    for roll in (40, -40):
        m.box(c, (size, size * .16, .01), WHITE, yaw=yaw, roll=roll, chamfer=0)


def clinker_hull(m, strake_colors):
    """Casco de bote de tingladillo (tablas solapadas), proa hacia +z, largo 1.7, quilla en y=0; un color por traca
    (de abajo a arriba). Devuelve section(t) -> (z, media manga, borda, quilla) con t 0 popa .. 1 proa."""
    n = 12
    def section(t):                       # t 0 popa .. 1 proa
        z = -.8 + 1.65 * t
        half = .34 * (1 - max(0, (t - .45) / .55) ** 2.1) * (.78 + .22 * min(1, t / .35))
        sheer = .34 + .17 * max(0, t - .4) ** 1.5 * 2 + .05 * (1 - t) ** 2
        keel = .0 + .16 * max(0, (t - .72) / .28) ** 2
        return z, max(half, .012), sheer, keel
    strakes = len(strake_colors)
    for side in (-1, 1):
        for s in range(strakes):
            a0, a1 = s / strakes, (s + 1) / strakes
            rows = []
            for i in range(n + 1):
                z, half, sheer, keel = section(i / n)
                def pt(a, out):
                    ang = a * math.pi / 2
                    return (side * (math.sin(ang) ** .8 * half + out), keel + (sheer - keel) * (1 - math.cos(ang)) ** .85, z)
                o = .012 * min(1, half / .08)
                rows.append([pt(a0, o + .006), pt(a1, o), pt(a1, o - .022), pt(a0, o - .016)])
            verts = [v for r in rows for v in r]
            faces = [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for i in range(n) for k in range(4)]
            faces += [(0, 1, 2, 3), tuple(n * 4 + k for k in (3, 2, 1, 0))]
            m.mesh(verts, faces, strake_colors[s])
        # borda
        rail = []
        for i in range(n + 1):
            z, half, sheer, _ = section(i / n)
            rail.append((side * half, sheer + .008, z))
        m.tube(rail, .021, OAK, sides=5)
    # espejo de popa, roda de proa y quilla
    z, half, sheer, keel = section(0)
    ring = [(math.sin(a * math.pi / 2) ** .8 * half, keel + (sheer - keel) * (1 - math.cos(a * math.pi / 2)) ** .85) for a in (0, .25, .5, .75, 1)]
    prof = [(x, y) for x, y in reversed(ring)] + [(-x, y) for x, y in ring[1:]]
    k = len(prof)
    m.mesh([(x, y, z + d) for d in (-.025, .02) for x, y in prof],
           [tuple(range(k)), tuple(reversed(range(k, 2 * k)))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)], WARM)
    m.tube([(0, -.02, -.8), (0, -.02, .35), (0, .05, .62), (0, .2, .83), (0, .56, .9)], [.024, .024, .026, .028, .022], BROWN, sides=5, cap_color=OAK)
    return section


def sheet(m, f, nu, nv, color, thick=.012):
    """Tela con dos caras: f(u, v) -> punto, u y v de 0 a 1; color fijo o funcion (iu, iv) -> color (rayas).
    Va como lamina cerrada porque Unity no dibuja la cara de atras."""
    P = [[Vector(f(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]

    def normal(i, j):
        du = P[min(i + 1, nu)][j] - P[max(i - 1, 0)][j]
        dv = P[i][min(j + 1, nv)] - P[i][max(j - 1, 0)]
        n = du.cross(dv)
        return n.normalized() if n.length > 1e-9 else Vector((0, 1, 0))

    top, low = ([[m.bm.verts.new(P[i][j] + normal(i, j) * s * thick / 2) for j in range(nv + 1)]
                 for i in range(nu + 1)] for s in (1, -1))
    pick = color if callable(color) else lambda i, j: color
    for i in range(nu):
        for j in range(nv):
            for g in (top, low):
                m.paint([m.bm.faces.new((g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]))], pick(i, j))
        for j in (0, nv):
            m.paint([m.bm.faces.new((top[i][j], top[i + 1][j], low[i + 1][j], low[i][j]))], pick(i, min(j, nv - 1)))
    for j in range(nv):
        for i in (0, nu):
            m.paint([m.bm.faces.new((top[i][j], top[i][j + 1], low[i][j + 1], low[i][j]))], pick(min(i, nu - 1), j))


def at(x, y, z, yaw=0, pitch=0, roll=0):
    """Matriz de lugar (grados) para transform_from."""
    return Matrix.Translation(Vector((x, y, z))) @ Euler(
        (math.radians(pitch), math.radians(yaw), math.radians(roll)), 'ZXY').to_matrix().to_4x4()


def prism(m, pts, z0, z1, color, matrix=None, bevel=0.):
    """Poligono plano (x, y) con espesor: emblemas, siluetas, culatas. matrix lo ubica (ver at)."""
    k = len(pts)
    fs = m.mesh([(x, y, z) for z in (z0, z1) for x, y in pts],
                [tuple(reversed(range(k))), tuple(range(k, 2 * k))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)],
                color, matrix)
    if bevel:
        res = bmesh.ops.bevel(m.bm, geom=list({e for f in fs for e in f.edges}), offset=bevel, segments=1,
                              affect='EDGES', clamp_overlap=True)
        m.paint(res['faces'], color)


def carve(m, cutter):
    """Resta cutter (Model) de m y devuelve el objeto; las caras cortadas quedan con el color del cutter.
    Los dos se construyen aca: no llamar build() antes."""
    obj, tool = m.build(), cutter.build()
    mod = obj.modifiers.new("cut", 'BOOLEAN')
    mod.operation, mod.solver, mod.object = 'DIFFERENCE', 'EXACT', tool
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier="cut")
    bpy.data.objects.remove(tool)
    return obj


def oval(cx, cy, rx, ry, n=10):
    return [(cx + rx * math.cos(2 * math.pi * k / n), cy + ry * math.sin(2 * math.pi * k / n)) for k in range(n)]


def skull(m, matrix, s, bones=True):
    """Calavera de la flota mirando a +z, alto ~s, centrada en matrix."""
    start = m.mark()
    if bones:
        for roll in (32, -32):
            m.box((0, -.18 * s, .004), (1.5 * s, .13 * s, .008), CREAM, roll=roll, chamfer=0)
            a = math.radians(roll)
            for e in (-1, 1):
                for q in (-1, 1):              # nudillos del hueso
                    x, y = e * .75 * s, q * .07 * s
                    prism(m, oval(x * math.cos(a) - y * math.sin(a), -.18 * s + x * math.sin(a) + y * math.cos(a), .09 * s, .09 * s, 6), 0, .01, CREAM)
    prism(m, [(x * s, y * s) for x, y in ((-.22, -.42), (.22, -.42), (.25, -.1), (-.25, -.1))], .004, .018, WHITE)
    prism(m, oval(0, .12 * s, .42 * s, .36 * s, 12), .006, .02, WHITE)
    for e in (-1, 1):
        prism(m, oval(e * .17 * s, .06 * s, .115 * s, .12 * s, 7), .012, .026, BLACK)
        m.box((e * .075 * s, -.33 * s, .016), (.025 * s, .15 * s, .016), BLACK, chamfer=0)
    prism(m, [(-.05 * s, -.14 * s), (.05 * s, -.14 * s), (0, -.04 * s)], .012, .026, BLACK)
    m.transform_from(start, matrix)


def cutlass(m, matrix, long=.62):
    """Sable de abordaje: punta hacia +y, filo hacia +x, empunadura en el origen."""
    start = m.mark()
    n, spine, edge = 6, [], []
    for i in range(n + 1):
        t = i / n
        bend = .1 * t * t
        wide = .05 + .02 * math.sin(t * math.pi) if t < .99 else .004
        spine.append((bend - .025, .08 + long * t))
        edge.append((bend - .025 + wide, .08 + long * t * (.97 if t > .9 else 1)))
    for i in range(n):
        prism(m, [spine[i], edge[i], edge[i + 1], spine[i + 1]], -.007, .007, SILVER)
    m.box((0, .07, 0), (.14, .025, .05), GOLD, chamfer=.005)
    m.tube([(0, -.06, 0), (0, .07, 0)], .018, DARK, sides=6)
    m.tube([(.06, .07, 0), (.075, .0, 0), (.04, -.06, 0), (0, -.07, 0)], .009, GOLD, sides=4)   # guarda
    m.transform_from(start, matrix)


def powder_keg(m, c, axis=(0, 1, 0), length=.36, r=.14):
    """Barril de polvora: negro con fleje rojo."""
    cask(m, c, axis, length, r, wood=IRON, hoop=DEEPRED, head=WOOD, hoops=(-.4, -.16, .16, .4), sides=10)


def hanging_lantern(m, g, top, drop=.22):
    """Farol colgado de un punto: cadena, techo y base de hierro en m; vidrio en g (brilla)."""
    t = Vector(top)
    m.tube([t, t - Vector((0, drop, 0))], .006, IRON, sides=4)
    c = t - Vector((0, drop + .09, 0))
    lathe(m, (c.x, c.y + .07, c.z), [(.075, 0), (.02, .05)], IRON, sides=6)
    lathe(m, (c.x, c.y - .09, c.z), [(.07, 0), (.07, .02)], IRON, sides=6)
    for k in range(4):                         # montantes
        a = math.pi / 4 + k * math.pi / 2
        m.box((c.x + math.cos(a) * .055, c.y - .01, c.z + math.sin(a) * .055), (.012, .16, .012), IRON, chamfer=0)
    g.box((c.x, c.y - .01, c.z), (.085, .14, .085), YELLOW, chamfer=0)


def shed_roof(m, w, front_z, back_z, low, high):
    """Tejado de tablas a un agua: bajo al frente (+z), alto atras."""
    rows = 6
    slope = math.degrees(math.atan2(high - low, front_z - back_z))
    for row in range(rows):
        t = row / (rows - 1)
        x = -w / 2 - .12
        while x < w / 2 + .08:
            tw = rng.uniform(.15, .23)
            m.box((x + tw / 2, low + .03 + t * (high - low), front_z + .06 - t * (front_z - back_z)), (tw - .012, .03, .24),
                  rng.choice([WOOD, WARM, BROWN, OAK]), pitch=slope + rng.uniform(-2, 2), roll=rng.uniform(-1.5, 1.5), chamfer=.006, edge=OAK)
            x += tw


def plank_wall(m, w, z, height, y0=-.05):
    """Pared de tablas verticales de ancho w en el plano z."""
    x = -w / 2 + .04
    while x < w / 2 - .06:
        tw = rng.uniform(.13, .19)
        m.box((x + tw / 2, y0 + height / 2 + rng.uniform(-.02, .02), z), (tw - .01, height, .03), rng.choice([WOOD, WARM, BROWN, TAN]), chamfer=.006, edge=OAK)
        x += tw


def plank_deck(m, x0, x1, z0, z1, top, steps_x):
    """Muelle de tablones en la orilla (coordenadas de Game, z1 < z0 = lado del mar): vigas, pilotes al mar
    (algunos con cuerda) y dos escalones a la arena centrados en steps_x."""
    x = x0
    while x < x1:                             # tablones de la arena al mar
        tw = min(rng.uniform(.14, .19), x1 - x)
        m.box((x + tw / 2, top - .03 + rng.uniform(-.006, .006), (z0 + z1) / 2 + rng.uniform(-.03, .03)), (tw - .014, .05, z0 - z1 + .06),
              rng.choice([WOOD, WARM, BROWN, TAN, WOOD]), roll=rng.uniform(-.8, .8), chamfer=.008, edge=OAK)
        x += tw
    for z in (z0 - .1, (z0 + z1) / 2, z1 + .1):
        m.box(((x0 + x1) / 2, top - .11, z), (x1 - x0, .1, .1), DARK, chamfer=.01, edge=BROWN)
    m.box(((x0 + x1) / 2, top - .09, z1 - .02), (x1 - x0 + .04, .14, .04), BROWN, chamfer=.008, edge=OAK)   # cantonera al mar
    m.box((x0 - .02, top - .09, (z0 + z1) / 2), (.04, .14, z0 - z1 + .04), BROWN, chamfer=.008, edge=OAK)
    x = x0 + .1
    while x < x1:                             # pilotes al mar (asoman como bitas)
        post = m.log((x, .25, z1 - .02), top - .25 + .14, .055, lean=.01, sides=7)
        if rng.random() < .4:
            m.wrap((post.x, post.y - .1, post.z), .062, turns=2)
        x += rng.uniform(.55, .7)
    for x in (x0 + .1, x1 - .1):
        for z in (z0 - .05, (z0 + z1) / 2):
            m.log((x, .4, z), top - .45, .05, lean=0, sides=6)
    for k in range(2):                        # escalones a la arena
        m.box((steps_x, top - .09 - k * .09, z0 + .13 + k * .17), (.8, .05, .19), rng.choice([WOOD, WARM]), chamfer=.008, edge=OAK)
        for s in (-1, 1):
            m.box((steps_x + s * .38, top - .14 - k * .09, z0 + .13 + k * .17), (.04, .1, .19), BROWN, chamfer=.006)


def stone_quay(m, x0, x1, z0, z1, top, stones):
    """Plataforma de losas con muro hacia el mar (coordenadas de Game; z1 < z0). Devuelve el z real del borde."""
    z, row = z0, 0
    while z > z1 + .05:                    # losas
        d = rng.uniform(.27, .34)
        x = x0 - (.18 if row % 2 else 0)
        while x < x1 - .1:
            w = min(rng.uniform(.34, .58), x1 - x + .06)
            left = max(x, x0)
            m.box(((left + x + w) / 2, top - .06 + rng.uniform(-.01, .01), z - d / 2), (x + w - left - .016, .12, d - .016), rng.choice(stones),
                  chamfer=.016, edge=GREY, jitter=.006, pitch=rng.uniform(-.6, .6), roll=rng.uniform(-.6, .6))
            x += w
        z -= d
        row += 1
    end = z
    for course in range(3):                 # muro que se ve del lado del mar y de los extremos
        y = top - .2 - course * .17
        shade = [STONE, SLATE, SLATE] if course < 2 else [SLATE, (6, 0)]
        x = x0
        while x < x1 - .12:
            w = min(rng.uniform(.28, .46), x1 - x)
            m.box((x + w / 2, y, end + .13), (w - .012, .16, .26), rng.choice(shade), chamfer=.014, edge=GREY, jitter=.008)
            x += w
        for xe in (x0 + .12, x1 - .05):
            zz = z0 - .02
            while zz > end + .25:
                w = rng.uniform(.26, .4)
                m.box((xe, y, zz - w / 2), (.25, .16, w - .012), rng.choice(shade), chamfer=.014, edge=GREY, jitter=.008)
                zz -= w
    return end


def palette_material():
    mat = bpy.data.materials.get("Palette")
    if mat:
        return mat
    mat = bpy.data.materials.new("Palette")
    mat.use_nodes = True
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(PALETTE_PNG)
    tex.interpolation = 'Closest'
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = .9
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PALETTE_PNG = os.path.join(ROOT, "Assets/Scenes/CatBorg Studio/3D Pirates Lowpoly Pack/Textures/K4DvOYlE.png")
# LOWPOLY_OUT: exportar a otra carpeta para probar sin tocar Assets
OUT = os.environ.get("LOWPOLY_OUT") or os.path.join(ROOT, "Assets/Scenarios/Models")


def export(path, objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.ops.wm.obj_export(filepath=path, export_selected_objects=True, export_materials=False,
                          export_uv=True, export_object_groups=True, export_normals=True, forward_axis='NEGATIVE_Z', up_axis='Y')


def shot(objs, path, front=False):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE_NEXT'
    sc.render.resolution_x, sc.render.resolution_y = 900, 600
    sc.view_settings.view_transform = 'Standard'
    if not sc.world:
        sc.world = bpy.data.worlds.new("W")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.55, .65, .75, 1)
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo, hi = (Vector(f(p[i] for p in pts) for i in range(3)) for f in (min, max))
    c, r = (lo + hi) / 2, (hi - lo).length / 2
    cam = bpy.data.objects.new("C", bpy.data.cameras.new("C"))
    sun = bpy.data.objects.new("S", bpy.data.lights.new("S", 'SUN'))
    sun.data.energy = 3
    sun.rotation_euler = (.7, .3, -.4)
    # vista parecida a la de Game (desde -x de Unity, arriba); front = mirando la cara +z del modelo
    d = Vector((.45, -1, .6) if front else (1, .75, .75)).normalized()
    cam.location = c + d * r * 3.3
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    for o in (cam, sun):
        sc.collection.objects.link(o)
    sc.camera = cam
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def run(models):
    """Exporta cada modelo a OUT; con "-- shots CARPETA [front]" ademas guarda un preview de cada uno."""
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    os.makedirs(OUT, exist_ok=True)
    for name, fn in models.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        rng.seed(name)  # cada modelo sale igual aunque se toque otro
        objs = fn()
        export(os.path.join(OUT, name + ".obj"), objs)
        if args[:1] == ["shots"]:
            shot(objs, os.path.join(args[1], name + ".png"), front="front" in args)
