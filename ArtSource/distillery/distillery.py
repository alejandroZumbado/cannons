"""Modelos del escenario Destileria (ron). Uso:
blender -b --factory-startup -P distillery.py            -> exporta los OBJ a Assets/Scenarios/Models
blender -b --factory-startup -P distillery.py -- shots D -> ademas un preview por modelo en la carpeta D

Las partes "GlowMolten" (fuego bajo el alambique) llevan en Unity el material de brasas + una luz (ScenarioSetup.DressOwnModel).
"""
import math
import os
import sys

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lowpoly as lp  # noqa: E402
from lowpoly import *  # noqa: E402,F403

# Cobre: naranja quemado con brillo naranja y sombra rojiza (celdas de la paleta, ver lowpoly.py)
COPPER, COPPER_HI, COPPER_LO = (3, 3), (2, 3), (2, 2)
IRON, SOOT = (6, 0), (7, 0)
BRICKS = [RED, RED, DEEPRED, (6, 3), CLAY]
CANE, CANE_LO, CANE_HI = (5, 1), (6, 1), (4, 1)
WASH = (4, 2)                 # mosto de melaza fermentando
BOTTLE = (6, 6)
EMBER = ORANGE
STAVES = [WOOD, WARM, BROWN]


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


def bricks(m, center, width, depth, courses, high, mouth=0., mouth_top=0.):
    """Bloque de ladrillo (frente +z, sin cara de atras); mouth = medio hueco al frente hasta mouth_top."""
    cx, y0, cz = center
    for c in range(courses):
        y = y0 + (c + .5) * high
        for face in ("front", "left", "right"):
            span = width if face == "front" else depth
            gap = mouth if face == "front" and y < mouth_top else 0
            runs = [(-span / 2, -gap), (gap, span / 2)] if gap else [(-span / 2, span / 2)]
            for a, b in runs:
                n = max(1, round((b - a) / .2))
                edges = [a + (b - a) * (i + (.5 if c % 2 and 0 < i < n else 0)) / n for i in range(n + 1)]
                edges[-1] = b
                for p, q in zip(edges, edges[1:]):
                    if q - p < .03:
                        continue
                    mid = (p + q) / 2
                    if face == "front":
                        pos, size = (cx + mid, y, cz + depth / 2 - .06), (q - p - .01, high - .01, .12)
                    else:
                        s = -1 if face == "left" else 1
                        pos, size = (cx + s * (width / 2 - .06), y, cz + mid), (.12, high - .01, q - p - .01)
                    m.box(pos, size, rng.choice(BRICKS), chamfer=.01, edge=TAN)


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
    x = -w / 2 + .04
    while x < w / 2 - .06:
        tw = rng.uniform(.13, .19)
        m.box((x + tw / 2, y0 + height / 2 + rng.uniform(-.02, .02), z), (tw - .01, height, .03), rng.choice([WOOD, WARM, BROWN, TAN]), chamfer=.006, edge=OAK)
        x += tw


