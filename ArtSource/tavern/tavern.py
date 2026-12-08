"""Modelos del escenario Taberna (capitulos 12-13). Uso:
blender -b --factory-startup -P tavern.py            -> exporta los OBJ a Assets/Scenarios/Models
blender -b --factory-startup -P tavern.py -- shots D -> ademas un preview por modelo en la carpeta D

Partes "Glow*" (faroles, vela) y "GlowMolten" (brasas del fogon) llevan en Unity material brillante + una luz
por objeto (ScenarioSetup.DressOwnModel): por eso cada farol que deba iluminar es un Model aparte.
"""
import math
import os
import sys

from mathutils import Euler, Matrix, Vector

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lowpoly as lp  # noqa: E402
from lowpoly import *  # noqa: E402,F403

BOTTLE, AMBER = (6, 6), ORANGE
FOAM = CREAM
ROAST, ROAST_HI = RUST, (2, 3)
EMBER = ORANGE
BREAD, CRUST = (2, 4), (1, 4)   # TAN es marron oscuro: el pan parecia piedra
STEW = RED
STAVES = [WOOD, WARM, BROWN]


# ---------- piezas chicas reusadas por varios modelos ----------

def mug(m, c, foam=True):
    """Jarra de madera con fleje y asa; c = centro de la base."""
    x, y, z = c
    lathe(m, (x, y, z), [(.042, 0), (.046, .1)], rng.choice([WOOD, WARM]), sides=8, cap=FOAM if foam else DARK)
    lathe(m, (x, y + .03, z), [(.047, 0), (.047, .014)], IRON, sides=8)
    m.tube([(x + .045, y + .03, z), (x + .085, y + .055, z), (x + .045, y + .085, z)], .01, IRON, sides=4)
    if foam:                                   # espuma que rebalsa un poco
        ball(m, (x + rng.uniform(-.01, .01), y + .105, z), .036, FOAM, .45)


def bottle(m, c, color=BOTTLE):
    lathe(m, c, [(.04, 0), (.045, .11), (.02, .16), (.015, .21)], color, sides=7, cap=BROWN)


def stool(m, c, h=.42):
    """Taburete de tres patas con asiento redondo."""
    x, y, z = c
    for k in range(3):
        a = 2 * math.pi * k / 3 + .4
        m.tube([(x + math.cos(a) * .11, y, z + math.sin(a) * .11), (x + math.cos(a) * .06, y + h, z + math.sin(a) * .06)], .016, BROWN, sides=5)
    lathe(m, (x, y + h, z), [(.14, 0), (.14, .035)], rng.choice([WOOD, OAK]), sides=10, cap=OAK)


def chair(m, matrix):
    """Silla con respaldo armada en el origen (frente +z, respaldo atras) y llevada a su lugar con matrix."""
    start = m.mark()
    for x in (-.14, .14):
        for z in (-.14, .14):
            m.box((x, .19, z), (.04, .38, .04), BROWN, chamfer=.006)
        m.box((x, .62, -.14), (.04, .48, .04), BROWN, chamfer=.006)     # postes del respaldo
    m.box((0, .4, 0), (.34, .04, .34), rng.choice([WOOD, OAK]), chamfer=.008, edge=PALE)
    for y in (.62, .78):
        m.box((0, y, -.14), (.3, .07, .025), WOOD, chamfer=.006, edge=OAK)
    m.transform_from(start, matrix)


def at(x, y, z, yaw=0, pitch=0, roll=0):
    """Matriz de lugar (grados) para transform_from."""
    return Matrix.Translation(Vector((x, y, z))) @ Euler(
        (math.radians(pitch), math.radians(yaw), math.radians(roll)), 'ZXY').to_matrix().to_4x4()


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


def plate(m, c, color=PALE):
    lathe(m, c, [(.05, 0), (.075, .015), (.075, .02)], color, sides=10, cap=color)


# ---------- modelos ----------

