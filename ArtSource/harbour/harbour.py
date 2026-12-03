"""Modelos del escenario Puerto. Uso:
blender -b --factory-startup -P harbour.py            -> exporta los OBJ a Assets/Scenarios/Models
blender -b --factory-startup -P harbour.py -- shots D -> ademas renderiza un preview por modelo en la carpeta D
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import lowpoly as lp  # noqa: E402
from lowpoly import BROWN, CREAM, DARK, OAK, ORANGE, PALE, ROPE, TAN, WARM, WOOD, YELLOW, Model, rng  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
lp.PALETTE_PNG = os.path.join(ROOT, "Assets/Scenes/CatBorg Studio/3D Pirates Lowpoly Pack/Textures/K4DvOYlE.png")
OUT = os.path.join(ROOT, "Assets/Scenarios/Models")

PLANKS = [WOOD, WOOD, WOOD, WARM, BROWN, TAN]
WHITE, GREY, BLACK = (0, 0), (3, 0), (7, 0)
RED = (2, 2)

DECK_Y = .96          # cara de arriba del muelle (la arena de la orilla esta a 0.72)
SHORE_Z = -1.78       # borde del muelle del lado de la arena
X0, X1 = -3.05, 1.05  # largo del muelle por la orilla
PIER_X, PIER_END = -1.75, -5.15


def planks(m, along_x, start, end, cross_center, width, top):
    """Fila de tablas irregulares. along_x: la fila avanza en x y cada tabla cruza en z."""
    p = start
    while p < end - .05:
        w = rng.uniform(.15, .205)
        length = width + rng.uniform(-.07, .09)
        c = cross_center + rng.uniform(-.035, .035)
        y = top - .028 + rng.uniform(-.008, .01)
        pos = (p + w / 2, y, c) if along_x else (c, y, p + w / 2)
        size = (w, .055, length) if along_x else (length, .055, w)
        m.box(pos, size, rng.choice(PLANKS), yaw=rng.uniform(-1.6, 1.6), pitch=rng.uniform(-.7, .7),
              roll=rng.uniform(-.7, .7), chamfer=.011, edge=OAK, jitter=.006)
        p += w + rng.uniform(.012, .03)


def dock():
    m = Model("Dock")
    width = 1.25
    mid = SHORE_Z - width / 2
    planks(m, True, X0, X1, mid, width, DECK_Y)
    for z in (SHORE_Z - .14, mid, SHORE_Z - width + .14):      # vigas de abajo
        m.box(((X0 + X1) / 2, DECK_Y - .105, z), (X1 - X0 + .06, .1, .1), DARK, chamfer=.01, edge=BROWN)
    # pilotes: del lado del mar altos (bolardos), del lado de la arena apenas asoman
    tops = []
    for x in (X0 + .02, PIER_X - .52, PIER_X + .52, -.2, X1 - .02):
        h = rng.uniform(.2, .3)
        tops.append(m.log((x, .1, SHORE_Z - width - .05), DECK_Y - .1 + h, .085))
        m.log((x, .45, SHORE_Z + .03), DECK_Y - .45 + rng.uniform(.03, .08), .075)
    for t in (tops[0], tops[3]):
        m.wrap((t.x, t.y - .16, t.z), .092)

    # embarcadero que sale al mar
    z0 = SHORE_Z - width - .02
    planks(m, False, PIER_END, z0, PIER_X, .74, DECK_Y - .02)
    for dx in (-.26, .26):
        m.box((PIER_X + dx, DECK_Y - .12, (PIER_END + z0) / 2), (.09, .09, z0 - PIER_END), DARK, chamfer=.01, edge=BROWN)
    ends = []
    for i, z in enumerate((-3.95, PIER_END + .08)):
        for dx in (-.43, .43):
            t = m.log((PIER_X + dx, -.1, z), DECK_Y + .1 + rng.uniform(.14, .26), .08)
            ends.append(t)
        # travesano en X bajo las tablas
        m.box((PIER_X, DECK_Y - .2, z), (.9, .07, .07), BROWN, chamfer=.008, edge=WOOD)
    m.wrap((ends[0].x, ends[0].y - .17, ends[0].z), .087)
    m.wrap((ends[3].x, ends[3].y - .17, ends[3].z), .087, turns=4)
    print('[ok] topes', [tuple(round(c, 2) for c in t) for t in tops + ends])  # para posar gaviotas en ScenarioSetup
    # cuerda baranda floja en el lado lejano del embarcadero
    far = [(PIER_X + .43, tops[2].y - .05, tops[2].z)] + [(e.x, e.y - .05, e.z) for e in (ends[1], ends[3])]
    for a, b in zip(far, far[1:]):
        m.sag(a, b, .14)

    # escalon de bajada a la arena
    for i, (dz, y) in enumerate(((.17, .84), (.36, .755))):
        m.box((-1.95, y, SHORE_Z + dz), (.85, .05, .2), rng.choice(PLANKS), yaw=rng.uniform(-2, 2), chamfer=.011, edge=OAK, jitter=.006)

    m.coil((PIER_X - .18, DECK_Y - .01, -4.85))
    m.coil((-2.82, DECK_Y, -2.72), radius=.13)
    # cabo de amarre hacia el bote (el bote se pone en PIER_X-1.0, z -4.3)
    m.sag((ends[0].x, ends[0].y - .14, ends[0].z), (-2.46, .84, -3.72), .07)
    return [m.build()]


def lantern():
    """Farol en poste con brazo: base en el origen, 1.25 de alto. Glow = objeto aparte (material brillante)."""
    m = Model("Post")
    m.log((0, -.2, 0), 1.45, .05, lean=0)
    m.box((.13, 1.13, 0), (.42, .055, .055), WOOD, roll=4, chamfer=.01, edge=OAK)
    m.tube([(.03, .9, 0), (.2, 1.1, 0)], .02, WOOD, sides=5)
    m.wrap((0, 1.06, 0), .052, turns=3, thick=.013)
    cx, top = .29, 1.1
    m.tube([(cx, top + .02, 0), (cx, top - .06, 0)], .008, BLACK, sides=5)
    hexa = [2 * math.pi * k / 6 for k in range(6)]
    m.tube([(cx, top - .055, 0), (cx, top - .075, 0), (cx, top - .13, 0), (cx, top - .145, 0)], [.018, .035, .098, .098], BLACK, sides=6)
    m.tube([(cx, top - .33, 0), (cx, top - .35, 0), (cx, top - .37, 0)], [.085, .085, .06], BLACK, sides=6)
    normal = Vector((0, -1, 0)).orthogonal().normalized()
    for a in hexa:
        o = (math.cos(a) * .072, math.sin(a) * .072)
        m.tube([(cx + o[0], top - .14, o[1]), (cx + o[0], top - .335, o[1])], .008, BLACK, sides=4)
    g = Model("Glow")
    g.tube([(cx, top - .145, 0), (cx, top - .24, 0), (cx, top - .33, 0)], [.05, .064, .05], YELLOW, sides=6)
    return [m.build(), g.build()]


def rowboat():
    """Bote de pesca con tingladillo (tablas solapadas). Proa hacia +z, largo 1.7, quilla en y=0."""
    m = Model("Boat")
    n = 12
    def section(t):                       # t 0 popa .. 1 proa
        z = -.8 + 1.65 * t
        half = .34 * (1 - max(0, (t - .45) / .55) ** 2.1) * (.78 + .22 * min(1, t / .35))
        sheer = .34 + .17 * max(0, t - .4) ** 1.5 * 2 + .05 * (1 - t) ** 2
        keel = .0 + .16 * max(0, (t - .72) / .28) ** 2
        return z, max(half, .012), sheer, keel
    strakes = 4
    cols = [WOOD, BROWN, WOOD, RED]       # ultima traca pintada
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
            m.mesh(verts, faces, cols[s])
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
    # piso, cuadernas, bancos
    for x in (-.13, 0, .13):
        m.box((x, .1, -.22), (.115, .02, .95), TAN, chamfer=.005, edge=OAK)
    for t in (.16, .42, .68):
        zz, half, sheer, _ = section(t)
        m.box((0, sheer - .1, zz), (half * 1.93, .03, .16), OAK, chamfer=.008, edge=PALE, yaw=rng.uniform(-2, 2))
    # remos apoyados en los bancos
    for sx, yaw in ((-.1, 4), (.12, -5)):
        # pala apoyada sobre la popa, mango en el fondo: asi no atraviesan el espejo
        m.tube([(sx, .43, -.86), (sx + .02, .3, .4)], .014, PALE, sides=5)
        m.box((sx - .004, .445, -.97), (.085, .016, .27), PALE, yaw=yaw * .3, pitch=5, chamfer=.006)
    # cubo de red amontonada en proa
    m.coil((0, .1, .42), radius=.1, turns=4, thick=.02)
    # argolla y cabo en la roda
    m.wrap((0, .47, .885), .032, turns=2, thick=.01)
    return [m.build()]


def gull():
    """Gaviota parada, 0.2 de alto, mira a +z."""
    m = Model("Gull")
    m.tube([(0, .115, -.12), (0, .118, -.07), (0, .118, 0), (0, .135, .06), (0, .165, .085), (0, .2, .09), (0, .222, .095), (0, .235, .095)],
           [.012, .034, .05, .043, .028, .026, .024, .008], WHITE, sides=7)
    m.tube([(0, .207, .112), (0, .2, .15), (0, .194, .158)], [.011, .007, .002], ORANGE, sides=4)
    for s in (-1, 1):
        # ala plegada: gota pegada al cuerpo, punta negra que cruza sobre la cola
        m.tube([(s * .036, .135, .055), (s * .046, .132, .02), (s * .042, .128, -.05), (s * .026, .126, -.1)],
               [.012, .032, .03, .016], GREY, sides=6)
        m.tube([(s * .027, .126, -.095), (s * .012, .122, -.175)], [.0165, .003], BLACK, sides=6)
        m.box((s * .021, .214, .1), (.008, .01, .01), BLACK, chamfer=0)
        m.tube([(s * .02, .09, 0), (s * .022, 0, .005)], .004, ORANGE, sides=4)
        m.mesh([(s * .022, .008, -.004), (s * .022 - .014, .002, .03), (s * .022 + .014, .002, .03), (s * .022, 0, -.004)],
               [(0, 1, 2), (3, 2, 1), (0, 3, 1), (0, 2, 3)], ORANGE)
    return [m.build()]


def pennants():
    """Tira de banderines de 1.9 de largo entre (0,0,0) y (1.9,0,0)."""
    m = Model("Pennants")
    L, drop = 1.9, .2
    y = lambda t: -drop * 4 * t * (1 - t)
    m.tube([(L * i / 12, y(i / 12), 0) for i in range(13)], .008, ROPE, sides=4)
    for i in range(9):
        t = (i + .6) / 9.2
        x, w, h, sway = L * t, .065, .17, rng.uniform(-.05, .05)
        a, b, c = (x - w, y(t - w / L), .004), (x + w, y(t + w / L), .004), (x + sway * .3, y(t) - h, sway)
        m.mesh([a, b, c, (a[0], a[1], -.004), (b[0], b[1], -.004), (c[0], c[1], c[2] - .008)],
               [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], [RED, CREAM, (1, 1)][i % 3])
    return [m.build()]


MODELS = {"Harbour_Dock": dock, "Harbour_Lantern": lantern, "Harbour_Rowboat": rowboat, "Harbour_Gull": gull, "Harbour_Pennants": pennants}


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
    cam.location = c + d * r * 2.9
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    for o in (cam, sun):
        sc.collection.objects.link(o)
    sc.camera = cam
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    os.makedirs(OUT, exist_ok=True)
    for name, fn in MODELS.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        rng.seed(name)  # cada modelo sale igual aunque se toque otro
        objs = fn()
        lp.export(os.path.join(OUT, name + ".obj"), objs)
        if args[:1] == ["shots"]:
            shot(objs, os.path.join(args[1], name + ".png"))


main()
