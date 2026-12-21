"""Modelos del escenario Isla del tesoro (capitulo 20, el final del viaje). Uso:
blender -b --factory-startup -P treasure.py            -> exporta los OBJ a Assets/Scenarios/Models
blender -b --factory-startup -P treasure.py -- shots D -> ademas un preview por modelo en la carpeta D

Frente de cada modelo = +z. Partes "Glow*" = material brillante + una luz por objeto en Unity (ver tavern.py).
"""
import math
import os
import sys

import bmesh
from mathutils import Matrix, Vector, noise

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lowpoly as lp  # noqa: E402
from lowpoly import *  # noqa: E402,F403

TIMBER = [WOOD, WARM, BROWN]
# Oro mas calido que el del kit: el GOLD/MUSTARD de lowpoly en sombra se veia verdoso, y aca hay montones enteros.
# Por lo mismo no va el amarillo limon (5, 2).
GOLD, YELLOW, MUSTARD, SHINE = (1, 3), (0, 3), (1, 3), (4, 2)
COINS = [YELLOW, YELLOW, YELLOW, YELLOW, GOLD, (6, 2), SHINE]
PILE = [YELLOW, YELLOW, YELLOW, GOLD]          # ladera de los montones: sin brillos, en caras grandes parecian papel
SAND, WETSAND, DRYSAND = (2, 4), (3, 4), (4, 3)  # al sol, WETSAND se ve igual que la playa de Game
DUG = [OAK, WETSAND, OAK]                      # tierra removida: mas oscura que la playa, si no se pierde
ROCK = [STONE, STONE, GREY, SLATE]
PALEROCK = [GREY, SILVER, GREY]                # a contraluz el gris comun quedaba casi negro
MOSS = [LEAF, GREEN, GREEN]
GEMS = [RED, (2, 6), (5, 6), (4, 5)]           # rubi, zafiro, esmeralda, amatista
TOP = .93                                      # cara de arriba del muelle, como los otros escenarios
X0, X1, Z0, Z1 = -3.1, .55, -1.85, -3.15       # coordenadas de Game (orilla derecha)


# ---------- tesoro ----------

def coin(m, c, normal=(0, 1, 0), r=.05, color=None):
    n, c = Vector(normal).normalized(), Vector(c)
    m.tube([c - n * .007, c + n * .007], r, color or rng.choice(COINS), sides=6, twist=rng.random())


def gem(m, c, r=.045, color=None):
    """Piedra tallada: corona corta y punta hacia abajo."""
    m.tube([(c[0], c[1] - r, c[2]), (c[0], c[1], c[2]), (c[0], c[1] + r * .55, c[2])], [r * .1, r, r * .55],
           color or rng.choice(GEMS), sides=6, twist=rng.random())


def goblet(m, matrix, s=1.):
    start = m.mark()
    lathe(m, (0, 0, 0), [(.05 * s, 0), (.045 * s, .012 * s), (.014 * s, .03 * s), (.014 * s, .08 * s), (.045 * s, .11 * s),
                         (.058 * s, .18 * s), (.047 * s, .175 * s)], GOLD, sides=8, cap=DEEPRED)
    m.transform_from(start, matrix)


def crown(m, matrix, r=.12):
    """Corona de puntas con piedras; base en y=0."""
    start = m.mark()
    m.tube([(0, 0, 0), (0, .055, 0)], r, GOLD, sides=10, cap_color=DEEPRED)
    for y in (.0, .05):
        m.tube([(0, y, 0), (0, y + .014, 0)], r + .01, YELLOW, sides=10, caps=False)
    for k in range(5):
        a = 2 * math.pi * k / 5
        p = Vector((math.cos(a) * r, 0, math.sin(a) * r))
        m.tube([p + Vector((0, .05, 0)), p * 1.12 + Vector((0, .15, 0))], [.036, .006], YELLOW, sides=4)
        ball(m, p * 1.13 + Vector((0, .155, 0)), .018, rng.choice(GEMS))
    ball(m, (0, .1, 0), .07, DEEPRED)
    m.transform_from(start, matrix)


