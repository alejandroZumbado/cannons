"""Modelos del escenario Flota enemiga (capitulos 14-16): la flota pirata ya desembarco. Uso:
blender -b --factory-startup -P fleet.py            -> exporta los OBJ a Assets/Scenarios/Models
blender -b --factory-startup -P fleet.py -- shots D -> ademas un preview por modelo en la carpeta D

Los barcos NO se modelan aca: son los del pack CatBorg con sus velas pirata (ScenarioSetup, Placed.pirateSails).
Partes "Glow*" = material brillante + una luz por objeto en Unity (ver tavern.py).
"""
import math
import os
import sys

from mathutils import Matrix, Vector

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lowpoly as lp  # noqa: E402
from lowpoly import *  # noqa: E402,F403

CLOTH, CLOTH_RED, TRIM = IRON, DEEPRED, GOLD   # BLACK puro se come las sombras: la tela negra va en IRON
TIMBER = [WOOD, WARM, BROWN]
TOP = .93                                      # cara de arriba del muelle, como los otros escenarios


# ---------- piezas chicas ----------

def prism(m, pts, z0, z1, color):
    """Poligono plano (x, y) con espesor: emblemas y siluetas."""
    k = len(pts)
    m.mesh([(x, y, z) for z in (z0, z1) for x, y in pts],
           [tuple(reversed(range(k))), tuple(range(k, 2 * k))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)], color)


def flat(m, pts, y, h, color):
    """Poligono (x, z) acostado con espesor h (dibujos de la carta)."""
    k = len(pts)
    m.mesh([(x, yy, z) for yy in (y, y + h) for x, z in pts],
           [tuple(range(k)), tuple(reversed(range(k, 2 * k)))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)], color)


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
    m.box((0, .07, 0), (.14, .025, .05), TRIM, chamfer=.005)
    m.tube([(0, -.06, 0), (0, .07, 0)], .018, DARK, sides=6)
    m.tube([(.06, .07, 0), (.075, .0, 0), (.04, -.06, 0), (0, -.07, 0)], .009, TRIM, sides=4)   # guarda
    m.transform_from(start, matrix)


def shield(m, matrix, r=.2, color=CLOTH_RED):
    """Rodela mirando a +z: tablas pintadas, aro y umbo de hierro."""
    start = m.mark()
    m.tube([(0, 0, -.015), (0, 0, .015), (0, 0, .03)], [r, r, r * .72], color, sides=14)
    m.tube([(0, 0, -.02), (0, 0, .022)], r + .014, SLATE, sides=14, caps=False)
    for k in (-1, 1):                          # juntas de las tablas
        m.box((k * r * .36, 0, .03), (.01, r * 1.3, .006), DARK, chamfer=0)
    m.tube([(0, 0, .02), (0, 0, .055), (0, 0, .075)], [r * .33, r * .27, r * .1], SILVER, sides=8)
    m.transform_from(start, matrix)


def powder_keg(m, c, axis=(0, 1, 0), length=.36, r=.14):
    """Barril de polvora: negro con fleje rojo."""
    cask(m, c, axis, length, r, wood=IRON, hoop=CLOTH_RED, head=WOOD, hoops=(-.4, -.16, .16, .4), sides=10)


def flag(m, pole, width, height, color, emblem=0.):
    """Bandera flameando hacia +x desde el punto alto del asta; ondas suaves para que el emblema no se hunda."""
    x0, y0, z0 = pole

    def wave(u):
        return .07 * u * math.sin(u * 5.2)
    sheet(m, lambda u, v: (x0 + width * u, y0 - height * v - .06 * u * u, z0 + wave(u)), 8, 3, color)
    if emblem:
        for face in (0, 180):                  # en las dos caras
            skull(m, at(x0 + width * .46, y0 - height * .47, z0 + wave(.46) + (.012 if face == 0 else -.012), yaw=face), emblem)


def spike_log(m, base, height, r, color):
    """Estaca de empalizada con punta tallada."""
    x, y, z = base
    dx, dz = rng.uniform(-.02, .02), rng.uniform(-.02, .02)

    def p(t):
        return x + dx * t, y + height * t, z + dz * t
    m.tube([p(0), p(.5), p(.86)], [r * 1.05, r, r * .97], color, sides=7)
    m.tube([p(.86), p(1)], [r * .97, .008], OAK, sides=7)


