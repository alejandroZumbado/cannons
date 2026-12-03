"""Modelos del escenario Mercado. Uso:
blender -b --factory-startup -P market.py            -> exporta los OBJ a Assets/Scenarios/Models
blender -b --factory-startup -P market.py -- shots D -> ademas un preview por modelo en la carpeta D
"""
import math
import os
import sys

from mathutils import Vector

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lowpoly as lp  # noqa: E402
from lowpoly import BROWN, DARK, OAK, ORANGE, PALE, ROPE, TAN, WARM, WOOD, YELLOW, Model, rng  # noqa: E402

PLANKS = [WOOD, WOOD, WARM, BROWN, TAN]
WHITE, SILVER, GREY, STONE, SLATE, BLACK = (0, 0), (2, 0), (3, 0), (4, 0), (5, 0), (7, 0)
RED, DEEPRED, BLUE, NAVY = (2, 2), (3, 2), (2, 1), (3, 1)
LIME, GREEN, LEAF = (5, 1), (6, 1), (7, 1)
GOLD, MUSTARD, CLAY, RUST = (6, 2), (7, 2), (3, 4), (3, 3)
LINEN = (4, 2)


def ball(m, c, r, color, squash=1.):
    """Fruta: esfera facetada barata."""
    m.tube([(c[0], c[1] + r * squash * y, c[2]) for y in (-.95, -.45, .45, .95)],
           [r * .35, r * .95, r * .95, r * .35], color, sides=6, twist=rng.random())


def lathe(m, c, profile, color, sides=10, cap=None):
    """Pieza torneada: profile = [(radio, altura), ...] desde abajo."""
    m.tube([(c[0], c[1] + y, c[2]) for _, y in profile], [r for r, _ in profile], color, sides=sides, cap_color=cap)


def sheet(m, rows, color, thick=.008):
    """Tela con grosor a partir de filas de puntos (todas del mismo largo)."""
    n, k = len(rows), len(rows[0])
    top = [p for r in rows for p in r]
    verts = top + [(x, y - thick, z) for x, y, z in top]
    off = n * k
    faces = []
    for i in range(n - 1):
        for j in range(k - 1):
            a, b, c, d = i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j
            faces += [(a, b, c, d), (off + d, off + c, off + b, off + a)]
    border = [j for j in range(k)] + [i * k + k - 1 for i in range(1, n)] + \
             [(n - 1) * k + j for j in range(k - 2, -1, -1)] + [i * k for i in range(n - 2, 0, -1)]
    faces += [(a, off + a, off + b, b) for a, b in zip(border, border[1:] + border[:1])]
    m.mesh(verts, faces, color)


def awning(m, width, z_front, z_back, y_front, y_back, colors, strips=7):
    """Toldo a rayas con panza y faldon en ondas al frente."""
    w = width / strips
    def y_at(x, t):
        sag = .045 * math.sin(math.pi * t) + .03 * math.cos(2 * math.pi * x / width) * (1 - t)
        return y_front + (y_back - y_front) * t - sag
    for s in range(strips):
        x0, x1 = -width / 2 + s * w, -width / 2 + (s + 1) * w
        color = colors[s % len(colors)]
        sheet(m, [[(x, y_at(x, t), z_front + (z_back - z_front) * t) for x in (x0, x1)] for t in (0, .25, .5, .75, 1)], color)
        # onda del faldon: 5 puntos que cuelgan
        xs = [x0 + w * f for f in (0, .25, .5, .75, 1)]
        drop = [.07, .125, .145, .125, .07]
        top = [(x, y_at(x, 0) + .001, z_front) for x in xs]
        low = [(x, y_at(x, 0) - d, z_front + .025) for x, d in zip(xs, drop)]
        verts = top + low + [(x, y, z - .01) for x, y, z in top + low]
        f = [(i, i + 5, i + 6, i + 1) for i in range(4)] + [(i + 11, i + 16, i + 15, i + 10) for i in range(4)]
        f += [(i + 5, i + 15, i + 16, i + 6) for i in range(4)]
        m.mesh(verts, f, color)


