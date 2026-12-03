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

    def build(self):
        for v in self.bm.verts:
            v.co = to_blender(v.co)
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        me = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(me)
        me.materials.append(palette_material())
        obj = bpy.data.objects.new(self.name, me)
        bpy.context.collection.objects.link(obj)
        print(f"[ok] {self.name}: {sum(len(p.vertices) - 2 for p in me.polygons)} tris")
        return obj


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
OUT = os.path.join(ROOT, "Assets/Scenarios/Models")


def export(path, objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.ops.wm.obj_export(filepath=path, export_selected_objects=True, export_materials=False,
                          export_uv=True, export_object_groups=True, export_normals=True, forward_axis='NEGATIVE_Z', up_axis='Y')


def shot(objs, path):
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
    d = Vector((1, .75, .75)).normalized()   # vista parecida a la de Game (desde -x de Unity, arriba)
    cam.location = c + d * r * 3.3
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    for o in (cam, sun):
        sc.collection.objects.link(o)
    sc.camera = cam
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def run(models):
    """Exporta cada modelo a OUT; con "-- shots CARPETA" ademas guarda un preview de cada uno."""
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    os.makedirs(OUT, exist_ok=True)
    for name, fn in models.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        rng.seed(name)  # cada modelo sale igual aunque se toque otro
        objs = fn()
        export(os.path.join(OUT, name + ".obj"), objs)
        if args[:1] == ["shots"]:
            shot(objs, os.path.join(args[1], name + ".png"))
