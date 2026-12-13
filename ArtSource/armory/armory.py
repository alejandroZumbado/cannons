"""Modelos del escenario Armeria (capitulos 17-19): el taller donde se arma a la isla. Uso:
blender -b --factory-startup -P armory.py            -> exporta los OBJ a Assets/Scenarios/Models
blender -b --factory-startup -P armory.py -- shots D -> ademas un preview por modelo en la carpeta D

Frente de cada modelo = +z. Partes "Glow*" = material brillante + una luz por objeto en Unity (ver tavern.py).
"""
import math
import os
import sys

from mathutils import Matrix, Vector

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lowpoly as lp  # noqa: E402
from lowpoly import *  # noqa: E402,F403

TIMBER = [WOOD, WARM, BROWN]
STOCK = OAK                                    # culatas: mas claras que los muebles para que se lean de lejos
TOP = .93                                      # cara de arriba del muelle, como los otros escenarios
X0, X1, Z0, Z1 = -3.1, .55, -1.85, -3.15       # coordenadas de Game (orilla derecha)


# ---------- armas ----------

def musket(m, matrix, barrel=True, lock=True, stock=True):
    """Mosquete parado: culata en y=0, boca en y=1.22, gatillo hacia +z y llave hacia +x. Exagerado de grueso:
    en el juego mide unos 60 px."""
    start = m.mark()
    if stock:
        side = [(.02, 0), (.2, .015), (.18, .15), (.105, .29), (.075, .37), (.065, .5), (.045, .95), (0, .95),
                (-.026, .5), (-.026, .39), (.005, .28), (.02, .15)]
        prism(m, side, -.039, .039, STOCK, at(0, 0, 0, yaw=-90), bevel=.0075)
        m.box((0, .006, .11), (.086, .022, .19), GOLD, chamfer=0)                                    # cantonera
        m.tube([(0, .32, .05), (0, .34, .125), (0, .39, .138), (0, .45, .05)], .011, GOLD, sides=5)  # guardamonte
        m.tube([(0, .42, .05), (0, .36, .085)], .008, SILVER, sides=4)
    if barrel:
        m.tube([(0, .4, 0), (0, 1.22, 0), (0, 1.22, 0), (0, 1.12, 0)], [.03, .03, .018, .018], SLATE, sides=8)
        for y in (.6, .94):
            m.tube([(0, y - .016, .01), (0, y + .016, .01)], .044, GOLD, sides=8)
    if lock:
        m.box((.044, .43, .025), (.018, .13, .06), SILVER, chamfer=0)
        m.box((.058, .4, -.018), (.02, .08, .026), SILVER, pitch=-35, chamfer=0)
        m.box((.058, .49, -.014), (.02, .055, .024), SILVER, pitch=25, chamfer=0)
    m.transform_from(start, matrix)


def pistol(m, matrix):
    """Pistola de chispa: cano hacia +y, empunadura curva hacia +z, llave hacia +x."""
    start = m.mark()
    prism(m, [(.12, -.1), (.17, -.07), (.1, .02), (.05, .07), (.04, .24), (-.005, .24), (-.02, .06), (.03, -.02)],
          -.026, .026, STOCK, at(0, 0, 0, yaw=-90), bevel=.006)
    ball(m, (0, -.095, .15), .038, GOLD)
    m.tube([(0, .04, .0), (0, .36, .0), (0, .36, 0), (0, .3, 0)], [.022, .022, .013, .013], SLATE, sides=7)
    m.tube([(0, .22, .008), (0, .245, .008)], .032, GOLD, sides=7)
    m.tube([(0, .02, .07), (0, .05, .115), (0, .1, .1), (0, .12, .045)], .008, GOLD, sides=4)
    m.box((.032, .07, .012), (.014, .09, .04), SILVER, chamfer=0)
    m.box((.04, .055, -.02), (.014, .06, .02), SILVER, pitch=-35, chamfer=0)
    m.transform_from(start, matrix)