def still_house():
    """Alambique de cobre bajo un cobertizo: hornalla de ladrillo con fuego, olla de cebolla, cuello de cisne
    que baja a la tina del serpentin y barrilito recibidor. Frente a +z, 1.8 de ancho, 1.9 de alto."""
    m, g = Model("StillHouse"), Model("GlowMolten")
    w = 1.75
    for x in (-w / 2, w / 2):                 # cobertizo
        m.log((x, -.15, -.12), 1.75, .045, lean=.01, sides=7)
        m.log((x, -.15, -.55), 2.0, .05, lean=.01, sides=7)
    # techo corto y alto: la camara mira desde arriba y uno largo tapaba el cuello de cisne
    m.box((0, 1.58, -.12), (w + .2, .07, .07), WOOD, chamfer=.01, edge=OAK)
    m.box((0, 1.83, -.55), (w + .2, .07, .07), WOOD, chamfer=.01, edge=OAK)
    shed_roof(m, w, -.12, -.55, 1.58, 1.83)
    plank_wall(m, w, -.55, 1.8)
    # hornalla con boca encendida
    px, pz = -.3, .12
    bricks(m, (px, -.05, pz), .78, .78, 4, .15, mouth=.13, mouth_top=.33)
    m.box((px, .2, pz - .04), (.6, .5, .62), SOOT, chamfer=0)
    g.box((px, .17, pz + .24), (.24, .24, .03), EMBER, chamfer=0)
    for _ in range(6):
        ball(g, (px + rng.uniform(-.1, .1), .02 + rng.uniform(0, .05), pz + .33 + rng.uniform(-.03, .05)), .04, EMBER)
    m.box((px, .56, pz), (.84, .04, .84), STONE, chamfer=.012, edge=GREY)
    # olla de cobre (cebolla) + casco + cuello de cisne
    base = .58
    lathe(m, (px, base, pz), [(.3, 0), (.37, .08), (.4, .2), (.36, .34), (.24, .45), (.13, .52), (.1, .56)], COPPER, sides=14)
    lathe(m, (px, base + .2, pz), [(.405, 0), (.415, .01), (.415, .04), (.405, .05)], COPPER_LO, sides=14)
    for k in range(10):                       # remaches
        a = 2 * math.pi * k / 10
        m.box((px + math.cos(a) * .41, base + .225, pz + math.sin(a) * .41), (.022, .022, .022), COPPER_HI, chamfer=0)
    lathe(m, (px, base + .55, pz), [(.11, 0), (.15, .06), (.16, .12), (.12, .2), (.06, .24), (.04, .26)], COPPER_HI, sides=12, cap=COPPER_LO)
    top = Vector((px, base + .76, pz))
    m.tube([top, top + Vector((.15, .1, 0)), top + Vector((.45, .08, 0)), top + Vector((.75, -.08, 0)), Vector((.5, .74, pz))],
           [.05, .045, .04, .035, .03], COPPER, sides=8)
    # tina del serpentin con agua y la espiral asomando
    tx = .5
    cask(m, (tx, .3, pz), (0, 1, 0), .66, .28, hoops=(-.38, -.05, .3))
    lathe(m, (tx, .6, pz), [(.24, 0), (.24, .01)], BLUE, sides=12)
    m.tube([(tx + math.cos(2 * math.pi * k / 10) * .17, .66 - .01 * k, pz + math.sin(2 * math.pi * k / 10) * .17) for k in range(16)],
           .02, COPPER, sides=5)
    # salida y recibidor
    m.tube([(tx, .16, pz + .27), (tx, .16, pz + .4), (tx, .1, pz + .45)], .018, COPPER, sides=6)
    cask(m, (tx, .02, pz + .5), (0, 1, 0), .2, .12, hoops=(-.3, .3), sides=10)
    # lena apilada a la izquierda
    for layer, n in enumerate((4, 3, 2)):
        for k in range(n):
            x = -w / 2 + .17 + (k + layer * .5) * .11
            m.log((x, .03 + layer * .09, -.3), .5, .045, color=rng.choice([BROWN, WOOD]), top=TAN, lean=0, sides=6)
    return [m.build(), g.build()]