def heap(m, c, rx, rz, h, coins=40, arc=(0, 360), sides=16, loose=0):
    """Monton de oro: cerro facetado con monedas y piedras apoyadas en la ladera (dentro de arc, en grados).
    loose = monedas sueltas en la arena alrededor."""
    C = Vector(c)
    seed = Vector((rng.uniform(0, 50), 0, rng.uniform(0, 50)))

    def point(r, a):
        u, v = r * math.cos(a), r * math.sin(a)
        y = h * max(0, 1 - r * r) ** 1.25 * (1 + .3 * noise.noise(Vector((u * 2.3, 0, v * 2.3)) + seed))
        return C + Vector((u * rx, y, v * rz))

    rings = (.28, .52, .76, 1.)
    vs = [m.bm.verts.new(point(0, 0))]
    for i, r in enumerate(rings):
        for k in range(sides):
            vs.append(m.bm.verts.new(point(r * (rng.uniform(.93, 1.07) if i < 3 else 1), 2 * math.pi * (k + .5 * (i % 2)) / sides)))

    def ring(i, k):
        return vs[1 + i * sides + k % sides]

    for k in range(sides):
        m.paint([m.bm.faces.new((vs[0], ring(0, k), ring(0, k + 1)))], rng.choice(PILE))
        for i in range(len(rings) - 1):
            a, b, d, e = ring(i, k), ring(i, k + 1), ring(i + 1, k), ring(i + 1, k + 1)
            for t in (((a, d, b), (b, d, e)) if i % 2 == 0 else ((a, d, e), (a, e, b))):
                m.paint([m.bm.faces.new(t)], rng.choice(PILE))
    m.paint([m.bm.faces.new([ring(3, k) for k in range(sides)])], MUSTARD)

    def spot(lo, hi):
        a, r = math.radians(rng.uniform(*arc)), math.sqrt(rng.uniform(lo * lo, hi * hi))
        p = point(r, a)
        n = (point(r, a + .15) - p).cross(point(r + .06, a) - p)
        return p, (n if n.y > 0 else -n).normalized()

    for _ in range(coins):
        p, n = spot(.1, .98)
        coin(m, p + n * .014, n + Vector((rng.uniform(-.45, .45), 0, rng.uniform(-.45, .45))), rng.uniform(.042, .058))
    for _ in range(max(3, coins // 9)):
        p, n = spot(.2, .92)
        gem(m, p + n * .03, rng.uniform(.035, .055))
    for _ in range(loose):
        a, r = math.radians(rng.uniform(*arc)), rng.uniform(1.08, 1.5)
        coin(m, C + Vector((math.cos(a) * r * rx, .06, math.sin(a) * r * rz)), (rng.uniform(-.2, .2), 1, rng.uniform(-.2, .2)))


def chest(m, matrix, w=.62, d=.4, h=.28, lid=105, fill=True, body=WARM, band=GOLD):
    """Cofre de tapa curva; frente a +z, base en y=0, bisagra atras. lid = grados de apertura (0 = cerrado)."""
    start = m.mark()
    for k in range(3):                         # tablas del cuerpo
        y = h * (k + .5) / 3
        for z in (-d / 2, d / 2):
            m.box((0, y, z), (w, h / 3 - .008, .035), [body, WOOD, body][k], chamfer=.006, edge=OAK)
        for x in (-w / 2, w / 2):
            m.box((x, y, 0), (.035, h / 3 - .008, d), [WOOD, body, WOOD][k], chamfer=0)
    m.box((0, .02, 0), (w, .04, d), BROWN, chamfer=0)
    for x in (-w / 2, w / 2):                  # cantoneras
        for z in (-d / 2, d / 2):
            m.box((x, h / 2, z), (.06, h + .01, .06), band, chamfer=.008, edge=YELLOW)
    for x in (-w * .2, w * .2):
        m.box((x, h / 2, d / 2 + .016), (.05, h, .016), band, chamfer=0)
    m.box((0, h - .05, d / 2 + .024), (.1, .12, .024), SHINE, chamfer=.006)
    m.box((0, h - .06, d / 2 + .038), (.022, .045, .008), BLACK, chamfer=0)
    for s in (-1, 1):                          # manijas
        m.tube([(s * (w / 2 + .02), h * .68, -.07), (s * (w / 2 + .055), h * .5, -.05), (s * (w / 2 + .055), h * .5, .05),
                (s * (w / 2 + .02), h * .68, .07)], .012, IRON, sides=5)
    if fill:
        m.box((0, h * .72, 0), (w - .05, .04, d - .05), MUSTARD, chamfer=0)
        heap(m, (0, h * .72, 0), w * .46, d * .46, .17, coins=12, sides=8)
    # tapa: duelas sobre medio cilindro, girada en la bisagra
    top = m.mark()
    n, r = 6, d / 2 + .012
    for k in range(n):
        a = math.pi * (k + .5) / n
        m.box((0, math.sin(a) * r * .82, math.cos(a) * r + d / 2), (w, .032, math.pi * r / n * 1.02), [body, WOOD][k % 2],
              pitch=90 - math.degrees(a), chamfer=0)
    for x in (-w / 2, -w * .2, w * .2, w / 2):
        m.tube([(x, math.sin(math.pi * k / 8) * (r + .02) * .84, math.cos(math.pi * k / 8) * (r + .02) + d / 2) for k in range(9)],
               .02, band, sides=4, twist=math.pi / 4)
    for x in (-w / 2 + .012, w / 2 - .012):    # testas de la tapa
        prism(m, [(math.cos(math.pi * k / 8) * r * .96, math.sin(math.pi * k / 8) * r * .8) for k in range(9)], -.014, .014, WOOD,
              at(x, 0, d / 2) @ at(0, 0, 0, yaw=90))
    m.transform_from(top, at(0, h + .005, -d / 2, pitch=-lid))
    m.transform_from(start, matrix)


def shovel(m, matrix):
    """Pala clavada: hoja hacia abajo con la punta en el origen, mango hacia +y."""
    start = m.mark()
    prism(m, [(-.075, .22), (-.08, .07), (0, -.03), (.08, .07), (.075, .22)], -.009, .009, SLATE, bevel=.004)
    m.tube([(0, .18, 0), (0, .3, 0)], .022, IRON, sides=6)
    m.tube([(0, .26, 0), (0, .86, 0)], .017, OAK, sides=6)
    m.tube([(-.065, .87, 0), (.065, .87, 0)], .018, WARM, sides=6)
    m.transform_from(start, matrix)


def ingot(m, c, yaw=0):
    m.box(c, (.2, .06, .09), rng.choice([GOLD, YELLOW]), yaw=yaw, chamfer=.008, edge=SHINE, taper=.82)


def torch(m, g, base, height=1.):
    """Antorcha clavada en la arena, con la llama en g (Glow)."""
    x, y, z = base
    m.log((x, y - .08, z), height, .035, lean=.02, sides=6)
    lathe(m, (x, y + height - .1, z), [(.04, 0), (.085, .1), (.07, .1)], IRON, sides=7, cap=BLACK)
    g.tube([(x, y + height - .02, z), (x + .01, y + height + .06, z), (x - .01, y + height + .16, z), (x + .015, y + height + .27, z)],
           [.045, .065, .036, .004], ORANGE, sides=6)


# ---------- piedra y plantas ----------

def rock(m, c, size, jag=.16, colors=ROCK, moss=.75, sub=2, warp=None):
    """Roca facetada; size = semiejes. warp(p unitario) -> p permite darle forma.
    moss = cuanto tiene que mirar hacia arriba una cara para tener musgo (2 = sin musgo). El tono va por manchas
    grandes: al azar por cara, una roca con muchas caras se veia moteada."""
    seed = Vector((rng.uniform(0, 90), rng.uniform(0, 90), 0))
    verts = bmesh.ops.create_icosphere(m.bm, subdivisions=sub, radius=1)['verts']
    for v in verts:
        p = v.co.copy()
        k = 1 + jag * (noise.noise(p * 1.4 + seed) + .5 * noise.noise(p * 3.1 + seed))
        if warp:
            p = warp(p)
        v.co = Vector(c) + Vector((p.x * size[0], p.y * size[1], p.z * size[2])) * k
    for f in {f for v in verts for f in v.link_faces}:
        f.normal_update()
        patch = noise.noise(f.calc_center_median() * 1.6 + seed) * .9 + .5 + rng.uniform(-.07, .07)
        m.paint([f], rng.choice(MOSS) if f.normal.y > moss + rng.uniform(-.06, .06)
                else colors[max(0, min(len(colors) - 1, int(patch * len(colors))))])


def vine(m, top, length, sway=.06):
    """Liana con hojas colgando de un punto."""
    t = Vector(top)
    pts = [t + Vector((math.sin(k * 1.3) * sway * k / 5, -length * k / 5, .01 * k)) for k in range(6)]
    m.tube(pts, .012, GREEN, sides=4)
    for p in pts[1:]:
        for s in (-1, 1):
            m.box(p + Vector((s * .045, .03, .02)), (.085, .012, .05), rng.choice(MOSS + [LIME]), roll=s * 35, yaw=rng.uniform(-30, 30), chamfer=0)


def fern(m, c, r=.3, n=7):
    """Mata de hojas arqueadas."""
    C = Vector(c)
    for k in range(n):
        a = 2 * math.pi * k / n + rng.uniform(-.2, .2)
        d, side = Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a)))
        L = r * rng.uniform(.8, 1.15)
        sheet(m, lambda u, v: C + d * L * u + Vector((0, L * (1.5 * u - 1.45 * u * u), 0))
              + side * (v - .5) * .34 * r * math.sin(math.pi * min(.97, .15 + u * .85)), 4, 1, rng.choice(MOSS), thick=.008)