def fire(g, c, size=1.):
    """Brasas y llamas (van en un Model Glow)."""
    x, y, z = c
    for _ in range(6):
        ball(g, (x + rng.uniform(-.09, .09) * size, y, z + rng.uniform(-.09, .09) * size), rng.uniform(.03, .045) * size, ORANGE)
    for k, (h, r) in enumerate(((.3, .1), (.22, .08), (.18, .07))):
        a = 2 * math.pi * k / 3
        g.box((x + math.cos(a) * .05 * size, y + h * size / 2, z + math.sin(a) * .05 * size), (r * size, h * size, r * size), ORANGE,
              yaw=rng.uniform(0, 90), taper=.15, chamfer=0)


# ---------- modelos ----------

def command_tent():
    """Carpa del capitan: lona a rayas rojas y negras abierta al frente (+z), calavera en el triangulo, alfombra,
    cofre de mapas y farol adentro, vientos con estacas. 2 de ancho, 2 de alto."""
    m, g = Model("CommandTent"), Model("GlowA")
    W, D, RIDGE, EAVE = .98, .75, 1.72, .86

    def side_of_tent(s):
        sheet(m, lambda u, v: (s * W * v, RIDGE - (RIDGE - EAVE) * v - .09 * math.sin(v * math.pi) - .04 * math.sin(u * math.pi),
                               -D - .06 + (2 * D + .12) * u), 9, 4, lambda i, j: CLOTH_RED if i % 2 else CLOTH)
        sheet(m, lambda u, v: (s * (W - .03 + .1 * v), EAVE - .02 - (EAVE + .05) * v, -D + 2 * D * u), 9, 1,
              lambda i, j: CLOTH if i % 2 else CLOTH_RED)
        for k in range(9):                     # faldon de picos en el alero
            start = m.mark()
            prism(m, [(-.08, 0), (.08, 0), (0, -.14)], -.006, .006, TRIM if k % 2 else CREAM)
            m.transform_from(start, at(s * (W + .015), EAVE, -D - .06 + (2 * D + .12) * (k + .5) / 9, yaw=90))

        def curtain(u, v):                     # cortina del frente recogida con un cordon
            x = .94 - u * .62 * (1 - .78 * min(1, v / .62) ** .8 + .1 * max(0, v - .62))
            high = RIDGE - .03 - (RIDGE - EAVE) * (.94 - u * .62) / W
            return s * x, high * (1 - v) - .04 * v, D - .02 + .03 * math.sin(u * 11)
        sheet(m, curtain, 7, 6, lambda i, j: CLOTH_RED if i % 3 else RED)
        m.tube([(s * .97, .5, D + .05), (s * .82, .46, D + .06), (s * .76, .5, D)], .018, TRIM, sides=5)
        for z in (-D, D):                      # vientos
            foot = (s * (W + .5), -.02, z * 1.35)
            m.tube([(s * W, EAVE + .02, z), foot], .009, ROPE, sides=4)
            m.box((foot[0], .02, foot[2]), (.04, .16, .04), BROWN, roll=s * -20, chamfer=.006)

    for s in (-1, 1):
        side_of_tent(s)
    # fondo, y triangulo del frente con la calavera
    sheet(m, lambda u, v: ((2 * u - 1) * W, (RIDGE - .05 - (RIDGE - EAVE) * abs(2 * u - 1)) * (1 - v) - .05 * v, -D), 8, 2, CLOTH)
    prism(m, [(0, RIDGE - .01), (-.47, RIDGE - .43), (-.24, RIDGE - .5), (0, RIDGE - .56), (.24, RIDGE - .5), (.47, RIDGE - .43)], D + .03, D + .045, CLOTH)
    skull(m, at(0, RIDGE - .31, D + .045), .27)
    for z in (-D, D):
        m.log((0, -.1, z), RIDGE + .33, .035, lean=0, sides=7)
        ball(m, (0, RIDGE + .26, z), .05, TRIM)
    flag(m, (.03, RIDGE + .24, D), .34, .17, CLOTH_RED)
    # interior: alfombra, cofre de mapas con rollos, mesita, farol
    m.box((0, 0, .3), (1.0, .03, 1.5), CLOTH_RED, chamfer=.004)
    for x in (-.42, .42):
        m.box((x, .018, .3), (.05, .01, 1.4), TRIM, chamfer=0)
    m.box((-.3, .16, -.3), (.5, .3, .32), WOOD, chamfer=.015, edge=OAK)
    for x in (-.48, -.12):
        m.box((x, .16, -.3), (.04, .32, .34), IRON, chamfer=.004)
    for k in range(4):
        z = -.4 + k * .065
        m.tube([(-.5, .34 + (k % 2) * .03, z), (-.1, .34 + (k % 2) * .03, z + rng.uniform(-.03, .03))], .03, rng.choice([CREAM, PALE]), sides=7, cap_color=OAK)
    m.box((.35, .2, -.35), (.34, .05, .34), OAK, chamfer=.01, edge=PALE)
    for x in (.22, .48):
        for z in (-.48, -.22):
            m.box((x, .09, z), (.04, .2, .04), BROWN, chamfer=.005)
    hanging_lantern(m, g, (0, RIDGE - .12, .25), drop=.3)
    return [m.build(), g.build()]