def vise(m, c, yaw=0):
    """Morsa de banco de hierro; c = donde se atornilla."""
    start = m.mark()
    m.box((0, .03, 0), (.16, .06, .12), IRON, chamfer=.008, edge=GREY)
    for z in (-.03, .05):
        m.box((0, .115, z), (.15, .12, .035), SLATE, chamfer=.008, edge=GREY)
    m.tube([(0, .08, .05), (0, .08, .16)], .016, SILVER, sides=6)
    m.tube([(-.07, .08, .15), (.07, .08, .15)], .008, SILVER, sides=5)
    m.transform_from(start, at(*c, yaw=yaw))


def shot_bowl(m, c):
    """Cuenco con balas de plomo."""
    lathe(m, c, [(.05, 0), (.09, .05), (.08, .045)], OAK, sides=9, cap=DARK)
    for k in range(6):
        a = 2 * math.pi * k / 5
        r = .045 if k < 5 else 0
        ball(m, (c[0] + math.cos(a) * r, c[1] + (.055 if k < 5 else .08), c[2] + math.sin(a) * r), .022, GREY)


def horn(m, c, yaw=0):
    """Cuerno de polvora acostado."""
    start = m.mark()
    m.tube([(-.11, .04, 0), (-.04, .04, .035), (.04, .04, .03), (.11, .05, -.02)], [.042, .036, .024, .009], CREAM, sides=7, cap_color=GOLD)
    m.tube([(.1, .05, -.015), (.125, .052, -.03)], .014, GOLD, sides=6)
    m.transform_from(start, at(*c, yaw=yaw))


# ---------- modelos ----------

def shop():
    """Taller del armero: cobertizo con la pared llena de armas y mostrador con un mosquete en la morsa. 2.4 de ancho."""
    m, g = Model("Shop"), Model("GlowA")
    w, front, back = 2.4, .6, -.6
    for x in (-w / 2 + .06, w / 2 - .06):
        m.log((x, -.08, front - .1), 1.98, .055, lean=0)
        m.log((x, -.08, back + .06), 2.36, .055, lean=0)
        m.box((x, 2.07, 0), (.07, .07, 1.3), BROWN, pitch=19, chamfer=.01)
    m.box((0, 1.9, front - .1), (w, .09, .08), WARM, chamfer=.012, edge=OAK)
    plank_wall(m, w - .12, back + .06, 2.3)
    shed_roof(m, w, front, back, 1.96, 2.4)
    # La camara del juego mira desde arriba: el alero tapa la pared por encima de y=1.2, por eso las armas van bajas.
    # panoplia: tres mosquetes acostados a la izquierda, seis pistolas a la derecha
    wall = back + .12
    for x in (-1.0, -.3):
        m.box((x, .84, wall), (.05, .78, .05), BROWN, chamfer=.008, edge=OAK)
    for y in (.58, .84, 1.1):
        musket(m, at(.14, y, wall + .08, roll=90, yaw=0) @ at(0, 0, 0, yaw=90) @ Matrix.Scale(.9, 4))
    m.box((.72, .84, wall), (.78, .78, .03), DEEPRED, chamfer=.01, edge=GOLD)
    for row, y in enumerate((.98, .6)):
        for k in range(3):
            pistol(m, at(.48 + k * .25, y, wall + .05, yaw=90))
    # mostrador
    m.box((0, .74, .34), (2.0, .06, .46), OAK, chamfer=.012, edge=PALE)
    for k in range(7):
        m.box((-.84 + k * .28, .35, .5), (.265, .74, .04), rng.choice(TIMBER), chamfer=.008, edge=OAK)
    for y in (.12, .6):
        m.box((0, y, .53), (1.96, .07, .03), BROWN, chamfer=.008, edge=OAK)
    for x in (-.96, .96):
        m.box((x, .35, .3), (.05, .74, .4), BROWN, chamfer=.008)
    vise(m, (-.62, .77, .34), yaw=0)
    musket(m, at(-1.14, .93, .345, roll=-90) @ at(0, 0, 0, yaw=180) @ Matrix.Scale(.85, 4))
    shot_bowl(m, (.3, .77, .4))
    horn(m, (.56, .77, .36), yaw=25)
    pistol(m, at(.82, .8, .3, yaw=0, pitch=90, roll=0) @ at(0, 0, 0, yaw=90))
    hanging_lantern(m, g, (1.0, 1.84, front + .06), drop=.3)
    return [m.build(), g.build()]