def fermenters():
    """Tres cubas de fermentacion con mosto espumoso, escalera y pala. Frente a +z, 1.75 de ancho."""
    m = Model("Fermenters")
    for k, x in enumerate((-.58, 0, .58)):
        h = (.78, .9, .72)[k]
        z = (-.05, -.18, .02)[k]
        # tapa del torno = superficie del mosto (un poco bajo el borde)
        lathe(m, (x, -.05, z), [(.27, 0), (.29, .3), (.29, h * .6), (.28, h + .05), (.25, h + .06), (.25, h + .02)], rng.choice([WARM, OAK, WOOD]), sides=14, cap=WASH)
        for y in (.08, h * .5, h - .03):
            lathe(m, (x, -.05 + y, z), [(.3 if y > .1 else .285, 0), (.3 if y > .1 else .285, .045)], IRON, sides=14)
        for s in range(14):                    # juntas de duelas
            a = 2 * math.pi * (s + .5) / 14
            m.box((x + math.cos(a) * .292, h / 2, z + math.sin(a) * .292), (.012, h, .012), DARK, yaw=-math.degrees(a), chamfer=0)
        for _ in range(7):                    # espuma
            a, r = rng.uniform(0, 2 * math.pi), rng.uniform(0, .19)
            ball(m, (x + math.cos(a) * r, h - .02, z + math.sin(a) * r), rng.uniform(.025, .045), rng.choice([CREAM, WASH, WHITE]), .5)
    # escalera apoyada en la cuba del medio
    for s in (-1, 1):
        m.tube([(s * .14, -.05, .42), (s * .14, .95, .14)], .02, WOOD, sides=5)
    for k in range(5):
        t = (k + .5) / 5
        m.tube([(-.14, -.05 + t, .42 - t * .28), (.14, -.05 + t, .42 - t * .28)], .014, OAK, sides=5)
    # pala de remover clavada en la cuba izquierda
    m.tube([(-.62, .55, -.05), (-.5, 1.25, -.1)], .015, OAK, sides=5)
    m.box((-.62, .58, -.05), (.1, .2, .02), WOOD, roll=-10, chamfer=.006)
    # baldes de melaza
    for x, z in ((.92, .32), (.75, .45)):
        lathe(m, (x, -.05, z), [(.08, 0), (.095, .14)], WOOD, sides=9, cap=DARK)
        lathe(m, (x, .02, z), [(.088, 0), (.088, .02)], IRON, sides=9)
    return [m.build()]


def cask_rack():
    """Estante de anejado: dos pisos de barricas acostadas mirando al frente, con marcas de tiza. 1.7 de ancho."""
    m = Model("CaskRack")
    w, r, length = 1.7, .17, .44
    for x in (-w / 2, -w / 6, w / 6, w / 2):  # largueros y patas
        for z in (-.2, .2):
            m.box((x, .38, z), (.06, .86, .06), BROWN, chamfer=.008, edge=OAK)
    for y in (.02, .44):
        for z in (-.16, .16):
            m.box((0, y, z), (w + .06, .05, .07), WOOD, chamfer=.008, edge=OAK)
    m.box((0, .83, 0), (w + .1, .04, .5), OAK, chamfer=.008, edge=PALE)
    for tier, (y, n) in enumerate(((.05 + r, 4), (.47 + r, 4))):
        for k in range(n):
            x = (k - (n - 1) / 2) * (w / n)
            z = rng.uniform(-.02, .02)
            cask(m, (x, y, z), (0, 0, 1), length, r, wood=rng.choice(STAVES), head=rng.choice([OAK, WOOD]))
            if rng.random() < .6:
                chalk_x(m, (x, y, z + length / 2 + .005), .1)
    # botellas y un embudo arriba
    for k, x in enumerate((-.55, -.42, .3)):
        lathe(m, (x, .85, .05), [(.05, 0), (.055, .12), (.025, .17), (.018, .22)], BOTTLE, sides=7, cap=BROWN)
    lathe(m, (.6, .85, 0), [(.025, 0), (.03, .06), (.12, .16)], IRON, sides=8)
    return [m.build()]


TOP = .93                                     # misma altura que el muelle del Mercado / patio de la Fabrica
X0, X1, Z0, Z1 = -3.1, .55, -1.85, -3.15      # coordenadas de Game (orilla derecha)