def bar():
    """Barra al aire libre: mostrador de tablas con jarras, tres barriles con canilla, estante de botellas,
    dos faroles colgados y taburetes al frente. Frente a +z, 1.8 de ancho, 1.9 de alto."""
    m, ga, gb = Model("TavernBar"), Model("GlowA"), Model("GlowB")
    w = 1.8
    for x in (-w / 2, w / 2):                  # cobertizo (techo corto: la camara mira de arriba)
        m.log((x, -.15, -.08), 1.72, .045, lean=.01, sides=7)
        m.log((x, -.15, -.55), 2.0, .05, lean=.01, sides=7)
    m.box((0, 1.55, -.08), (w + .2, .07, .07), WOOD, chamfer=.01, edge=OAK)
    m.box((0, 1.83, -.55), (w + .2, .07, .07), WOOD, chamfer=.01, edge=OAK)
    shed_roof(m, w, -.08, -.55, 1.55, 1.83)
    plank_wall(m, w, -.55, 1.8)
    # estante con botellas sobre los barriles
    m.box((0, 1.18, -.47), (w - .3, .04, .14), OAK, chamfer=.006, edge=PALE)
    for k in range(9):
        x = -.68 + k * .17 + rng.uniform(-.03, .03)
        bottle(m, (x, 1.2, -.47), rng.choice([BOTTLE, BOTTLE, AMBER, GREEN]))
    # tres barriles acostados con canilla sobre un caballete
    for x in (-.55, 0, .55):
        for z in (-.38, -.12):
            m.box((x, .2, z), (.36, .04, .05), BROWN, chamfer=.006)
        for s in (-1, 1):
            m.box((x + s * .15, .1, -.25), (.04, .26, .3), BROWN, chamfer=.006)
        cask(m, (x, .41, -.25), (0, 0, 1), .44, .18, wood=rng.choice(STAVES))
        m.tube([(x, .37, -.03), (x, .37, .03), (x, .33, .05)], .014, GOLD, sides=5)
        m.box((x, .41, .03), (.014, .06, .014), BROWN, chamfer=0)
    # mostrador: frente de tablas verticales + tapa
    x = -.85
    while x < .85:
        tw = rng.uniform(.13, .18)
        tw = min(tw, .86 - x)
        m.box((x + tw / 2, .22, .33), (tw - .012, .55, .035), rng.choice([WOOD, WARM, BROWN]), chamfer=.006, edge=OAK)
        x += tw
    for s in (-1, 1):
        m.box((s * .85, .22, .18), (.035, .55, .3), WARM, chamfer=.006, edge=OAK)
    m.box((0, .52, .2), (1.82, .06, .4), OAK, chamfer=.012, edge=PALE)
    m.box((0, .1, .34), (1.74, .06, .03), DARK, chamfer=.006)        # zocalo
    for x in (-.6, -.2, .15, .55):
        mug(m, (x + rng.uniform(-.04, .04), .55, .22 + rng.uniform(-.05, .06)), foam=rng.random() < .75)
    bottle(m, (-.4, .55, .12), AMBER)
    m.box((.35, .555, .1), (.18, .012, .12), LINEN, yaw=20, chamfer=0)  # trapo
    # faroles colgados del travesano del frente
    hanging_lantern(m, ga, (-w / 2 + .18, 1.52, -.05))
    hanging_lantern(m, gb, (w / 2 - .18, 1.52, -.05))
    for x in (-.55, 0, .55):
        stool(m, (x + rng.uniform(-.05, .05), -.05, .62))
    return [m.build(), ga.build(), gb.build()]