def stall_frame(m, colors, width=1.3):
    """Puesto: frente a +z, base en el origen. Mostrador a 0.5 de alto."""
    for x in (-width / 2 + .05, width / 2 - .05):
        front = m.log((x, -.15, .3), 1.2, .036, lean=.01, sides=6)
        m.log((x, -.15, -.38), 1.45, .038, lean=.01, sides=6)
        m.tube([(x, .62, -.36), (x, 1.0, -.12)], .018, WOOD, sides=5)
        m.wrap((front.x, front.y - .09, front.z), .04, turns=2, thick=.01)
    m.box((0, 1.04, .3), (width + .06, .05, .05), WOOD, roll=rng.uniform(-.8, .8), chamfer=.01, edge=OAK)
    m.box((0, 1.29, -.38), (width + .08, .05, .05), WOOD, roll=rng.uniform(-.8, .8), chamfer=.01, edge=OAK)
    awning(m, width + .16, .44, -.46, 1.1, 1.385, colors)
    # mostrador
    for z in (-.13, .04, .21):
        m.box((0, .49, z), (width - .02, .04, .16), rng.choice(PLANKS), yaw=rng.uniform(-.6, .6), chamfer=.01, edge=OAK, jitter=.005)
    x = -width / 2 + .07
    while x < width / 2 - .05:             # frente de tablas verticales
        w = rng.uniform(.1, .14)
        m.box((x + w / 2, .235 + rng.uniform(-.012, .012), .27), (w, .47, .03), rng.choice(PLANKS), roll=rng.uniform(-1, 1), chamfer=.007, edge=OAK)
        x += w + .012


def crate_of(m, cx, cz, color, w=.36, r=.047, n=(4, 3)):
    """Cajon inclinado hacia el cliente, lleno de fruta en dos capas."""
    y, tilt = .53, 12
    m.box((cx, y + .03, cz), (w, .02, .3), BROWN, pitch=tilt, chamfer=0)
    for dz, dy in ((-.15, .075), (.15, .0)):
        m.box((cx, y + .035 + dy * .9, cz + dz), (w, .09, .022), OAK, pitch=tilt, chamfer=.006, edge=PALE)
    for dx in (-w / 2, w / 2):
        m.box((cx + dx, y + .07, cz), (.022, .09, .31), OAK, pitch=tilt, chamfer=.006, edge=PALE)
    for layer, (nx, nz) in enumerate((n, (n[0] - 1, n[1] - 1))):
        for i in range(nx):
            for k in range(nz):
                z = (k - (nz - 1) / 2) * r * 1.9
                ball(m, (cx + (i - (nx - 1) / 2) * r * 1.75, y + .085 + layer * r * 1.25 - z * .21, cz + z), r * rng.uniform(.92, 1.05), color, .95)


def stall_fruit():
    m = Model("Stall")
    stall_frame(m, [RED, LINEN])
    crate_of(m, -.41, .08, ORANGE)
    crate_of(m, 0, .08, GREEN, r=.06, n=(3, 2))
    crate_of(m, .41, .08, RED)
    # racimos de banano colgando de la viga del frente
    for bx in (-.3, .22):
        m.tube([(bx, 1.02, .3), (bx, .9, .3)], .009, ROPE, sides=4)
        for k in range(7):
            a = 2 * math.pi * k / 7
            c, s = math.cos(a), math.sin(a)
            m.tube([(bx + c * .012, .91, .3 + s * .012), (bx + c * .05, .87, .3 + s * .05), (bx + c * .06, .8, .3 + s * .06), (bx + c * .04, .755, .3 + s * .04)],
                   [.01, .018, .017, .005], (5, 2), sides=5)
    # sandias al pie
    ball(m, (.5, .1, .42), .12, LEAF, .85)
    ball(m, (.3, .08, .5), .095, GREEN, .85)
    return [m.build()]