def rack():
    """Armero de pie con cinco mosquetes, travesano con muescas y fronton calado. 1.96 de ancho."""
    m = Model("Rack")
    xs = [(i - 2) * .33 for i in range(5)]
    m.box((0, .06, 0), (1.96, .12, .5), WOOD, chamfer=.018, edge=WARM)
    for x in (-.89, .89):
        m.box((x, .67, -.05), (.11, 1.14, .11), BROWN, chamfer=.014, edge=WARM)
        lathe(m, (x, 1.22, -.05), [(.05, 0), (.05, .04), (.068, .07), (.068, .11), (.03, .16)], BROWN, sides=8)
    for x in xs:
        musket(m, at(x + .05, .15, .02, yaw=-60))
    tray, pockets = Model("Tray"), Model("Pockets")
    tray.box((0, .185, .06), (1.67, .13, .3), WARM, chamfer=.012, edge=OAK)
    rail, notches = Model("Rail"), Model("Notches")
    rail.box((0, .88, 0), (1.67, .08, .15), WARM, chamfer=.01, edge=OAK)
    for x in xs:
        pockets.box((x - .045, .28, .08), (.12, .3, .26), DARK, yaw=-60, chamfer=0)
        notches.box((x + .03, .88, .1), (.13, .4, .16), DARK, chamfer=0)
    crest, holes = Model("Crest"), Model("Holes")
    prism(crest, [(-.84, 1), (.84, 1), (.84, 1.1), (.66, 1.13), (.5, 1.24), (.3, 1.3), (.14, 1.42), (-.14, 1.42),
                  (-.3, 1.3), (-.5, 1.24), (-.66, 1.13), (-.84, 1.1)], -.12, -.07, TAN)
    for x, y, r, s in ((-.5, 1.13, .05, 10), (.5, 1.13, .05, 10), (0, 1.24, .12, 4)):
        holes.tube([(x, y, -.3), (x, y, .1)], r, DARK, sides=s, twist=math.pi / 4 if s == 4 else 0)
    return [m.build(), carve(tray, pockets), carve(rail, notches), carve(crest, holes)]


def magazine():
    """Polvorin: casita de piedra con techo de lajas, puerta con herrajes y barriles de polvora afuera. 1.5 de ancho."""
    m = Model("Magazine")
    w, d, h = 1.5, 1.2, 1.05
    m.box((0, h / 2 - .05, 0), (w - .06, h, d - .06), SLATE, chamfer=.01)
    course = .21
    for row in range(5):                       # sillares en las cuatro caras
        y = course * (row + .5) - .04
        for side in (1, -1):
            x = -w / 2 - (.12 if row % 2 else 0)
            while x < w / 2 - .02:
                bw = rng.uniform(.24, .36)
                l, r = max(x, -w / 2), min(x + bw, w / 2)
                if r - l > .06:
                    m.box(((l + r) / 2, y, side * (d / 2 - .02)), (r - l - .014, course - .014, .07),
                          rng.choice([STONE, SLATE, GREY]), chamfer=.014, edge=GREY, jitter=.005)
                x += bw
            z = -d / 2 + (.1 if row % 2 else 0)
            while z < d / 2 - .1:
                bw = rng.uniform(.24, .36)
                r = min(z + bw, d / 2)
                m.box((side * (w / 2 - .02), y, (z + r) / 2), (.07, course - .014, r - z - .014),
                      rng.choice([STONE, SLATE, GREY]), chamfer=.014, edge=GREY, jitter=.005)
                z += bw
    for side in (1, -1):                       # timpanos y techo a dos aguas, cumbrera de z a z
        prism(m, [(-w / 2, h - .06), (w / 2, h - .06), (0, h + .5)], side * (d / 2 - .06) - .03, side * (d / 2 - .06) + .03, STONE)
    slope = math.degrees(math.atan2(.56, w / 2))
    for side in (1, -1):
        for row in range(4):
            t = (row + .5) / 4
            z = -d / 2 - .1
            while z < d / 2 + .06:
                sw = rng.uniform(.2, .3)
                m.box((side * (w / 2 + .1) * (1 - t), h - .08 + t * .62 + .03, z + sw / 2), (.3, .035, sw - .012),
                      rng.choice([IRON, SLATE, SLATE]), roll=-side * (slope + 4), chamfer=.008, edge=GREY)
                z += sw
    m.tube([(0, h + .57, -d / 2 - .1), (0, h + .57, d / 2 + .1)], .05, IRON, sides=6)
    # puerta con marco, herrajes y calavera
    z = d / 2 + .02
    for x in (-.31, .31):
        m.box((x, .42, z), (.1, .92, .09), GREY, chamfer=.014, edge=SILVER)
    m.box((0, .92, z), (.8, .12, .1), GREY, chamfer=.014, edge=SILVER)
    for k in range(4):
        m.box((-.195 + k * .13, .42, z), (.122, .86, .05), rng.choice([WARM, WOOD]), chamfer=.006, edge=OAK)
    for y in (.16, .7):
        m.box((0, y, z + .032), (.5, .07, .016), IRON, chamfer=0)
        for k in range(4):
            ball(m, (-.195 + k * .13, y, z + .045), .016, GREY)
    skull(m, at(0, .45, z + .03), .2)
    m.box((0, -.02, z + .13), (.8, .09, .26), STONE, chamfer=.016, edge=GREY)
    # barriles de polvora: pila y uno abierto con su pala
    for x, y in ((-.98, .13), (-.69, .13), (-.835, .37)):
        powder_keg(m, (x, y, d / 2 + .22), (0, 0, 1))
    ox, oz = .78, d / 2 + .3
    cask(m, (ox, .17, oz), (0, 1, 0), .38, .16, wood=IRON, hoop=DEEPRED, head=BLACK, hoops=(-.4, -.16, .16, .4), sides=10)
    m.tube([(ox, .36, oz), (ox, .4, oz), (ox, .43, oz)], [.13, .07, .01], BLACK, sides=8)
    m.tube([(ox + .02, .4, oz), (ox + .16, .6, oz + .05)], .013, OAK, sides=5)
    return [m.build()]