def wharf():
    """Muelle de carga de madera en la orilla: tablones, vigas, pilotes al mar y escalones a la arena."""
    m = Model("Wharf")
    x = X0
    while x < X1:                             # tablones de la arena al mar
        tw = min(rng.uniform(.14, .19), X1 - x)
        m.box((x + tw / 2, TOP - .03 + rng.uniform(-.006, .006), (Z0 + Z1) / 2 + rng.uniform(-.03, .03)), (tw - .014, .05, Z0 - Z1 + .06),
              rng.choice([WOOD, WARM, BROWN, TAN, WOOD]), roll=rng.uniform(-.8, .8), chamfer=.008, edge=OAK)
        x += tw
    for z in (Z0 - .1, (Z0 + Z1) / 2, Z1 + .1):
        m.box(((X0 + X1) / 2, TOP - .11, z), (X1 - X0, .1, .1), DARK, chamfer=.01, edge=BROWN)
    m.box(((X0 + X1) / 2, TOP - .09, Z1 - .02), (X1 - X0 + .04, .14, .04), BROWN, chamfer=.008, edge=OAK)   # cantonera al mar
    m.box((X0 - .02, TOP - .09, (Z0 + Z1) / 2), (.04, .14, Z0 - Z1 + .04), BROWN, chamfer=.008, edge=OAK)
    x = X0 + .1
    while x < X1:                             # pilotes al mar (asoman como bitas)
        top = m.log((x, .25, Z1 - .02), TOP - .25 + .14, .055, lean=.01, sides=7)
        if rng.random() < .4:
            m.wrap((top.x, top.y - .1, top.z), .062, turns=2)
        x += rng.uniform(.55, .7)
    for x in (X0 + .1, X1 - .1):
        for z in (Z0 - .05, (Z0 + Z1) / 2):
            m.log((x, .4, z), TOP - .45, .05, lean=0, sides=6)
    for k in range(2):                        # escalones a la arena
        m.box((-2.2, .84 - k * .09, Z0 + .13 + k * .17), (.8, .05, .19), rng.choice([WOOD, WARM]), chamfer=.008, edge=OAK)
        for s in (-1, 1):
            m.box((-2.2 + s * .38, .79 - k * .09, Z0 + .13 + k * .17), (.04, .1, .19), BROWN, chamfer=.006)
    return [m.build()]


def cask_stack():
    """Barricas listas para cargar: piramide 3-2-1 sobre calzas, una parada con embudo y una rodando por la rampa.
    Largo en x (1.5); frente a +z."""
    m = Model("CaskStack")
    r, length = .17, .44
    for row, n in enumerate((3, 2, 1)):
        for k in range(n):
            x = (k - (n - 1) / 2) * (2 * r + .01) - .3
            y = r + .03 + row * r * 1.72
            cask(m, (x, y, 0), (0, 0, 1), length, r, wood=rng.choice(STAVES), head=rng.choice([OAK, WOOD]))
            if (row + k) % 2 == 0:
                chalk_x(m, (x, y, length / 2 + .005), .1)
    for z in (-.15, .15):
        m.box((-.3, .015, z), (1.15, .03, .06), BROWN, chamfer=.006)
    cask(m, (.55, .21, .05), (0, 1, 0), .42, .17)
    lathe(m, (.55, .42, .05), [(.02, 0), (.025, .05), (.1, .13)], IRON, sides=8)
    # rampa de dos tablas con una barrica rodando hacia el frente
    for z in (-.12, .12):
        m.box((.62, .1, z + .62), (.07, .03, .7), WOOD, pitch=-15, chamfer=.006, edge=OAK)
    cask(m, (.62, .24, .78), (1, 0, 0), length, r, wood=WARM)
    m.coil((-.9, 0, .3))
    return [m.build()]