# ---------- modelos ----------

def skull_rock():
    """Roca-calavera (pieza principal): ojos huecos, boca de cueva que derrama oro, antorchas. ~3.2 de ancho, 2.7 de alto."""
    lean = at(0, 0, 0, pitch=-13)              # mira un poco hacia arriba: la camara del juego esta alta
    head, holes = Model("SkullRock"), Model("Holes")

    def warp(p):
        wide = 1 if p.y > -.1 else max(.66, 1 + .42 * (p.y + .1))      # mandibula mas angosta que el craneo
        front = p.z
        if p.z > 0:
            front = p.z * (1 - .16 * max(0, 1 - abs(p.y + .25) * 1.6))  # cara aplanada
            if .02 < p.y < .34:
                front += .1                                             # arco de las cejas
        return Vector((p.x * wide, p.y, front))

    start = head.mark()
    rock(head, (0, 1.22, 0), (1.42, 1.42, 1.12), jag=.1, moss=.8, sub=4, warp=warp, colors=[GREY, STONE, STONE, GREY])
    head.transform_from(start, lean)
    start = holes.mark()
    for s in (-1, 1):
        holes.tube([(s * .52, 1.36, .28), (s * .54, 1.36, 1.6)], [.3, .42], IRON, sides=9, twist=s * .13)
    holes.mesh([(-.17, .84, .3), (.17, .84, .3), (0, 1.14, .3), (-.2, .82, 1.7), (.2, .82, 1.7), (0, 1.2, 1.7)],
               [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], IRON)
    holes.tube([(0, .12, -.2), (0, .12, 1.8)], [.5, .66], DARK, sides=10)
    holes.transform_from(start, lean)
    cut = carve(head, holes)

    m, g, g2 = Model("Details"), Model("GlowA"), Model("GlowB")
    start = m.mark()
    for k in range(6):                         # dientes de arriba, siguiendo el arco de la boca
        x = (k - 2.5) * .165
        y = .12 + math.sqrt(max(.02, .6 ** 2 - x * x)) * .92
        m.box((x, y - .07, .93 - abs(x) * .2), (.14, .26 + rng.uniform(-.03, .03), .15), [SILVER, WHITE][k % 2],
              chamfer=.025, edge=GREY, jitter=.008, taper=1.12)
    for s in (-1, 1):                          # pomulos
        rock(m, (s * .86, .86, .66), (.34, .22, .26), jag=.2, moss=2, sub=1)
    m.transform_from(start, lean)
    # oro saliendo de la boca y rodando hacia la playa
    heap(m, (0, -.05, 1.0), .78, .95, .5, coins=85, arc=(0, 180), sides=20, loose=14)
    chest(m, at(.62, .05, 1.42, yaw=24, roll=-7), w=.56, d=.36, h=.26)
    goblet(m, at(-.36, .2, 1.45, roll=28), 1.3)
    crown(m, at(-.05, .41, 1.18, pitch=16, roll=-8), .13)
    # rocas del pie, monte arriba y lianas
    for x, z, r in ((-1.4, .5, .36), (-1.15, .95, .22), (1.42, .42, .4), (1.2, .98, .2), (-1.45, -.4, .5), (1.4, -.5, .46)):
        rock(m, (x, r * .25, z), (r, r * .8, r * .9), jag=.25, sub=1, moss=.82)
    for x, y, z in ((-.5, 2.45, -.35), (.35, 2.55, -.4), (.0, 2.57, -.75), (.85, 2.15, -.5), (-.95, 2.1, -.5)):
        fern(m, (x, y, z), .42, 7)
    for x, y, z, length in ((-1.12, 1.95, .5, .85), (1.16, 1.9, .42, 1.0), (1.0, 2.05, .58, .55)):
        vine(m, (x, y, z), length)
    torch(m, g, (-.98, 0, 1.42), .95)
    torch(m, g2, (1.12, 0, 1.62), .95)
    return [cut, m.build(), g.build(), g2.build()]