def workbench():
    """Banco de trabajo con un mosquete desarmado, morsa, herramientas y farol; banquito al lado. 1.4 de ancho."""
    m, g = Model("Workbench"), Model("GlowA")
    y = .62
    for k, z in enumerate((-.24, -.08, .08, .24)):
        m.box((rng.uniform(-.015, .015), y, z), (1.4, .05, .15), [WARM, OAK, WARM, WOOD][k], chamfer=.01, edge=PALE)
    for x in (-.58, .58):
        for z in (-.24, .24):
            m.box((x, .28, z), (.08, .64, .08), BROWN, chamfer=.01, edge=OAK)
        m.box((x, .2, 0), (.05, .06, .44), BROWN, chamfer=.008)
    m.box((0, .5, .24), (1.1, .15, .05), WOOD, chamfer=.01, edge=OAK)
    for x in (-.28, .28):                      # cajones
        m.box((x, .5, .275), (.44, .11, .02), OAK, chamfer=.006, edge=PALE)
        ball(m, (x, .5, .295), .02, GOLD)
    top = y + .025
    # mosquete desarmado: culata, cano y llave separados
    flat = at(0, 0, 0, roll=90) @ at(0, 0, 0, yaw=180)
    musket(m, at(.6, top + .045, -.2) @ flat @ Matrix.Scale(.9, 4), barrel=False, lock=False)
    m.tube([(-.52, top + .03, .04), (.22, top + .03, .07)], .028, SLATE, sides=8, cap_color=DARK)
    for k, (x, z) in enumerate(((.34, .05), (.43, .12), (.36, .17))):
        m.box((x, top + .012, z), (.09 - k * .02, .02, .035), SILVER, yaw=20 + k * 35, chamfer=0)
    vise(m, (-.56, top, .17), yaw=0)
    # martillo y limas
    m.tube([(-.3, top + .02, .2), (-.06, top + .02, .16)], .013, OAK, sides=5)
    m.box((-.31, top + .025, .2), (.045, .05, .11), IRON, yaw=-9, chamfer=.006, edge=GREY)
    for k in range(2):
        m.box((.1 + k * .06, top + .01, .19), (.02, .014, .15), SILVER, yaw=12 - k * 20, chamfer=0)
        m.tube([(.1 + k * .06, top + .012, .25), (.115 + k * .04, top + .012, .31)], .014, RUST, sides=5)
    shot_bowl(m, (.56, top, .12))
    # farol apoyado
    lx, lz = .6, -.06
    lathe(m, (lx, top, lz), [(.065, 0), (.065, .02)], IRON, sides=6)
    lathe(m, (lx, top + .16, lz), [(.07, 0), (.02, .05)], IRON, sides=6)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        m.box((lx + math.cos(a) * .05, top + .09, lz + math.sin(a) * .05), (.011, .15, .011), IRON, chamfer=0)
    m.tube([(lx - .04, top + .2, lz), (lx, top + .27, lz), (lx + .04, top + .2, lz)], .006, IRON, sides=4)
    g.box((lx, top + .09, lz), (.078, .13, .078), YELLOW, chamfer=0)
    # banquito
    sx, sz = .2, .62
    lathe(m, (sx, .34, sz), [(.14, 0), (.15, .02), (.14, .045)], OAK, sides=10, cap=PALE)
    for k in range(3):
        a = 2 * math.pi * k / 3 + .4
        m.tube([(sx + math.cos(a) * .08, .35, sz + math.sin(a) * .08), (sx + math.cos(a) * .14, -.04, sz + math.sin(a) * .14)], .019, BROWN, sides=5)
    return [m.build(), g.build()]