def signal_tower():
    """Torre de senales: cuatro patas cruzadas, plataforma con baranda, brasero encendido, catalejo en tripode,
    escalera y bandera con calavera. Frente a +z, 2.6 de alto."""
    m, g = Model("SignalTower"), Model("GlowMolten")
    H, A, B = 1.28, .62, .46                   # alto de plataforma, media base abajo y arriba

    def corner(sx, sz, t):
        half = A + (B - A) * t
        return Vector((sx * half, -.1 + (H + .1) * t, sz * half))
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.tube([corner(sx, sz, 0), corner(sx, sz, .5), corner(sx, sz, 1)], [.058, .052, .05], BROWN, sides=7)
            m.log((sx * B, H, sz * B), .46, .035, lean=0, sides=6)
            m.wrap((sx * B, H + .3, sz * B), .042, turns=1, thick=.012)
    for a, b in (((-1, 1), (1, 1)), ((1, 1), (1, -1)), ((1, -1), (-1, -1)), ((-1, -1), (-1, 1))):
        m.tube([corner(*a, .12), corner(*b, .82)], .026, WOOD, sides=5)
        m.tube([corner(*b, .12), corner(*a, .82)], .026, WARM, sides=5)
        m.tube([(a[0] * B, H + .38, a[1] * B), (b[0] * B, H + .38, b[1] * B)], .024, OAK, sides=5)
    x = -.58
    while x < .56:                             # piso
        tw = min(rng.uniform(.12, .17), .6 - x)
        m.box((x + tw / 2, H + rng.uniform(-.006, .006), 0), (tw - .012, .05, 1.16 + rng.uniform(-.03, .03)), rng.choice(TIMBER), chamfer=.007, edge=OAK)
        x += tw
    for z in (-.5, .5):
        m.box((0, H - .07, z), (1.16, .08, .08), DARK, chamfer=.008, edge=BROWN)
    for sx in (-.35, -.05):                    # escalera al frente
        m.tube([(sx, -.08, 1.02), (sx, H + .12, .56)], .025, BROWN, sides=5)
    for k in range(6):
        t = (k + .6) / 6.4
        m.tube([(-.37, -.08 + (H + .2) * t, 1.02 - .46 * t), (-.03, -.08 + (H + .2) * t, 1.02 - .46 * t)], .018, OAK, sides=5)
    # brasero de hierro
    bx, bz = .12, -.12
    for k in range(3):
        a = 2 * math.pi * k / 3 + .4
        m.tube([(bx + math.cos(a) * .17, H + .02, bz + math.sin(a) * .17), (bx + math.cos(a) * .1, H + .3, bz + math.sin(a) * .1)], .014, BLACK, sides=5)
    lathe(m, (bx, H + .26, bz), [(.09, 0), (.18, .07), (.21, .16)], IRON, sides=10, cap=BLACK)
    for k in range(5):
        a = 2 * math.pi * k / 5
        m.box((bx + math.cos(a) * .2, H + .46, bz + math.sin(a) * .2), (.02, .1, .02), IRON, chamfer=0)
    fire(g, (bx, H + .44, bz), 1.25)
    # catalejo en tripode mirando al frente
    tx, tz = -.28, .28
    for k in range(3):
        a = 2 * math.pi * k / 3 + .5
        m.tube([(tx + math.cos(a) * .1, H + .02, tz + math.sin(a) * .1), (tx, H + .4, tz)], .011, BROWN, sides=4)
    m.tube([(tx, H + .45, tz - .16), (tx, H + .43, tz + .02)], .027, WOOD, sides=8)
    m.tube([(tx, H + .43, tz + .02), (tx, H + .41, tz + .24)], .035, TRIM, sides=8, cap_color=(0, 1))
    # asta y bandera
    m.log((-.5, H - .1, -.5), 1.5, .03, lean=0, sides=6)
    ball(m, (-.5, H + 1.43, -.5), .045, TRIM)
    flag(m, (-.47, H + 1.36, -.5), .8, .5, CLOTH, emblem=.3)
    # cuerda y barril de brea al pie
    m.coil((.5, -.02, .95), radius=.13, turns=4)
    powder_keg(m, (.86, .16, .45))
    return [m.build(), g.build()]