def idol(m, y, z):
    """Idolo de oro sentado, ojos de rubi y penacho en abanico; y = piso, z = centro."""
    start = m.mark()                           # torneado con 10 lados y aplastado en z: en cajas parecia un robot
    lathe(m, (0, 0, 0), [(.33, 0), (.34, .05), (.3, .1), (.25, .13), (.28, .24), (.25, .38), (.17, .47), (.16, .5)], GOLD, sides=10)
    lathe(m, (0, 0, 0), [(.17, .48), (.27, .54), (.31, .66), (.3, .8), (.24, .9), (.13, .95)], GOLD, sides=10)
    lathe(m, (0, 0, 0), [(.3, .83), (.325, .85), (.31, .9), (.26, .91)], YELLOW, sides=10)               # vincha
    lathe(m, (0, 0, 0), [(.2, .45), (.235, .475), (.2, .5)], YELLOW, sides=10)                           # collar
    m.transform_from(start, at(0, y, z) @ Matrix.Diagonal((1, 1, .8, 1)))
    for s in (-1, 1):
        ball(m, (s * .17, y + .19, z + .19), .105, GOLD)                                                 # rodillas
        m.tube([(s * .2, y + .42, z + .02), (s * .33, y + .31, z + .08), (s * .13, y + .27, z + .26)], [.065, .058, .05], GOLD, sides=7, cap_color=YELLOW)
        m.tube([(s * .27, y + .66, z), (s * .35, y + .66, z)], .1, YELLOW, sides=9, cap_color=DEEPRED)     # orejeras
        m.tube([(s * .12, y + .72, z + .2), (s * .125, y + .72, z + .262)], .078, YELLOW, sides=9, cap_color=BLACK)
        gem(m, (s * .125, y + .72, z + .268), .048, RED)
        m.tube([(s * .03, y + .785, z + .255), (s * .21, y + .835, z + .2)], [.03, .024], YELLOW, sides=5)  # cejas
    prism(m, [(-.065, 0), (.065, 0), (.025, .13), (-.025, .13)], 0, .07, YELLOW, at(0, y + .605, z + .225), bevel=.012)
    m.tube([(-.12, y + .57, z + .205), (0, y + .555, z + .235), (.12, y + .57, z + .205)], .036, BLACK, sides=6)
    for k in range(4):
        x = (k - 1.5) * .055
        m.box((x, y + .572 - .01 * (abs(k - 1.5) < 1), z + .262 - abs(x) * .25), (.042, .04, .02), WHITE, chamfer=0)
    for k in range(7):
        a = math.radians(-66 + k * 22)
        length = .36 - abs(k - 3) * .025
        b = Vector((math.sin(a) * .2, y + .83 + math.cos(a) * .06, z - .06))
        tip = b + Vector((math.sin(a) * length, math.cos(a) * length, -.02))
        m.tube([b, b.lerp(tip, .6), tip], [.035, .06, .02], [GOLD, DEEPRED][k % 2], sides=5, cap_color=YELLOW)


def shrine():
    """Altar en ruinas con el idolo, dos pilares (uno quebrado), ofrendas y lianas. 2.4 de ancho."""
    m, g = Model("Shrine"), Model("GlowA")
    for k, (w, d, y) in enumerate(((2.3, 1.5, 0), (1.75, 1.1, .19), (1.1, .7, .38))):   # gradas de sillares
        n = (6, 5, 3)[k]
        for i in range(n):
            for z in (d / 4, -d / 4):
                m.box(((i + .5) * w / n - w / 2, y + .06, z - (.12 if k else 0)), (w / n - .014, .2, d / 2 - .014), rng.choice(ROCK[:3]),
                      chamfer=.022, edge=SILVER, jitter=.009)
    # pilares de tambores; el derecho esta roto y su tambor rodo adelante
    for x, drums in ((-.93, 5), (.93, 3)):
        m.box((x, .22, -.3), (.42, .14, .42), STONE, chamfer=.02, edge=SILVER)
        for k in range(drums):
            m.tube([(x, y + k * .29, -.3) for y in (.29, .31, .55, .57)], [.15, .17, .17, .15], [GREY, STONE][k % 2], sides=9, twist=rng.random())
    m.box((-.93, 1.8, -.3), (.46, .14, .46), GREY, chamfer=.025, edge=SILVER)
    m.box((-.72, 1.94, -.3), (.95, .16, .36), STONE, roll=-4, chamfer=.03, edge=SILVER, jitter=.015)    # dintel partido
    m.box((.93, 1.2, -.3), (.26, .08, .26), STONE, roll=14, chamfer=.02, edge=GREY, jitter=.02)
    m.tube([(1.02, .16, .95), (1.36, .16, .78)], .165, GREY, sides=9, cap_color=STONE)
    m.box((.62, .09, 1.02), (.4, .15, .34), STONE, yaw=28, roll=9, chamfer=.03, edge=SILVER, jitter=.015)
    idol(m, .53, -.12)
    # ofrendas
    goblet(m, at(-.43, .5, .13), 1.2)
    for _ in range(9):
        coin(m, (rng.uniform(-.75, .75), .31, rng.uniform(.2, .4)), (rng.uniform(-.2, .2), 1, rng.uniform(-.2, .2)))
    heap(m, (.5, .27, .25), .26, .18, .17, coins=12, sides=9)
    heap(m, (-.45, .1, .62), .3, .2, .16, coins=14, sides=9)
    for x, y, z, length in ((-.93, 1.75, -.06, .8), (-.45, 1.88, -.1, .4), (-1.1, 1.85, -.1, .5), (.95, 1.12, -.1, .45)):
        vine(m, (x, y, z), length)
    for x, z, r in ((-1.3, .35, .3), (1.22, .2, .34), (-1.2, -.6, .36)):
        fern(m, (x, 0, z), r, 7)
    torch(m, g, (-1.35, 0, .95), .9)
    return [m.build(), g.build()]