def stall_cloth():
    m = Model("Stall")
    stall_frame(m, [BLUE, LINEN])
    # rollos de tela apilados en el mostrador
    cols = [RED, GOLD, NAVY, GREEN, LINEN, RUST]
    for i, (x, y, z) in enumerate([(-.38, .56, .12), (-.38, .56, -.02), (-.38, .655, .05), (.02, .56, .14), (.02, .56, 0), (.02, .655, .07)]):
        m.tube([(x - .17, y, z), (x - .165, y, z), (x + .165, y, z), (x + .17, y, z)], [.045, .055, .055, .045], cols[i], sides=8, cap_color=LINEN)
    # telas dobladas
    for i, c in enumerate([GOLD, RED, BLUE, LINEN]):
        m.box((.43 + rng.uniform(-.01, .01), .53 + i * .038, .07), (.3, .034, .26), c, yaw=rng.uniform(-4, 4), chamfer=.01)
    # tapices colgados de la viga del frente
    for x, c, b in ((-.42, RED, GOLD), (.44, NAVY, LINEN)):
        for k, (color, h0, h1) in enumerate(((b, 0, .05), (c, .05, .27), (b, .27, .31), (c, .31, .36))):
            m.box((x, 1.0 - (h0 + h1) / 2, .335), (.24, h1 - h0, .012), color, chamfer=0)
    return [m.build()]


def stall_spice():
    m = Model("Stall")
    stall_frame(m, [GOLD, DEEPRED])
    # cuencos con montanas de especias
    for i, c in enumerate([ORANGE, DEEPRED, (5, 2), GREEN, RUST]):
        x = -.48 + i * .24
        lathe(m, (x, .51, .14), [(.045, 0), (.085, .045), (.095, .06), (.085, .06)], CLAY, sides=9)
        lathe(m, (x, .565, .14), [(.083, 0), (.045, .05), (.006, .085)], c, sides=8)
    # tinajas y botellas detras
    for x, h, c in ((-.45, .2, RUST), (-.22, .16, NAVY), (.03, .22, CLAY), (.27, .15, DEEPRED), (.48, .19, BLUE)):
        lathe(m, (x, .51, -.1), [(.045, 0), (.075, h * .35), (.065, h * .65), (.03, h * .82), (.03, h * .93), (.042, h)], c, sides=8, cap=BLACK)
    # ristras de ajies y ajos
    for x, c in ((-.36, RED), (-.06, LINEN), (.28, RED)):
        m.tube([(x, 1.02, .31), (x, .78, .31)], .006, ROPE, sides=4)
        for k in range(8):
            a = k * 2.4
            m.tube([(x, .99 - k * .027, .31), (x + math.cos(a) * .045, .955 - k * .027, .31 + math.sin(a) * .045)], [.014, .004], c, sides=4)
    return [m.build()]


def carpet():
    """Vendedor de alfombra: tapete con vasijas, canastos y una lampara. Frente a +z, 1.3 x 0.9."""
    m = Model("Carpet")
    for k, (w, d, c) in enumerate(((1.3, .86, DEEPRED), (1.14, .7, GOLD), (1.06, .62, NAVY), (.8, .36, DEEPRED))):
        m.box((0, .014 + k * .005, 0), (w, .02, d), c, chamfer=.004)
    for s in (-1, 1):
        for i in range(13):                 # flecos
            m.box((s * .685, .012, -.39 + i * .065), (.075, .01, .018), LINEN, yaw=rng.uniform(-9, 9), chamfer=0)
    for x, z, s, c, band in ((-.42, -.2, 1.15, CLAY, NAVY), (-.15, -.24, .9, RUST, LINEN), (.12, -.2, 1.25, CLAY, DEEPRED)):
        prof = [(.06, 0), (.1, .08), (.115, .15), (.1, .21)]
        lathe(m, (x, .03, z), [(r * s, y * s) for r, y in prof], c, sides=9)
        lathe(m, (x, .03, z), [(r * s, y * s) for r, y in ((.101, .208), (.085, .245))], band, sides=9)
        lathe(m, (x, .03, z), [(r * s, y * s) for r, y in ((.084, .245), (.045, .29), (.042, .33), (.062, .355))], c, sides=9, cap=BLACK)
        for side in (-1, 1):
            m.tube([(x + side * .045 * s, .03 + .33 * s, z), (x + side * .115 * s, .03 + .31 * s, z), (x + side * .095 * s, .03 + .22 * s, z)], .011 * s, c, sides=5)
    for x, z, c in ((-.38, .16, ORANGE), (.0, .2, LIME)):   # canastos con fruta
        lathe(m, (x, .03, z), [(.08, 0), (.115, .05), (.125, .09), (.105, .09)], TAN, sides=10)
        m.tube([(x + math.cos(a) * .125, .125, z + math.sin(a) * .125) for a in (2 * math.pi * i / 10 for i in range(11))], .013, ROPE, sides=5)
        for k in range(6):
            a = k * math.pi / 3
            ball(m, (x + math.cos(a) * .058, .135, z + math.sin(a) * .058), .04, c)
        ball(m, (x, .175, z), .042, c)
    # cofrecito abierto con monedas
    m.box((.42, .075, .1), (.24, .11, .16), WOOD, yaw=-14, chamfer=.01, edge=GOLD)
    m.box((.40, .18, .015), (.24, .12, .03), WOOD, yaw=-14, pitch=-18, chamfer=.01, edge=GOLD)
    for k in range(9):
        lathe(m, (.42 + rng.uniform(-.07, .07), .13 + rng.uniform(0, .012), .1 + rng.uniform(-.035, .035)), [(.022, 0), (.022, .008)], (5, 2), sides=7)
    return [m.build()]