def hearth():
    """Fogon de la taberna: ronda de piedras con brasas y llamas, cerdo al asador con manivela, caldero de guiso
    en tripode, lena y un tronco de asiento. Frente a +z, 2 de ancho."""
    m, g = Model("TavernHearth"), Model("GlowMolten")
    # ronda de piedras y ceniza
    for k in range(12):
        a = 2 * math.pi * k / 12 + rng.uniform(-.1, .1)
        ball(m, (math.cos(a) * .36, -.02, .05 + math.sin(a) * .36), rng.uniform(.08, .1), rng.choice([STONE, SLATE, GREY]), .6)
    lathe(m, (0, -.05, .05), [(.32, 0), (.32, .04)], BLACK, sides=12, cap=SLATE)
    for k in range(5):                         # lenos en estrella, puntas quemadas
        a = 2 * math.pi * k / 5 + .3
        out = Vector((math.cos(a) * .3, .0, .05 + math.sin(a) * .3))
        m.tube([out, Vector((math.cos(a) * .1, .1, .05 + math.sin(a) * .1))], .035, BROWN, sides=6, cap_color=BLACK)
    for _ in range(8):                         # brasas
        ball(g, (rng.uniform(-.14, .14), .04, .05 + rng.uniform(-.14, .14)), rng.uniform(.03, .05), EMBER)
    for k, (h, r) in enumerate(((.34, .1), (.24, .08), (.2, .07))):  # llamas
        a = 2 * math.pi * k / 3
        g.box((math.cos(a) * .05, .04 + h / 2, .05 + math.sin(a) * .05), (r, h, r), EMBER, yaw=rng.uniform(0, 90), taper=.15, chamfer=0)
    # asador: horquetas, espeton y cerdo
    sy = .72
    for x in (-.6, .6):
        m.log((x, -.05, .05), sy + .05, .035, lean=0, sides=6)
        for s in (-1, 1):
            m.tube([(x, sy - .04, .05), (x + s * .05 * (1 if x < 0 else -1), sy + .12, .05 + s * .04)], .02, BROWN, sides=5)
    m.tube([(-.7, sy, .05), (.72, sy, .05)], .014, IRON, sides=5)
    m.tube([(.72, sy, .05), (.72, sy - .12, .05), (.82, sy - .12, .05)], .012, IRON, sides=5)
    xs = (-.3, -.26, -.15, 0, .14, .24, .3)
    m.tube([(x, sy - .01, .05) for x in xs], [.04, .1, .135, .145, .13, .1, .05], ROAST, sides=10, cap_color=ROAST_HI)
    for x, s in ((-.18, 1), (.18, 1), (-.18, -1), (.18, -1)):   # patitas atadas
        m.tube([(x, sy - .08, .05 + s * .06), (x + (.12 if x > 0 else -.12), sy - .1, .05 + s * .05)], .025, ROAST, sides=5, cap_color=CREAM)
    for x in (-.1, .1):                        # amarres de cuerda alrededor del lomo
        ring = [2 * math.pi * k / 9 for k in range(10)]
        m.tube([(x, sy + .15 * math.sin(a), .05 + .15 * math.cos(a)) for a in ring], .01, ROPE, sides=4, caps=False)
    # caldero en tripode a la izquierda
    cx, cz = -1.0, -.25
    for k in range(3):
        a = 2 * math.pi * k / 3 + .5
        m.tube([(cx + math.cos(a) * .32, -.05, cz + math.sin(a) * .32), (cx, .95, cz)], .022, BROWN, sides=5)
    m.tube([(cx, .95, cz), (cx, .62, cz)], .008, IRON, sides=4)
    lathe(m, (cx, .26, cz), [(.1, 0), (.19, .08), (.21, .2), (.18, .3), (.19, .32)], BLACK, sides=12, cap=STEW)
    m.tube([(cx - .19, .58, cz), (cx, .66, cz), (cx + .19, .58, cz)], .008, IRON, sides=4)
    m.tube([(cx + .05, .5, cz), (cx + .2, .75, cz + .05)], .012, OAK, sides=5)          # cucharon
    for _ in range(3):
        ball(m, (cx + rng.uniform(-.1, .1), .57, cz + rng.uniform(-.1, .1)), .03, rng.choice([ORANGE, LIME, CREAM]), .6)
    # lena a la derecha
    for layer, n in enumerate((4, 3, 2)):
        for k in range(n):
            z = -.45 + (k + layer * .5) * .12
            m.tube([(1.0, .03 + layer * .09, z), (1.45, .03 + layer * .09, z + rng.uniform(-.03, .03))], .045,
                   rng.choice([BROWN, WOOD]), sides=6, cap_color=TAN)
    # tronco de asiento y jarra olvidada
    m.tube([(-.35, .06, .78), (.45, .06, .74)], .11, BROWN, sides=8, cap_color=TAN)
    mug(m, (.62, -.05, .7), foam=False)
    return [m.build(), g.build()]