def grindstone():
    """Piedra de afilar a manivela sobre caballete, con batea de agua, un sable apoyado y un balde. 1.1 de ancho."""
    m = Model("Grindstone")
    for z in (-.14, .14):
        for s in (-1, 1):
            m.box((s * .24, .27, z), (.07, .66, .06), BROWN, roll=s * 24, chamfer=.01, edge=OAK)
        m.box((0, .53, z), (.5, .07, .07), WARM, chamfer=.01, edge=OAK)
        m.box((0, .12, z), (.66, .05, .05), WOOD, chamfer=.008, edge=OAK)
    m.tube([(0, .58, -.055), (0, .58, -.04), (0, .58, .04), (0, .58, .055)], [.29, .31, .31, .29], STONE, sides=18, cap_color=GREY)
    m.tube([(0, .58, -.07), (0, .58, .07)], .05, IRON, sides=8)
    m.tube([(0, .58, -.2), (0, .58, .26), (.02, .42, .28), (.02, .42, .38)], .018, IRON, sides=6)     # eje y manivela
    m.tube([(.02, .42, .31), (.02, .42, .42)], .026, OAK, sides=7)
    m.box((0, .26, 0), (.5, .03, .18), WOOD, chamfer=.006)                                            # batea
    for z in (-.09, .09):
        m.box((0, .31, z), (.5, .11, .025), WARM, chamfer=.006, edge=OAK)
    for x in (-.25, .25):
        m.box((x, .31, 0), (.025, .11, .2), WARM, chamfer=.006, edge=OAK)
    m.box((0, .325, 0), (.47, .012, .16), (2, 1), chamfer=0)
    cutlass(m, at(-.36, .12, .28, roll=-38, pitch=-12), long=.6)
    # balde con agua
    bx, bz = .56, .12
    m.tube([(bx, -.04, bz), (bx, .22, bz)], [.1, .135], OAK, sides=10, cap_color=(2, 1))
    for y, r in ((.02, .115), (.16, .134)):
        m.tube([(bx, y, bz), (bx, y + .025, bz)], r, IRON, sides=10, caps=False)
    m.tube([(bx - .13, .21, bz), (bx - .08, .33, bz), (bx + .08, .33, bz), (bx + .13, .21, bz)], .009, IRON, sides=4)
    return [m.build()]