QUAY_TOP = .93
QX0, QX1, QZ0, QZ1 = -3.1, .55, -1.85, -3.15   # en coordenadas de Game


def quay():
    """Muelle de carga de piedra en la orilla derecha (coordenadas de mundo de Game)."""
    m = Model("Quay")
    stones = [STONE, STONE, STONE, GREY, SLATE, PALE]
    z, row = QZ0, 0
    while z > QZ1 + .05:                    # losas
        d = rng.uniform(.27, .34)
        x = QX0 - (.18 if row % 2 else 0)
        while x < QX1 - .1:
            w = min(rng.uniform(.34, .58), QX1 - x + .06)
            x0 = max(x, QX0)
            m.box(((x0 + x + w) / 2, QUAY_TOP - .06 + rng.uniform(-.01, .01), z - d / 2), (x + w - x0 - .016, .12, d - .016), rng.choice(stones),
                  chamfer=.016, edge=GREY, jitter=.006, pitch=rng.uniform(-.6, .6), roll=rng.uniform(-.6, .6))
            x += w
        z -= d
        row += 1
    end = z
    for course in range(3):                 # muro que se ve del lado del mar y de los extremos
        y = QUAY_TOP - .2 - course * .17
        shade = [STONE, SLATE, SLATE] if course < 2 else [SLATE, (6, 0)]
        x = QX0
        while x < QX1 - .12:
            w = min(rng.uniform(.28, .46), QX1 - x)
            m.box((x + w / 2, y, end + .13), (w - .012, .16, .26), rng.choice(shade), chamfer=.014, edge=GREY, jitter=.008)
            x += w
        for xe in (QX0 + .12, QX1 - .05):
            zz = QZ0 - .02
            while zz > end + .25:
                w = rng.uniform(.26, .4)
                m.box((xe, y, zz - w / 2), (.25, .16, w - .012), rng.choice(shade), chamfer=.014, edge=GREY, jitter=.008)
                zz -= w
    for x in (-2.75, -1.35, .2):            # bolardos de hierro
        lathe(m, (x, QUAY_TOP - .02, end + .17), [(.075, 0), (.06, .03), (.05, .13), (.08, .16), (.08, .2), (.045, .225)], (6, 0), sides=9)
    m.wrap((-1.35, QUAY_TOP + .03, end + .17), .064, turns=3)
    m.coil((-2.35, QUAY_TOP - .01, end + .3), radius=.13)
    # escalones a la arena
    for k in range(2):
        m.box((-2.2 + rng.uniform(-.02, .02), .84 - k * .09, QZ0 + .13 + k * .17), (.8, .1, .19), rng.choice(stones), chamfer=.016, edge=GREY, jitter=.006)
    print("[ok] borde muelle z", round(end, 2))
    return [m.build()]