def arms_rack():
    """Armero de abordaje: caballete con sables, rodelas apoyadas, barril de picas y arpeo con su cuerda.
    Frente a +z, 1.9 de ancho."""
    m = Model("ArmsRack")
    for x in (-.72, .72):
        m.tube([(x, -.08, .18), (x, .98, -.1)], .036, BROWN, sides=6, cap_color=OAK)
        m.tube([(x, -.08, -.34), (x, .92, -.08)], .032, WOOD, sides=6)
    for y, z in ((.86, -.04), (.34, .1)):
        m.box((0, y, z), (1.6, .07, .06), WARM, chamfer=.01, edge=OAK)
    for k in range(6):                         # sables con la punta abajo
        x = -.56 + k * .225
        cutlass(m, at(x, .93, .045, pitch=-166 - rng.uniform(-2, 2), roll=rng.uniform(-3, 3)), long=.6)
        m.box((x, .86, .01), (.03, .05, .06), IRON, chamfer=0)
    shield(m, at(-.5, .15, .42, pitch=-22, yaw=10), .23, CLOTH_RED)
    shield(m, at(.02, .13, .45, pitch=-26, yaw=-8), .21, IRON)
    # barril con picas
    bx, bz = 1.08, -.05
    cask(m, (bx, .22, bz), (0, 1, 0), .5, .19, wood=WOOD, head=DARK)
    for k in range(5):
        a = 2 * math.pi * k / 5
        foot = Vector((bx + math.cos(a) * .06, .4, bz + math.sin(a) * .06))
        tip = Vector((bx + math.cos(a) * .2 + rng.uniform(-.03, .03), 1.4 + rng.uniform(-.1, .08), bz + math.sin(a) * .16))
        d = (tip - foot).normalized()
        m.tube([foot, tip], .016, rng.choice([OAK, PALE]), sides=5)
        m.tube([tip, tip + d * .05, tip + d * .18], [.02, .034, .003], SILVER, sides=4)
    # arpeo con cuerda
    gx, gz = .62, .62
    m.coil((gx, -.03, gz), radius=.15, turns=5)
    m.tube([(gx - .05, .12, gz), (gx + .2, .14, gz + .12)], .016, SLATE, sides=5)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        up, out = math.sin(a), math.cos(a)
        m.tube([(gx + .2, .14, gz + .12), (gx + .25, .14 + up * .09, gz + .14 + out * .09), (gx + .17, .14 + up * .15, gz + .1 + out * .15)],
               [.013, .012, .004], SLATE, sides=4)
    return [m.build()]