def crate():
    """Cajon largo abierto con paja y tres mosquetes; la tapa apoyada al costado. 1.3 de largo."""
    m = Model("Crate")
    L, W, H = 1.36, .52, .34
    m.box((0, .03, 0), (L, .05, W), WOOD, chamfer=.006)
    for z in (-W / 2, W / 2):
        for y in (.11, .25):
            m.box((0, y, z), (L, .125, .03), rng.choice([WARM, OAK]), chamfer=.007, edge=PALE)
        for x in (-.48, .48):
            m.box((x, .18, z + math.copysign(.022, z)), (.08, .3, .02), WOOD, chamfer=.006, edge=OAK)
    for x in (-L / 2, L / 2):
        for y in (.11, .25):
            m.box((x, y, 0), (.03, .125, W), WARM, chamfer=.007, edge=PALE)
        m.tube([(x * 1.02, .2, -.08), (x * 1.06, .15, -.05), (x * 1.06, .15, .05), (x * 1.02, .2, .08)], .012, ROPE, sides=5)
    m.box((0, .2, 0), (L - .05, .06, W - .05), MUSTARD, chamfer=.02, jitter=.01)
    for k in range(34):                        # paja
        x, z = rng.uniform(-.6, .6), rng.uniform(-.2, .2)
        m.box((x, .24, z), (.13, .012, .014), rng.choice([YELLOW, GOLD, LINEN]), yaw=rng.uniform(0, 180), roll=rng.uniform(-18, 18), chamfer=0)
    # culatas hacia adentro: el del medio va encima de los otros dos
    for end, yaw, y, z in ((1, 180, .27, .19), (-1, 180, .27, -.19), (1, 25, .33, -.03)):
        musket(m, at(end * .57, y, z, yaw=0 if end > 0 else 180) @ at(0, 0, 0, roll=90) @ at(0, 0, 0, yaw=yaw) @ Matrix.Scale(.94, 4))
    start = m.mark()                           # tapa apoyada atras
    for k in range(3):
        m.box((0, .09 + k * .165, 0), (L, .155, .025), [WARM, OAK, WARM][k], chamfer=.007, edge=PALE)
    for x in (-.48, .48):
        m.box((x, .255, .022), (.08, .46, .02), WOOD, chamfer=.006, edge=OAK)
    m.transform_from(start, at(.12, -.02, -W / 2 - .2, pitch=16))
    return [m.build()]


def shooting_range():
    """Muelle de tiro: baranda con horquillas y dos mosquetes apuntando al mar, mesa de municion, balas apiladas y poste con farol."""
    m, g = Model("Range"), Model("GlowA")
    plank_deck(m, X0, X1, Z0, Z1, TOP, steps_x=-.5)
    zr = Z1 + .16
    xs = [X0 + .3 + k * .62 for k in range(6)]
    for x in xs:
        m.box((x, TOP + .24, zr), (.07, .5, .07), BROWN, chamfer=.008, edge=OAK)
    m.box(((xs[0] + xs[-1]) / 2, TOP + .5, zr), (xs[-1] - xs[0] + .16, .05, .16), OAK, chamfer=.01, edge=PALE)
    m.box(((xs[0] + xs[-1]) / 2, TOP + .26, zr), (xs[-1] - xs[0] + .1, .05, .04), WOOD, chamfer=.006, edge=OAK)
    for x, yaw in ((-2.2, 8), (-.95, -6)):     # puestos: horquilla + mosquete hacia las balsas
        for s in (-1, 1):
            m.tube([(x, TOP + .52, zr), (x + s * .05, TOP + .6, zr), (x + s * .055, TOP + .68, zr)], .011, IRON, sides=5)
        musket(m, at(x, TOP + .62, zr, yaw=180 + yaw) @ at(0, 0, 0, pitch=90) @ at(0, -.72, 0, yaw=0))
    # mesa de municion
    tx, tz = -1.6, -2.25
    m.box((tx, TOP + .42, tz), (.62, .04, .4), WARM, chamfer=.01, edge=OAK)
    for x in (-.25, .25):
        for z in (-.14, .14):
            m.box((tx + x, TOP + .2, tz + z), (.05, .42, .05), BROWN, chamfer=.006)
    shot_bowl(m, (tx - .18, TOP + .44, tz))
    horn(m, (tx + .05, TOP + .44, tz + .1), yaw=-20)
    pistol(m, at(tx + .2, TOP + .47, tz - .08, pitch=90, yaw=20) @ at(0, 0, 0, yaw=90))
    # balas de canon en piramide sobre bandeja
    px, pz = .05, -2.2
    m.box((px, TOP + .02, pz), (.5, .05, .5), BROWN, chamfer=.01, edge=OAK)
    r = .075
    for n, y in ((3, 0), (2, 1), (1, 2)):
        for i in range(n):
            for j in range(n):
                c = (px + (i - (n - 1) / 2) * r * 2, TOP + .11 + y * r * 1.45, pz + (j - (n - 1) / 2) * r * 2)
                m.tube([(c[0], c[1] + r * k, c[2]) for k in (-1, -.6, .6, 1)], [r * .4, r * .9, r * .9, r * .4], IRON, sides=8)
    # poste con farol y banderin
    post = m.log((-2.95, TOP, -2.0), 1.4, .045, lean=0, sides=7)
    m.box((-2.78, TOP + 1.3, -2.0), (.4, .05, .05), BROWN, chamfer=.008, edge=OAK)
    hanging_lantern(m, g, (-2.63, TOP + 1.28, -2.0), drop=.06)
    sheet(m, lambda u, v: (-2.95 + .015, TOP + 1.28 - u * .5, -2.03 - v * .34 * (1 - .12 * u) + .0), 4, 3, lambda i, j: DEEPRED if j != 1 else CREAM)
    return [m.build(), g.build()]