def wreck():
    """Media popa de galeon encallada y tumbada: costado roto, cuadernas a la vista y bodega llena de oro. 3 de largo en x."""
    m = Model("Wreck")
    length, n, rows = 2.9, 9, 6
    strakes = [BROWN, WOOD, WOOD, WARM, DEEPRED, GOLD]

    def hull(t, a, side):                      # t 0 popa .. 1 rotura; a 0 quilla .. 1 borda; side +1 = costado visible
        half = .72 * (1 - .22 * (1 - t) ** 2) * math.sin(min(1., a * 1.15 + .12) * math.pi / 2) ** .7
        return Vector((-length / 2 + t * length, .02 + 1.12 * a ** 1.25 * (1 + .28 * (1 - t) ** 2), side * half))

    start = m.mark()
    for side in (1, -1):                       # tablas: falta el boquete de adelante y se acaban hacia la rotura
        for r in range(rows):
            for i in range(n - rng.choice((0, 1, 1, 2)) - (1 if r > 3 else 0)):
                if side > 0 and 3 <= i <= 6 and r >= (2 if i in (3, 6) else 1):
                    continue
                a0, a1 = r / rows, (r + .93) / rows
                q = [hull(i / n, a0, side), hull((i + 1) / n, a0, side), hull((i + 1) / n, a1, side), hull(i / n, a1, side)]
                m.mesh(q + [p + Vector((0, 0, side * .04)) for p in q],
                       [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], strakes[r])
    for k in range(8):                         # cuadernas
        t = .04 + k * .135
        for side in (1, -1):
            top = 1.06 if k < 5 else rng.uniform(.7, 1.02)
            m.tube([hull(t, a * top, side) + Vector((0, .02, -side * .035)) for a in (0, .2, .45, .7, 1)], [.05, .05, .045, .042, .036],
                   OAK if k > 4 else WARM, sides=5, cap_color=PALE)
    m.tube([(-length / 2 - .05, 0, 0), (length / 2 + .25, .02, 0), (length / 2 + .5, .12, 0)], [.07, .07, .05], DARK, sides=6, cap_color=OAK)
    for side in (1, -1):                       # regala
        m.tube([hull(t, 1.0, side) + Vector((0, .03, 0)) for t in (0, .12, .25, .34)], .04, GOLD, sides=5)
    # espejo de popa con ventanas
    ring = [hull(0, a, 1) for a in (0, .2, .45, .7, 1)]
    prof = [(p.z, p.y) for p in ring] + [(.5, 1.75), (0, 1.9), (-.5, 1.75)] + [(-p.z, p.y) for p in reversed(ring)]
    prism(m, prof, -.04, .04, WARM, at(-length / 2, 0, 0, yaw=-90))
    for y, w in ((1.0, .62), (1.42, .66)):
        m.box((-length / 2, y, 0), (.13, .05, w * 2), GOLD, chamfer=.01, edge=YELLOW)
    for z in (-.36, 0, .36):
        for side in (-1, 1):
            m.box((-length / 2 + side * .045, 1.21, z), (.02, .27, .2), NAVY, chamfer=0)
            m.box((-length / 2 + side * .055, 1.21, z), (.016, .29, .025), GOLD, chamfer=0)
    for s in (-1, 1):
        m.tube([(-length / 2, 1.7, s * .5), (-length / 2, 1.95, s * .5)], [.05, .02], GOLD, sides=6)
    # cubierta de popa y palo quebrado con jirones de vela
    for k in range(6):
        m.box((-length / 2 + .42, 1.06, -.5 + k * .2), (.78, .04, .185), rng.choice(TIMBER), chamfer=.006, edge=OAK)
    m.tube([(-.3, .1, -.12), (-.34, 1.2, -.18), (-.42, 2.25, -.26)], [.085, .078, .06], WARM, sides=8, cap_color=PALE)
    for a in (0, 2.1, 4.2):                    # astillas
        m.tube([(-.42 + math.cos(a) * .035, 2.2, -.26 + math.sin(a) * .035), (-.45 + math.cos(a) * .05, 2.44, -.28 + math.sin(a) * .05)], [.026, .003], PALE, sides=4)
    ya, yb = Vector((-.98, 1.98, -.02)), Vector((.3, 1.6, -.3))
    m.tube([ya, yb], .036, BROWN, sides=6, cap_color=OAK)
    drop = (.62, .9, .5, .84, .4, .66, .3)     # largo de cada jiron
    sheet(m, lambda u, v: ya.lerp(yb, .06 + u * .88) + Vector((0, -v * drop[round(u * 6)], .05 + .13 * math.sin(v * 2.4) + .03 * math.sin(u * 9))), 6, 4, CREAM)
    for t in (.1, .5, .9):
        m.wrap(ya.lerp(yb, t) - Vector((0, .03, 0)), .045, turns=2, thick=.011)
    # bodega
    heap(m, (.1, .22, .02), 1.0, .5, .52, coins=60, sides=18)
    chest(m, at(-.45, .5, .1, yaw=12, roll=8), w=.5, d=.34, h=.24)
    goblet(m, at(.35, .62, .18, roll=-24), 1.2)
    m.transform_from(start, at(0, -.12, 0, roll=3, pitch=11))   # tumbado hacia la playa
    # lo que se volco por el boquete
    heap(m, (.12, -.04, .98), .62, .42, .26, coins=42, arc=(0, 180), sides=14, loose=10)
    chest(m, at(-.72, 0, 1.12, yaw=-20), w=.54, d=.36, h=.26, lid=0, fill=False)
    cask(m, (.98, .17, .95), (1, 0, .35), .42, .17)
    for x, z, yaw in ((1.2, .55, 30), (.75, 1.3, -18), (-.2, 1.45, 8)):   # tablas sueltas
        m.box((x, .025, z), (.62, .03, .12), rng.choice(TIMBER), yaw=yaw, roll=rng.uniform(-3, 3), chamfer=.008, edge=OAK)
    for x, z, r in ((-1.5, .45, .3), (1.55, -.1, .26), (-1.1, .85, .16)):
        rock(m, (x, .04, z), (r, r * .7, r), jag=.25, sub=1, moss=2)
    for x, z, sx, sz in ((-.95, .62, .62, .3), (1.0, .4, .7, .34), (0, -.75, 1.5, .35)):   # arena acumulada contra el casco
        rock(m, (x, -.06, z), (sx, .16, sz), jag=.15, sub=2, moss=2, colors=[WETSAND])
    return [m.build()]