def palisade():
    """Tramo de empalizada de 2.6 de ancho: estacas afiladas, dos travesanos atados y una calavera al medio."""
    m = Model("Palisade")
    x = -1.25
    while x < 1.28:
        r = rng.uniform(.07, .088)
        spike_log(m, (x, -.15, rng.uniform(-.02, .02)), rng.uniform(1.32, 1.6), r, rng.choice([BROWN, WOOD, BROWN, WARM]))
        x += r * 1.95
    for y in (.4, .95):
        m.tube([(-1.32, y + rng.uniform(-.02, .02), .1), (1.32, y + rng.uniform(-.02, .02), .1)], .04, WARM, sides=6, cap_color=OAK)
        for k in (-1.0, -.35, .35, 1.0):       # ataduras
            for s in (-.02, .02):
                m.tube([(k + s, y + .05, 0), (k + s, y + .05, .13), (k + s, y - .05, .13), (k + s, y - .05, 0)], .012, ROPE, sides=4)
    skull(m, at(0, .72, .15), .42)
    return [m.build()]


def war_banner():
    """Estandarte de guerra: asta con travesano y pano negro con calavera. 2.4 de alto."""
    m = Model("WarBanner")
    m.log((0, -.15, 0), 2.35, .034, lean=.01, sides=7)
    m.tube([(0, 2.1, 0), (0, 2.22, 0), (0, 2.42, 0)], [.02, .05, .004], TRIM, sides=4)
    m.tube([(-.36, 1.98, .04), (.36, 1.98, .04)], .022, WOOD, sides=6, cap_color=TRIM)
    for s in (-1, 1):
        m.tube([(0, 2.12, 0), (s * .33, 1.99, .04)], .007, ROPE, sides=4)

    def depth(u, v):
        return .06 + .05 * math.sin(v * 2.6) + .012 * math.sin(u * 9)
    # cola de golondrina: las puntas bajan mas que el centro
    sheet(m, lambda u, v: ((u - .5) * .6, 1.98 - (.82 + .2 * abs(2 * u - 1)) * v, depth(u, v)), 8, 5,
          lambda i, j: CLOTH_RED if i in (0, 7) or j == 0 else CLOTH)
    skull(m, at(0, 1.6, depth(.5, .46) + .022), .31)
    for k in range(3):                         # piedras que calzan el asta
        a = 2 * math.pi * k / 3 + .6
        ball(m, (math.cos(a) * .11, 0, math.sin(a) * .11), .08, rng.choice([STONE, GREY, SLATE]), .7)
    return [m.build()]


def longboat():
    """Lancha de desembarco: casco negro con traca roja, rodelas en la borda, remos y pendon. Proa a +z, largo 1.7."""
    m = Model("Longboat")
    section = clinker_hull(m, [BROWN, IRON, IRON, CLOTH_RED])
    for x in (-.13, 0, .13):
        m.box((x, .1, -.22), (.115, .02, .95), BROWN, chamfer=.005, edge=OAK)
    for t in (.16, .42, .68):
        zz, half, sheer, _ = section(t)
        m.box((0, sheer - .1, zz), (half * 1.93, .03, .16), WOOD, chamfer=.008, edge=OAK)
    for s in (-1, 1):
        for t in (.28, .5):                    # rodelas colgadas por fuera
            zz, half, sheer, _ = section(t)
            shield(m, at(s * (half + .035), sheer - .07, zz, yaw=s * 90), .115, CLOTH_RED if t < .4 else TRIM)
        zz, half, sheer, _ = section(.6)       # remo afuera
        a = Vector((s * half * .3, sheer + .12, zz + .05))
        b = Vector((s * (half + .62), sheer - .24, zz - .16))
        d = (b - a).normalized()
        m.tube([a, b], .014, PALE, sides=5)
        m.box(b + d * .1, (.25, .016, .085), OAK, yaw=math.degrees(math.atan2(-d.z, d.x)), roll=-s * 24, chamfer=.005)
    powder_keg(m, (0, .28, -.5), length=.3, r=.12)
    m.tube([(0, .1, .3), (0, 1.12, .28)], .018, WOOD, sides=6)
    flag(m, (.015, 1.1, .28), .34, .24, CLOTH, emblem=.15)
    return [m.build()]