def cane_cart():
    """Carreta de dos ruedas cargada de cana de azucar atada, con canas sueltas en el piso. Largo en x, 1.6."""
    m = Model("CaneCart")
    wy = .3                                   # eje
    for z in (-.36, .36):                     # ruedas de rayos
        rim = [(math.cos(2 * math.pi * k / 14) * .3, wy + math.sin(2 * math.pi * k / 14) * .3) for k in range(15)]
        m.tube([(.0 + a, b, z) for a, b in rim], .03, BROWN, sides=5, caps=False)
        for k in range(7):
            a = 2 * math.pi * k / 7
            m.tube([(0, wy, z), (math.cos(a) * .28, wy + math.sin(a) * .28, z)], .015, WOOD, sides=4, caps=False)
        m.tube([(0, wy, z - .05), (0, wy, z + .05)], .05, IRON, sides=7)
    m.tube([(0, wy, -.4), (0, wy, .4)], .025, IRON, sides=6)
    # caja
    m.box((0, wy + .1, 0), (1.0, .05, .66), WOOD, chamfer=.01, edge=OAK)
    for s in (-1, 1):
        m.box((0, wy + .2, s * .32), (1.02, .16, .03), rng.choice(STAVES), chamfer=.008, edge=OAK)
        m.box((s * .5, wy + .2, 0), (.03, .16, .64), rng.choice(STAVES), chamfer=.008, edge=OAK)
        m.tube([(-.5, wy + .1, s * .25), (-1.1, .06, s * .14)], .022, WOOD, sides=5)   # varas
    m.box((-1.05, .2, 0), (.04, .3, .04), BROWN, pitch=10, chamfer=.006)               # pata de apoyo
    # atados de cana: canas verdes con nudos, atadas con cuerda
    for b, (bz, by) in enumerate(((-.15, .0), (.15, .0), (0, .13))):
        for k in range(7):
            a = 2 * math.pi * k / 7
            y = wy + .2 + by + math.sin(a) * .06
            z = bz + math.cos(a) * .06
            x0, x1 = -.62 + rng.uniform(-.05, .05), .62 + rng.uniform(-.05, .05)
            color = rng.choice([CANE, CANE, CANE_LO])
            m.tube([(x0, y, z), (x1, y + rng.uniform(-.01, .01), z)], .022, color, sides=5, cap_color=CANE_HI)
            for t in (.25, .5, .75):
                xn = x0 + (x1 - x0) * t
                m.tube([(xn - .008, y, z), (xn + .008, y, z)], .026, CANE_LO, sides=5, caps=False)
        for xr in (-.3, .3):
            m.tube([(xr, wy + .2 + by + .085 * math.sin(2 * math.pi * k / 8), bz + .085 * math.cos(2 * math.pi * k / 8)) for k in range(9)],
                   .012, ROPE, sides=4, caps=False)
    # puntas con hojas y canas sueltas
    for _ in range(5):
        y, z = wy + .22 + rng.uniform(0, .14), rng.uniform(-.2, .2)
        m.box((.78, y, z), (.3, .01, .05), rng.choice([LIME, GREEN, LEAF]), yaw=rng.uniform(-20, 20), roll=rng.uniform(-25, 10), chamfer=0)
    for k in range(3):
        z = .55 + k * .08
        m.tube([(-.4, .025, z), (.45, .025, z + rng.uniform(-.1, .1))], .022, CANE, sides=5, cap_color=CANE_HI)
    return [m.build()]


def tasting():
    """Barril de cata: barrica parada de mesa con botella, jarras y taburete; atado de cana apoyado."""
    m = Model("Tasting")
    cask(m, (0, .27, 0), (0, 1, 0), .54, .23)
    lathe(m, (0, .54, 0), [(.25, 0), (.25, .03)], OAK, sides=12, cap=WOOD)
    lathe(m, (.04, .57, -.04), [(.05, 0), (.06, .1), (.065, .14), (.03, .19), (.02, .26)], BOTTLE, sides=8, cap=BROWN)
    for x, z in ((-.12, .08), (.12, .1)):
        lathe(m, (x, .57, z), [(.045, 0), (.048, .1)], WOOD, sides=8, cap=MUSTARD)
        lathe(m, (x, .6, z), [(.05, 0), (.05, .015)], IRON, sides=8)
        m.tube([(x + .05, .6, z), (x + .09, .63, z), (x + .05, .66, z)], .01, IRON, sides=4)
    cask(m, (.42, .14, .15), (0, 1, 0), .28, .14, hoops=(-.3, .3), sides=10)   # taburete
    lathe(m, (.42, .28, .15), [(.15, 0), (.15, .025)], WARM, sides=10, cap=OAK)
    return [m.build()]


lp.run({"Distillery_StillHouse": still_house, "Distillery_Fermenters": fermenters, "Distillery_CaskRack": cask_rack,
        "Distillery_Wharf": wharf, "Distillery_CaskStack": cask_stack, "Distillery_CaneCart": cane_cart, "Distillery_Tasting": tasting})