def scales(m, tx, by, tz):
    """Balanza de oro, un plato mas cargado que el otro."""
    lathe(m, (tx, by, tz), [(.11, 0), (.1, .03), (.025, .06), (.02, .3), (.03, .44), (.012, .5)], GOLD, sides=8)
    ends = [Vector((tx - .27, by + .36, tz)), Vector((tx + .27, by + .46, tz))]
    m.tube([ends[0], (tx, by + .42, tz), ends[1]], [.012, .02, .012], YELLOW, sides=5)
    for k, e in enumerate(ends):
        plate = e - Vector((0, .22, 0))
        for a in range(3):
            c = 2 * math.pi * a / 3
            m.tube([e, plate + Vector((math.cos(c) * .1, .02, math.sin(c) * .1))], .004, MUSTARD, sides=3, caps=False)
        lathe(m, plate, [(.05, 0), (.12, .03), (.11, .028)], GOLD, sides=9, cap=MUSTARD)
        for q in range(5 if k == 0 else 2):
            coin(m, plate + Vector((rng.uniform(-.05, .05), .04 + q * .015, rng.uniform(-.05, .05))), (rng.uniform(-.2, .2), 1, 0), .045)


def wharf():
    """Muelle donde se pesa y embarca el botin: mesa con balanza y libro, cofres, lingotes, bolsas y farol."""
    m, g = Model("Wharf"), Model("GlowA")
    plank_deck(m, X0, X1, Z0, Z1, TOP, steps_x=-.5)
    # mesa del contador
    tx, tz = -1.45, -2.45
    m.box((tx, TOP + .44, tz), (1.0, .05, .52), OAK, chamfer=.012, edge=PALE)
    for x in (-.42, .42):
        for z in (-.19, .19):
            m.box((tx + x, TOP + .21, tz + z), (.06, .44, .06), BROWN, chamfer=.008)
    sheet(m, lambda u, v: (tx - .16 + u * .32, TOP + .472 - max(0, abs(v - .5) - .4) * 3.2, tz - .33 + v * .66), 2, 8,
          lambda i, j: GOLD if j in (0, 7) else DEEPRED)
    scales(m, tx, TOP + .48, tz)
    for x, z, count in ((.4, -.12, 6), (.4, .02, 4), (.33, .13, 5), (-.42, .15, 5), (-.42, .02, 3)):   # pilas de monedas contadas
        for k in range(count):
            coin(m, (tx + x + rng.uniform(-.006, .006), TOP + .478 + k * .0165, tz + z), r=.042, color=[GOLD, YELLOW][k % 2])
    m.box((tx - .38, TOP + .48, tz - .13), (.17, .02, .14), DEEPRED, yaw=12, chamfer=.004)           # libro de cuentas
    m.box((tx - .38, TOP + .494, tz - .13), (.155, .012, .125), CREAM, yaw=12, chamfer=0)
    # cofres listos para embarcar
    chest(m, at(-.08, TOP, -2.72, yaw=-90), w=.6, d=.4, h=.28, lid=0, fill=False)
    chest(m, at(-.1, TOP + .47, -2.72, yaw=-82), w=.5, d=.34, h=.22, lid=0, fill=False, body=WOOD)
    chest(m, at(.12, TOP, -2.12, yaw=-70), w=.6, d=.4, h=.28)
    # lingotes cruzados sobre bandeja
    ix, iz = -2.42, -2.82
    m.box((ix, TOP + .02, iz), (.58, .05, .42), BROWN, chamfer=.01, edge=OAK)
    for k in range(2):
        for j in range(3):
            ingot(m, (ix - .12 + k * .24, TOP + .077, iz - .12 + j * .12))
    for k in range(4):
        ingot(m, (ix - .18 + k * .12, TOP + .139, iz), yaw=90)
    for j in range(2):
        ingot(m, (ix, TOP + .201, iz - .06 + j * .12))
    for x, z, s in ((-2.32, -2.15, 1.), (-2.06, -2.05, .82)):   # bolsas de monedas
        lathe(m, (x, TOP, z), [(.1 * s, 0), (.17 * s, .07 * s), (.15 * s, .19 * s), (.05 * s, .27 * s), (.085 * s, .34 * s), (.06 * s, .33 * s)],
              TAN, sides=9, cap=GOLD)
        m.tube([(x, TOP + .255 * s, z), (x, TOP + .285 * s, z)], .064 * s, DEEPRED, sides=8)
    for _ in range(9):
        coin(m, (rng.uniform(-2.6, -1.95), TOP + .012, rng.uniform(-2.5, -2.2)), (rng.uniform(-.1, .1), 1, rng.uniform(-.1, .1)))
    # farol
    m.log((-2.95, TOP - .1, -2.0), 1.45, .042, lean=0, sides=7)
    m.box((-2.8, TOP + 1.27, -2.0), (.36, .045, .045), BROWN, chamfer=.006)
    hanging_lantern(m, g, (-2.67, TOP + 1.25, -2.0), drop=.08)
    m.coil((.35, TOP, -2.98), radius=.12, turns=3)
    return [m.build(), g.build()]