def landing():
    """Muelle de desembarco en la orilla (coordenadas de Game): cabria izando un barril de polvora, pila de barriles,
    farol, cuerda y remos de repuesto."""
    m, g = Model("Landing"), Model("GlowA")
    plank_deck(m, -3.0, .9, -1.95, -3.05, TOP, -1.6)
    # cabria (dos palos en A) inclinada hacia el mar
    cx, top = -1.15, Vector((-1.15, TOP + 1.5, -3.2))
    for s in (-1, 1):
        m.tube([(cx + s * .42, TOP, -2.65), top + Vector((s * -.03, .1, 0))], [.045, .036], BROWN, sides=7, cap_color=OAK)
        m.box((cx + s * .42, TOP + .03, -2.65), (.18, .06, .18), DARK, chamfer=.008, edge=BROWN)
    m.tube([(cx - .29, TOP + .5, -2.83), (cx + .29, TOP + .5, -2.83)], .026, WOOD, sides=6, cap_color=OAK)
    m.wrap((top.x, top.y - .04, top.z), .06, turns=3, thick=.014)
    m.tube([top, (cx, TOP + .25, -2.05)], .011, ROPE, sides=4)           # viento hacia atras
    m.box((cx, TOP + .12, -2.05), (.06, .26, .06), BROWN, chamfer=.008)
    block = (top.x, top.y - .24, top.z - .04)
    lathe(m, block, [(.02, 0), (.05, .03), (.05, .1), (.02, .13)], WARM, sides=7)   # moton
    for s in (-.025, .025):
        m.tube([(top.x + s, top.y - .05, block[2]), (top.x + s, top.y - .22, block[2])], .007, ROPE, sides=4)
    keg = Vector((top.x, TOP + .62, block[2]))
    m.tube([block, (keg.x, keg.y + .3, keg.z)], .009, ROPE, sides=4)
    for s in (-1, 1):                          # eslinga
        m.tube([(keg.x, keg.y + .3, keg.z), (keg.x + s * .15, keg.y + .08, keg.z), (keg.x + s * .13, keg.y - .15, keg.z), (keg.x, keg.y - .2, keg.z)],
               .009, ROPE, sides=4)
    powder_keg(m, keg)
    # pila de barriles acostados con calavera en las tapas
    for x, y in ((-.2, .15), (.12, .15), (.44, .15), (-.04, .41), (.28, .41), (.12, .67)):
        powder_keg(m, (x, TOP + y, -2.5), axis=(0, 0, 1), length=.42, r=.155)
        skull(m, at(x, TOP + y, -2.285), .12, bones=False)
    for x in (-.4, .64):                       # calzas
        m.box((x, TOP + .06, -2.5), (.07, .12, .5), BROWN, roll=20 if x < 0 else -20, chamfer=.008, edge=OAK)
    # farol en poste
    m.log((-2.85, TOP - .1, -2.1), 1.35, .04, lean=0, sides=7)
    m.box((-2.72, TOP + 1.17, -2.1), (.34, .045, .045), BROWN, chamfer=.006)
    hanging_lantern(m, g, (-2.6, TOP + 1.15, -2.1), drop=.08)
    m.coil((-2.1, TOP, -2.8), radius=.14, turns=4)
    for z in (-2.5, -2.35):                    # remos de repuesto
        m.tube([(-2.6, TOP + .02, z - .05), (-1.75, TOP + .02, z)], .015, PALE, sides=5)
        m.box((-1.65, TOP + .02, z + .005), (.26, .016, .085), OAK, chamfer=.005)
    return [m.build(), g.build()]