def feast():
    """Mesa larga de caballete con dos bancos: pollo asado, pan, frutas, platos, jarras y una vela.
    Frente a +z, 1.5 de largo en x."""
    m, g = Model("TavernFeast"), Model("GlowCandle")
    top = .62
    for k, z in enumerate((-.17, 0, .17)):
        m.box((rng.uniform(-.02, .02), top, z), (1.45, .05, .165), rng.choice([WOOD, OAK, WARM]), chamfer=.01, edge=PALE)
    for x in (-.55, .55):                      # caballetes en X
        for r in (22, -22):
            m.box((x, top / 2 - .03, 0), (.05, .7, .05), BROWN, roll=0, pitch=r, chamfer=.006)
        m.box((x, top - .05, 0), (.06, .05, .5), BROWN, chamfer=.006)
    for z in (-.45, .45):                      # bancos
        m.box((0, .36, z), (1.35, .045, .18), rng.choice([WOOD, WARM]), chamfer=.008, edge=OAK)
        for x in (-.55, .55):
            m.box((x, .17, z), (.05, .36, .15), BROWN, chamfer=.006)
    t = top + .025
    # fuente con pollo asado
    lathe(m, (0, t, 0), [(.12, 0), (.17, .02), (.17, .03)], IRON, sides=12, cap=GREY)
    ball(m, (0, t + .1, 0), .09, ROAST, .75)
    for s in (-1, 1):
        m.tube([(s * .06, t + .09, .05), (s * .12, t + .1, .11)], .025, ROAST_HI, sides=5, cap_color=CREAM)
    # pan, frutas, platos, jarras, botella
    for x, z in ((-.42, -.05), (-.3, .08)):
        m.tube([(x - .07, t + .03, z), (x, t + .05, z), (x + .07, t + .03, z)], [.035, .045, .035], BREAD, sides=7, cap_color=CRUST)
    lathe(m, (.42, t, -.05), [(.05, 0), (.1, .05)], WOOD, sides=10, cap=DARK)
    for c in (RED, YELLOW, RED, LIME):
        ball(m, (.42 + rng.uniform(-.05, .05), t + .07, -.05 + rng.uniform(-.05, .05)), .035, c)
    for x, z in ((-.5, .17), (-.15, .17), (.2, .17), (-.35, -.17), (.05, -.17)):
        plate(m, (x, t, z))
    for x, z in ((-.62, .05), (-.05, .19), (.3, .16), (.25, -.18), (.62, .05)):
        mug(m, (x, t, z), foam=rng.random() < .6)
    bottle(m, (.15, t, -.02), AMBER)
    # vela en candelero
    lathe(m, (-.2, t, -.08), [(.04, 0), (.015, .03)], GOLD, sides=8)
    lathe(m, (-.2, t + .03, -.08), [(.018, 0), (.018, .1)], CREAM, sides=8)
    g.box((-.2, t + .155, -.08), (.025, .05, .025), YELLOW, taper=.2, chamfer=0)
    # jarra caida al lado del banco
    m.tube([(.75, .04, .62), (.85, .04, .66)], .045, WARM, sides=8, cap_color=DARK)
    lathe(m, (.95, -.045, .7), [(.12, 0), (.12, .005)], MUSTARD, sides=10)
    return [m.build(), g.build()]


def dice_table():
    """Mesa de dados: mesa cuadrada con dados, cubilete, pilas de monedas, naipes y jarras; dos sillas, una volcada
    en el piso. Frente a +z."""
    m, g = Model("TavernDice"), Model("GlowCandle")
    top = .6
    for x in (-.28, .28):
        for z in (-.28, .28):
            m.box((x, top / 2 - .03, z), (.05, top - .03, .05), BROWN, chamfer=.006)
    for z in (-.24, -.08, .08, .24):
        m.box((0, top, z), (.72, .045, .155), rng.choice([WOOD, OAK, WARM]), chamfer=.008, edge=PALE)
    t = top + .022
    for x, z, yaw in ((-.05, .05, 20), (.05, .1, -35), (0, -.02, 55)):  # dados
        m.box((x, t + .018, z), (.036, .036, .036), WHITE, yaw=yaw, chamfer=.005, edge=SILVER)
    lathe(m, (-.18, t, .08), [(.05, 0), (.055, .1)], BROWN, sides=8, cap=DARK)   # cubilete
    for x, z, n in ((.2, -.15, 5), (.24, -.08, 3), (-.22, -.18, 4)):            # monedas
        for k in range(n):
            lathe(m, (x + rng.uniform(-.004, .004), t + k * .012, z), [(.028, 0), (.028, .011)], GOLD, sides=8)
    for _ in range(4):
        lathe(m, (rng.uniform(-.25, .25), t, rng.uniform(-.25, .25)), [(.028, 0), (.028, .01)], GOLD, sides=8)
    for k in range(5):                         # naipes
        m.box((.05 + k * .035, t + .002 + k * .002, -.2 + k * .01), (.06, .004, .09), rng.choice([CREAM, WHITE]), yaw=rng.uniform(-40, 40), chamfer=0)
    mug(m, (-.25, t, -.05))
    mug(m, (.25, t, .2), foam=False)
    lathe(m, (.0, t, -.26), [(.035, 0), (.015, .03)], IRON, sides=8)            # cabo de vela
    lathe(m, (.0, t + .03, -.26), [(.015, 0), (.015, .05)], CREAM, sides=8)
    g.box((.0, t + .1, -.26), (.022, .045, .022), YELLOW, taper=.2, chamfer=0)
    chair(m, at(-.5, -.05, .05, yaw=90))                     # mirando a la mesa
    chair(m, at(.62, -.03, .15, yaw=-70, roll=90))           # volcada de costado
    stool(m, (.05, -.05, .55), h=.38)
    m.tube([(-.5, .0, .55), (-.38, .0, .62)], .044, WARM, sides=8, cap_color=DARK)  # jarra caida
    lathe(m, (-.3, -.045, .66), [(.1, 0), (.1, .005)], MUSTARD, sides=10)
    return [m.build(), g.build()]