def boat():
    """Lancha hundida hasta la borda de tanto oro: cofre a popa, remos afuera y gallardete. Proa a +z, largo 1.7."""
    m = Model("TreasureBoat")
    section = clinker_hull(m, [BROWN, WOOD, WARM, DEEPRED])
    for t in (.14, .74):
        z, half, sheer, _ = section(t)
        m.box((0, sheer - .08, z), (half * 1.93, .03, .16), OAK, chamfer=.008, edge=PALE)
    heap(m, (0, .17, .02), .29, .5, .36, coins=44, sides=14)
    chest(m, at(0, .33, -.42), w=.42, d=.3, h=.22)
    crown(m, at(.02, .5, .1, roll=12, pitch=8), .1)
    goblet(m, at(-.16, .32, .34, roll=30))
    for s in (-1, 1):
        a, b = Vector((s * .22, .44, .52)), Vector((s * .8, .12, -.28))
        d = (b - a).normalized()
        m.tube([a, b], .014, PALE, sides=5)
        m.box(b + d * .1, (.25, .016, .085), OAK, yaw=math.degrees(math.atan2(-d.z, d.x)), roll=-s * 24, chamfer=.005)
    m.tube([(0, .2, .6), (0, 1.15, .58)], .018, WOOD, sides=6)
    sheet(m, lambda u, v: (.015 + u * .42, 1.13 - v * .24 * (1 - u * .85) - u * .07, .58 + .03 * math.sin(u * 5)), 5, 2, DEEPRED)
    return [m.build()]


def dig():
    """La X del mapa: pozo con borde de arena removida, cofre a medio desenterrar, palas, mapa y la X de tablas rojas. 2.3 de ancho."""
    m, g = Model("Dig"), Model("GlowA")
    n, rx, rz = 18, .78, .62
    rings = []
    for i, (r, y) in enumerate(((1.5, -.06), (1.28, .12), (1.06, .25), (.9, .2), (.74, .02))):   # (radio, alto) del borde hacia el fondo
        ring = []
        for k in range(n):
            a = 2 * math.pi * k / n
            low = 1 - .62 * max(0, math.sin(a)) ** 2          # adelante (+z) el borde esta pisado: deja ver el cofre
            ring.append(m.bm.verts.new((math.cos(a) * rx * r * rng.uniform(.96, 1.05),
                                        y * (low if y > 0 else 1) + (rng.uniform(-.02, .02) if 0 < i < 4 else 0),
                                        math.sin(a) * rz * r * rng.uniform(.96, 1.05))))
        rings.append(ring)
    for i, (a, b) in enumerate(zip(rings, rings[1:])):
        for k in range(n):
            q = (a[k], a[(k + 1) % n], b[(k + 1) % n], b[k])
            shade = (SAND, rng.choice([SAND, DRYSAND]), WETSAND, OAK)[i]
            m.paint([m.bm.faces.new(q[:3]), m.bm.faces.new((q[0], q[2], q[3]))], shade)
    m.paint([m.bm.faces.new(rings[-1])], TAN)
    m.paint([m.bm.faces.new(rings[0])], SAND)
    chest(m, at(.02, -.08, -.02, yaw=-8, roll=9, pitch=-6), w=.74, d=.46, h=.34, lid=112)
    for _ in range(10):
        a, r = rng.uniform(.2, 2.9), rng.uniform(.95, 1.45)
        coin(m, (math.cos(a) * rx * r, .14 - .1 * abs(r - 1.1) * 2, math.sin(a) * rz * r), (rng.uniform(-.3, .3), 1, rng.uniform(-.3, .3)))
    for x, y, z, r in ((-1.02, .02, -.35, .3), (.98, .2, -.4, .36)):        # arena paleada (a la izquierda el terreno sube)
        rock(m, (x, y, z), (r * 1.2, r * .8, r), jag=.2, sub=2, moss=2, colors=DUG)
    shovel(m, at(-1.0, .16, -.3, roll=14, pitch=-8))
    shovel(m, at(.95, .4, -.38, roll=-19, pitch=-6, yaw=20))
    for roll in (45, -45):                     # la X que marcaba el lugar
        m.box((1.12, .22, .42 + (.025 if roll > 0 else 0)), (.78, .13, .035), RED if roll > 0 else DEEPRED, roll=roll, pitch=-20, chamfer=.01, edge=(1, 2))
    m.tube([(1.12, -.5, .2), (1.12, .26, .38)], .026, BROWN, sides=6)
    # cajon con el mapa y farol
    cx, cz = -1.12, .48
    m.box((cx, .15, cz), (.46, .32, .38), WARM, yaw=14, chamfer=.014, edge=OAK)
    for y in (.05, .25):
        m.box((cx, y, cz), (.48, .05, .4), WOOD, yaw=14, chamfer=.006, edge=OAK)
    start = m.mark()
    sheet(m, lambda u, v: ((u - .5) * .42, .012 + .035 * (2 * abs(u - .5)) ** 3, (v - .5) * .3), 6, 2, CREAM, thick=.008)
    prism(m, [(-.1, -.06), (.02, -.09), (.1, -.02), (.07, .07), (-.04, .08), (-.12, .03)], .012, .02, LEAF, at(0, 0, 0, pitch=-90))
    for yaw in (45, -45):
        m.box((.03, .026, -.01), (.08, .006, .018), RED, yaw=yaw, chamfer=0)
    m.transform_from(start, at(cx, .315, cz, yaw=14))
    lx, lz = cx + .13, cz - .14
    lathe(m, (lx, .32, lz), [(.055, 0), (.055, .018)], IRON, sides=6)
    lathe(m, (lx, .455, lz), [(.06, 0), (.018, .045)], IRON, sides=6)
    g.box((lx, .395, lz), (.066, .115, .066), YELLOW, chamfer=0)
    return [m.build(), g.build()]