def war_table():
    """Mesa de guerra: carta de la isla con ruta y cruz, barquitos de la flota, compas, catalejo, daga clavada y vela.
    Dos barriles de asiento. Frente a +z, 1.4 de ancho."""
    m, g = Model("WarTable"), Model("GlowA")
    H = .5
    z = -.42
    while z < .4:
        tw = min(rng.uniform(.14, .19), .44 - z)
        m.box((rng.uniform(-.015, .015), H, z + tw / 2), (1.4, .05, tw - .01), rng.choice(TIMBER), chamfer=.008, edge=OAK)
        z += tw
    for x in (-.5, .5):
        for s in (-1, 1):
            m.tube([(x, -.06, s * .36), (x, H - .02, -s * .26)], .035, BROWN, sides=6)
    m.tube([(-.55, .22, 0), (.55, .22, 0)], .028, WOOD, sides=6)
    y = H + .03
    # carta con los bordes enrollados
    sheet(m, lambda u, v: ((u - .5) * 1.0, y + .012 + .05 * max(0, abs(2 * u - 1) - .86) / .14, (v - .5) * .62), 14, 1, CREAM, thick=.008)
    flat(m, [(-.36, -.24), (.36, -.25), (.37, .24), (-.35, .25)], y + .016, .004, (1, 1))                                  # mar
    flat(m, [(-.02, -.12), (.1, -.17), (.24, -.1), (.28, .03), (.2, .13), (.07, .15), (-.03, .06)], y + .016, .009, PALE)  # isla
    flat(m, [(.06, -.06), (.15, -.1), (.2, 0), (.13, .07), (.06, .04)], y + .016, .014, GREEN)
    for s in (45, -45):
        m.box((.2, y + .034, .06), (.11, .008, .022), RED, yaw=s, chamfer=0)
    for k in range(5):                         # ruta punteada hacia la isla
        t = k / 5
        m.box((-.3 + .28 * t, y + .025, .16 - .12 * math.sin(t * 2.2)), (.034, .006, .014), BLACK, yaw=25 - 60 * t, chamfer=0)
    for x, zz, yaw, s in ((-.24, -.06, 70, 1.), (-.13, -.17, 60, .8), (-.28, .1, 85, .8)):        # barquitos
        start = m.mark()
        m.tube([(0, .03, -.07), (0, .022, -.03), (0, .022, .03), (0, .035, .08)], [.026, .03, .026, .006], BROWN, sides=6)
        m.tube([(0, .03, 0), (0, .17, 0)], .005, WOOD, sides=4)
        sheet(m, lambda u, v: ((u - .5) * .1, .155 - .085 * v, .012 + .02 * math.sin(v * math.pi)), 2, 3, CLOTH, thick=.005)
        m.transform_from(start, at(x, y + .018, zz, yaw=yaw) @ Matrix.Scale(s * 1.25, 4))
    # compas, catalejo, daga, monedas, vela
    lathe(m, (.56, y - .004, -.2), [(.07, 0), (.07, .03), (.06, .035)], TRIM, sides=12, cap=WHITE)
    m.box((.56, y + .034, -.2), (.1, .006, .016), RED, yaw=35, chamfer=0)
    m.tube([(-.62, y + .03, .3), (-.45, y + .03, .33)], .026, BROWN, sides=8)
    m.tube([(-.45, y + .03, .33), (-.28, y + .03, .36)], .034, TRIM, sides=8, cap_color=(0, 1))
    cutlass(m, at(.3, y + .26, -.02, pitch=172, roll=14), long=.2)
    for _ in range(7):
        lathe(m, (.52 + rng.uniform(-.08, .08), y - .004, .22 + rng.uniform(-.07, .07)), [(.024, 0), (.024, .01)], YELLOW, sides=8)
    lathe(m, (-.6, y - .004, -.26), [(.055, 0), (.06, .012)], TRIM, sides=8)
    lathe(m, (-.6, y, -.26), [(.026, 0), (.024, .12)], CREAM, sides=7)
    g.tube([(-.6, y + .12, -.26), (-.6, y + .15, -.26), (-.6, y + .21, -.26)], [.008, .018, .002], YELLOW, sides=5)
    # asientos
    cask(m, (-.95, .14, .16), (0, 1, 0), .38, .17, wood=WOOD)
    cask(m, (.95, .14, .12), (0, 1, 0), .38, .17, wood=WARM)
    m.box((.95, .345, .12), (.3, .03, .28), CLOTH_RED, chamfer=.012, edge=TRIM, yaw=12)
    return [m.build(), g.build()]


def chain(m, path, r=.03, thick=.011):
    """Cadena a lo largo de path: eslabones ovalados, uno acostado y uno parado."""
    for k, (a, b) in enumerate(zip(path, path[1:])):
        d = (b - a).normalized()
        side = d.cross(Vector((0, 1, 0)) if abs(d.y) < .9 else Vector((1, 0, 0))).normalized()
        up = side if k % 2 else d.cross(side)
        half = (b - a).length * .5 + thick * 1.5
        c = (a + b) / 2
        m.tube([c + d * math.cos(q) * half + up * math.sin(q) * r for q in (2 * math.pi * j / 8 for j in range(9))],
               thick, SLATE, sides=5, caps=False)