def target():
    """Balsa con diana de madera y silueta de pirata llena de agujeros; flota (linea de agua en y=0). Frente a +z."""
    m = Model("Target")
    for k in range(5):
        x = -.6 + k * .3
        m.tube([(x, 0, -.5 - rng.uniform(0, .07)), (x, 0, .5 + rng.uniform(0, .07))], .13, rng.choice(TIMBER), sides=8, cap_color=OAK)
    for z in (-.32, .32):
        m.box((0, .14, z), (1.5, .05, .12), WOOD, chamfer=.008, edge=OAK)
        for x in (-.45, .15, .45):
            m.tube([(x - .06, .17, z - .08), (x + .06, .17, z + .08)], .014, ROPE, sides=5)
    # diana
    cx, cy = -.36, .72
    for s in (-1, 1):
        m.tube([(cx + s * .3, .1, .12), (cx + s * .1, 1.2, -.02)], .032, BROWN, sides=6, cap_color=OAK)
    m.tube([(cx, .1, -.42), (cx, 1.05, -.04)], .032, WOOD, sides=6)
    for i, (r, color) in enumerate(((.36, CREAM), (.28, DEEPRED), (.19, CREAM), (.1, DEEPRED))):
        m.tube([(cx, cy, .06), (cx, cy, .1 + i * .012)], r, color, sides=18)
    for a, r in ((.5, .07), (2.2, .15), (3.6, .23), (5.1, .12), (1.4, .3)):
        m.tube([(cx + math.cos(a) * r, cy + math.sin(a) * r, .1), (cx + math.cos(a) * r, cy + math.sin(a) * r, .145)], .02, BLACK, sides=6)
    # silueta de pirata recortada en tabla
    board, shots = Model("Board"), Model("Shots")
    px = .42
    prism(board, [(x + px, y) for x, y in ((-.2, .12), (.2, .12), (.2, .62), (.25, .84), (.1, .9), (.12, 1.04), (.28, 1.1), (.14, 1.17),
                                           (.08, 1.3), (-.08, 1.3), (-.14, 1.17), (-.28, 1.1), (-.12, 1.04), (-.1, .9), (-.25, .84), (-.2, .62))], 0, .045, WARM)
    for x, y, r in ((-.09, .74, .03), (.06, .5, .035), (.1, .78, .028), (-.02, .98, .028), (-.06, .34, .03)):
        shots.tube([(x + px, y, -.2), (x + px, y, .2)], r, DARK, sides=7)
    prism(m, [(px - .2, .42), (px + .2, .42), (px + .2, .5), (px - .2, .5)], .045, .06, DEEPRED)
    prism(m, [(px - .12, 1.06), (px + .12, 1.06), (px + .09, 1.12), (px - .09, 1.12)], .045, .06, DEEPRED)
    m.tube([(px, .1, -.3), (px, .85, -.01)], .03, BROWN, sides=6)
    return [m.build(), carve(board, shots)]


if __name__ == "__main__":
    lp.run({"Armory_Shop": shop, "Armory_Rack": rack, "Armory_Magazine": magazine, "Armory_Workbench": workbench,
            "Armory_Grindstone": grindstone, "Armory_Crate": crate, "Armory_Range": shooting_range, "Armory_Target": target})