def throne():
    """El trono del capitan sobre el botin: respaldo con calavera, corona en el asiento, cetro, sable y copas. 1.8 de ancho."""
    m = Model("Throne")
    heap(m, (0, -.04, 0), .92, .78, .42, coins=64, sides=20, loose=10)
    start = m.mark()
    m.box((0, .06, 0), (.74, .12, .62), DEEPRED, chamfer=.02, edge=GOLD)                              # tarima
    for x in (-.29, .29):
        for z in (-.22, .22):
            lathe(m, (x, .1, z), [(.05, 0), (.03, .05), (.045, .14), (.035, .2)], GOLD, sides=7)
    m.box((0, .36, 0), (.7, .1, .58), GOLD, chamfer=.018, edge=YELLOW)
    m.box((0, .44, .02), (.56, .09, .48), DEEPRED, chamfer=.03, edge=RED)                             # almohadon
    prism(m, [(-.34, .3), (.34, .3), (.38, 1.12), (.25, 1.2), (.17, 1.36), (0, 1.44), (-.17, 1.36), (-.25, 1.2), (-.38, 1.12)], -.34, -.25, GOLD, bevel=.014)
    prism(m, [(-.25, .46), (.25, .46), (.27, 1.04), (.16, 1.1), (-.16, 1.1), (-.27, 1.04)], -.26, -.225, DEEPRED)
    for x in (-.14, 0, .14):                   # capitone
        for y in (.62, .8, .98):
            ball(m, (x, y, -.222), .017, YELLOW)
    for s in (-1, 1):
        m.tube([(s * .37, 1.1, -.3), (s * .4, 1.2, -.3), (s * .4, 1.26, -.3)], [.04, .055, .01], YELLOW, sides=7)
        m.box((s * .35, .7, .0), (.09, .07, .54), GOLD, chamfer=.016, edge=YELLOW)                    # apoyabrazos
        m.tube([(s * .35, .4, .22), (s * .35, .67, .22)], [.036, .03], YELLOW, sides=6)
        ball(m, (s * .35, .72, .28), .066, YELLOW)
        gem(m, (s * .35, .78, .28), .035, RED)
    skull(m, at(0, 1.24, -.245), .26, bones=False)
    crown(m, at(0, .49, .06, pitch=10, yaw=10), .13)
    m.transform_from(start, at(0, .26, -.08, pitch=-5))
    # tesoro apoyado: sable clavado de punta, cetro, copas y cofre
    cutlass(m, at(.62, .16, .36, roll=-24, pitch=-22) @ Matrix.Rotation(math.pi, 4, 'X') @ at(0, -.72, 0), long=.62)
    m.tube([(-.72, .05, .34), (-.5, .92, .02)], .02, GOLD, sides=6)
    ball(m, (-.49, .97, .0), .062, RED)
    for a in range(4):
        c = a * math.pi / 2
        m.tube([(-.5 + math.cos(c) * .02, .9, .02 + math.sin(c) * .02), (-.49 + math.cos(c) * .075, .98, math.sin(c) * .075), (-.48, 1.07, -.02)],
               .011, YELLOW, sides=4)
    goblet(m, at(.42, .25, .5, roll=20), 1.35)
    goblet(m, at(-.36, .2, .62, roll=-70, yaw=30), 1.35)
    chest(m, at(-.95, -.02, .42, yaw=32), w=.46, d=.32, h=.22)
    return [m.build()]


def sea_stack():
    """Agujas de roca en el mar con un cofre varado en la repisa; linea de agua en y=0."""
    m = Model("SeaStack")

    def spire(p):                              # se afina hacia arriba y se inclina
        k = 1 - .38 * max(0, p.y + .2)
        return Vector((p.x * k + .16 * p.y, p.y, p.z * k))

    rock(m, (0, .3, 0), (.6, 1.15, .52), jag=.5, sub=2, moss=.7, warp=spire, colors=PALEROCK)
    rock(m, (.3, .1, -.45), (.4, .75, .36), jag=.5, sub=2, moss=.7, warp=spire, colors=PALEROCK)
    rock(m, (.78, -.02, .3), (.5, .36, .44), jag=.3, sub=2, moss=.8, colors=PALEROCK)
    rock(m, (-.62, -.02, .28), (.38, .42, .34), jag=.45, sub=2, moss=.75, warp=spire, colors=PALEROCK)
    chest(m, at(.8, .28, .32, yaw=20, roll=-8), w=.5, d=.34, h=.24)
    return [m.build()]


if __name__ == "__main__":
    lp.run({"Treasure_SkullRock": skull_rock, "Treasure_Shrine": shrine, "Treasure_Wreck": wreck, "Treasure_Wharf": wharf,
            "Treasure_Boat": boat, "Treasure_Dig": dig, "Treasure_Throne": throne, "Treasure_SeaStack": sea_stack})