TOP = .93                                     # misma altura que los muelles de Mercado/Fabrica/Destileria
X0, X1, Z0, Z1 = -3.1, .55, -1.85, -3.15      # coordenadas de Game (orilla derecha)


def terrace():
    """Terraza sobre el muelle: baranda al mar, guirnalda de faroles entre dos postes altos, mesa larga con
    bancos y jarras, y un barril con canilla sobre caballete."""
    m, ga, gb, gc = Model("Terrace"), Model("GlowA"), Model("GlowB"), Model("GlowC")
    plank_deck(m, X0, X1, Z0, Z1, TOP, steps_x=-.5)
    # baranda del lado del mar (deja libre la punta de los pilotes)
    zr = Z1 + .14
    xs = [X0 + .3 + k * .55 for k in range(7)]
    for x in xs:
        m.box((x, TOP + .22, zr), (.05, .45, .05), BROWN, chamfer=.006, edge=OAK)
    for y in (TOP + .22, TOP + .42):
        m.box(((xs[0] + xs[-1]) / 2, y, zr), (xs[-1] - xs[0] + .1, .045, .04), WOOD, chamfer=.006, edge=OAK)
    # postes altos con guirnalda de faroles
    pa, pb = Vector((-2.95, TOP, -2.0)), Vector((.4, TOP, -2.0))
    ta = m.log(tuple(pa), 1.45, .045, lean=0, sides=7)
    tb = m.log(tuple(pb), 1.45, .045, lean=0, sides=7)
    m.sag(ta, tb, .28)
    for t, g in ((.25, ga), (.5, gb), (.75, gc)):
        p = ta.lerp(tb, t) - Vector((0, .28 * 4 * t * (1 - t), 0))
        hanging_lantern(m, g, p, drop=.06)
    for k in range(9):                         # banderines entre faroles
        t = (k + .5) / 9
        p = ta.lerp(tb, t) - Vector((0, .28 * 4 * t * (1 - t) + .05, 0))
        m.box(p, (.08, .1, .006), rng.choice([RED, YELLOW, BLUE, CREAM]), taper=.1, chamfer=0)
    # mesa larga con bancos
    tz, tx = -2.55, -1.75
    m.box((tx, TOP + .5, tz), (1.3, .045, .34), OAK, chamfer=.01, edge=PALE)
    for x in (tx - .5, tx + .5):
        m.box((x, TOP + .25, tz), (.05, .5, .26), BROWN, chamfer=.006)
    for z in (tz - .32, tz + .32):
        m.box((tx, TOP + .3, z), (1.2, .04, .14), rng.choice([WOOD, WARM]), chamfer=.008, edge=OAK)
        for x in (tx - .48, tx + .48):
            m.box((x, TOP + .14, z), (.045, .3, .12), BROWN, chamfer=.006)
    for x, z in ((-2.25, -.08), (-1.95, .1), (-1.6, -.1), (-1.3, .06)):
        mug(m, (x, TOP + .525, tz + z), foam=rng.random() < .7)
    plate(m, (-1.8, TOP + .525, tz - .05))
    bottle(m, (-2.05, TOP + .525, tz - .06), AMBER)
    # barril con canilla para servir en la terraza + uno de repuesto
    bx, bz = -.35, -2.6
    for s in (-1, 1):
        m.box((bx + s * .15, TOP + .12, bz), (.04, .26, .32), BROWN, chamfer=.006)
    cask(m, (bx, TOP + .42, bz), (0, 0, 1), .44, .18, wood=WARM)
    m.tube([(bx, TOP + .38, bz + .22), (bx, TOP + .38, bz + .28), (bx, TOP + .34, bz + .3)], .014, GOLD, sides=5)
    cask(m, (bx + .45, TOP + .2, bz + .1), (0, 1, 0), .4, .17, wood=rng.choice(STAVES))
    mug(m, (bx + .45, TOP + .4, bz + .1))
    return [m.build(), ga.build(), gb.build(), gc.build()]


lp.run({"Tavern_Bar": bar, "Tavern_Hearth": hearth, "Tavern_Feast": feast, "Tavern_Dice": dice_table,
        "Tavern_Terrace": terrace})