def anchor():
    """Ancla grande recostada sobre rocas con su cadena, y tambor de guerra con palillos. Frente a +z.
    Va acostada hacia atras porque la camara mira de arriba: parada no se reconocia."""
    m = Model("Anchor")
    start = m.mark()                           # armada derecha en el origen; despues se recuesta
    m.tube([(0, 0, 0), (0, .55, 0), (0, 1.1, 0)], [.06, .05, .042], SLATE, sides=8)
    m.tube([(math.sin(a) * .46, .42 - math.cos(a) * .46, 0) for a in (math.radians(d) for d in range(-75, 76, 15))],
           [.03, .04, .048, .055, .06, .064, .06, .055, .048, .04, .03], SLATE, sides=7)
    for s in (-1, 1):                          # unas
        part = m.mark()
        prism(m, [(-.11, 0), (.11, 0), (.07, .12), (0, .24), (-.07, .12)], -.014, .014, IRON)
        m.transform_from(part, at(s * .42, .27, 0, yaw=90) @ at(0, 0, 0, pitch=-s * 22))
    m.box((0, .95, 0), (.8, .1, .09), WARM, chamfer=.02, edge=OAK)         # cepo de madera
    for x in (-.26, .26):
        m.box((x, .95, 0), (.04, .115, .105), IRON, chamfer=.004)
    m.tube([(math.cos(a) * .1, 1.2 + math.sin(a) * .1, 0) for a in (2 * math.pi * k / 12 for k in range(13))], .018, SLATE, sides=6, caps=False)
    lean = at(0, .14, .42, pitch=-52, roll=5)
    m.transform_from(start, lean)
    for x, y, z, r in ((0, .16, -.42, .24), (.24, .1, -.3, .19), (-.25, .1, -.34, .2), (.08, .06, -.66, .18)):   # rocas
        ball(m, (x, y, z), r, rng.choice([STONE, SLATE, GREY]), .85)
    # cadena: cae de la argolla al costado y serpentea por la arena hacia el frente
    ring, path = lean @ Vector((0, 1.28, 0)), []
    for k in range(29):
        t = k / 28
        drop, run = min(1, t / .3), max(0, t - .3) / .7
        path.append(Vector((ring.x + .42 * drop + .3 * run + .1 * math.sin(run * 9), max(.07, ring.y * (1 - drop ** 1.6)), ring.z + 1.15 * run)))
    chain(m, path)
    for x, z, r in ((0, .5, .15), (-.2, .46, .12), (.2, .47, .12)):        # arena que calza la cruz
        ball(m, (x, -.03, z), r, PALE, .5)
    # tambor de guerra
    cx, cz = -.85, .3
    lathe(m, (cx, 0, cz), [(.21, 0), (.235, .2), (.21, .4)], CLOTH_RED, sides=12, cap=CREAM)
    for y in (0, .37):
        lathe(m, (cx, y, cz), [(.228, 0), (.228, .04)], TRIM, sides=12, cap=CREAM)

    def rim(q, r, y):
        return cx + math.cos(q) * r, y, cz + math.sin(q) * r
    for k in range(12):                        # cuerdas en zigzag
        low = 2 * math.pi * (k + .5) / 12
        for high in (2 * math.pi * k / 12, 2 * math.pi * (k + 1) / 12):
            m.tube([rim(high, .232, .37), rim((high + low) / 2, .25, .2), rim(low, .232, .04)], .008, ROPE, sides=4)
    for s in (-1, 1):                          # palillos
        a, b = Vector((cx + s * .05, .43, cz + .14)), Vector((cx - s * .07, .43, cz - .13))
        m.tube([a, b], .012, OAK, sides=5)
        ball(m, b, .028, PALE)
    return [m.build()]


lp.run({"Fleet_CommandTent": command_tent, "Fleet_SignalTower": signal_tower, "Fleet_ArmsRack": arms_rack, "Fleet_Palisade": palisade,
        "Fleet_WarBanner": war_banner, "Fleet_Longboat": longboat, "Fleet_Landing": landing, "Fleet_WarTable": war_table,
        "Fleet_Anchor": anchor})