def crane():
    """Grua de carga de madera: mastil en el origen, brazo hacia +x con un cajon en la eslinga. Alto 1.9."""
    m = Model("Crane")
    m.box((0, .05, 0), (.5, .1, .13), WOOD, chamfer=.014, edge=OAK)
    m.box((0, .05, 0), (.13, .105, .5), WOOD, chamfer=.014, edge=OAK)
    m.log((0, .05, 0), 1.6, .06, lean=0)
    for dx, dz in ((.2, 0), (-.2, 0), (0, .2), (0, -.2)):
        m.tube([(dx, .1, dz), (dx * .2, .5, dz * .2)], .024, BROWN, sides=5)
    tip = (.95, 1.83, 0)
    m.tube([(-.32, 1.36, 0), (0, 1.47, 0), tip], [.04, .045, .032], WOOD, sides=6, cap_color=OAK)
    m.tube([(0, 1.02, 0), (.42, 1.6, 0)], .026, BROWN, sides=5)
    m.wrap((0, 1.4, 0), .066, turns=4, thick=.014)
    m.box((-.34, 1.3, 0), (.14, .16, .14), SLATE, chamfer=.02, edge=GREY)        # contrapeso
    # torno con manivela
    m.tube([(0, .72, -.12), (0, .72, .12)], .07, ROPE, sides=8, cap_color=BROWN)
    m.tube([(0, .72, .12), (0, .72, .18), (.1, .72, .18), (.1, .72, .25)], .012, BLACK, sides=5)
    lathe(m, (.93, 1.7, 0), [(.05, 0), (.05, .05)], BLACK, sides=8)               # polea
    m.sag((.03, .78, 0), (.9, 1.72, 0), .02, thick=.009)
    m.tube([(.95, 1.72, 0), (.95, 1.3, 0)], .009, ROPE, sides=4)
    y = 1.0                                                                       # cajon colgando
    for dx, dz in ((.13, .1), (-.13, .1), (.13, -.1), (-.13, -.1)):
        m.tube([(.95, 1.3, 0), (.95 + dx, y + .1, dz)], .007, ROPE, sides=4)
    m.box((.95, y, 0), (.3, .2, .24), OAK, yaw=9, chamfer=.012, edge=PALE)
    for dy in (-.06, .06):
        m.box((.95, y + dy, 0), (.316, .045, .256), BROWN, yaw=9, chamfer=.006, edge=WOOD)
    return [m.build()]


def parrot():
    """Guacamaya posada, 0.26 de alto con la cola colgando, mira a +z."""
    m = Model("Parrot")
    m.tube([(0, .03, -.03), (0, .07, -.015), (0, .12, 0), (0, .165, .008), (0, .195, .012), (0, .225, .012), (0, .243, .008)],
           [.018, .036, .043, .036, .034, .03, .01], RED, sides=8)
    m.tube([(0, .05, -.035), (0, -.03, -.06), (0, -.15, -.085)], [.02, .018, .004], RED, sides=5)
    m.tube([(.012, .04, -.045), (.014, -.11, -.085)], [.011, .003], BLUE, sides=4)
    for s in (-1, 1):
        m.tube([(s * .036, .165, -.004), (s * .046, .12, -.015), (s * .03, .04, -.045)], [.012, .025, .012], (5, 2), sides=5)
        m.tube([(s * .032, .07, -.036), (s * .014, -.02, -.07)], [.02, .003], BLUE, sides=5)
        m.box((s * .0275, .207, .025), (.01, .022, .022), WHITE, chamfer=0)
        m.box((s * .0325, .21, .026), (.004, .009, .009), BLACK, chamfer=0)
        m.tube([(s * .015, .04, .01), (s * .016, 0, .015)], .007, SLATE, sides=4)
    m.tube([(0, .215, .036), (0, .208, .062), (0, .185, .066)], [.016, .012, .003], WHITE, sides=5)
    return [m.build()]


lp.run({"Market_StallFruit": stall_fruit, "Market_StallCloth": stall_cloth, "Market_StallSpice": stall_spice,
        "Market_Carpet": carpet, "Market_Quay": quay, "Market_Crane": crane, "Market_Parrot": parrot})
