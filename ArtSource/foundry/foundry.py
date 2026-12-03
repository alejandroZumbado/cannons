"""Modelos del escenario FabricaCanones (fundicion). Uso:
blender -b --factory-startup -P foundry.py            -> exporta los OBJ a Assets/Scenarios/Models
blender -b --factory-startup -P foundry.py -- shots D -> ademas un preview por modelo en la carpeta D

Las partes "GlowMolten" llevan en Unity el material de metal fundido + una luz (ScenarioSetup.DressOwnModel).
"""
import math
import os
import sys

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lowpoly as lp  # noqa: E402
from lowpoly import *  # noqa: E402,F403

IRON, SOOT = (6, 0), (7, 0)
BRICKS = [RED, RED, RED, DEEPRED, (6, 3), CLAY]
MOLTEN = ORANGE


def turn(x, z, yaw):
    a = math.radians(yaw)
    return x * math.cos(a) + z * math.sin(a), -x * math.sin(a) + z * math.cos(a)


def brick_tower(m, y0, courses, height, half, mouth=None, colors=BRICKS, center=(0, 0)):
    """Torre cuadrada de ladrillo, frente a +z (sin cara de atras: no se ve). half(t) = medio ancho; mouth(y) = medio hueco del frente."""
    for c in range(courses):
        y, hw = y0 + (c + .5) * height, half(c / max(1, courses - 1))
        gap = mouth(y) if mouth else 0
        for yaw in (0, 90, -90):
            runs = [(-hw, -gap), (gap, hw)] if yaw == 0 and gap else [(-hw, hw)]
            for a, b in runs:
                n = max(1, round((b - a) / .27))
                edges = [a + (b - a) * (i + (.5 if c % 2 and 0 < i < n else 0)) / n for i in range(n + 1)]
                edges[-1] = b
                for p, q in zip(edges, edges[1:]):
                    if q - p < .03:
                        continue
                    x, z = turn((p + q) / 2, hw - .08 + rng.uniform(-.008, .008), yaw)
                    m.box((x + center[0], y, z + center[1]), (q - p - .012, height - .012, .16), rng.choice(colors), yaw=yaw, chamfer=.012, edge=TAN)


def band(m, y, hw, color=IRON, thick=.03, high=.06):
    """Fleje de hierro con remaches alrededor de una torre cuadrada."""
    for yaw in (0, 90, -90):
        x, z = turn(0, hw, yaw)
        m.box((x, y, z), (hw * 2 + thick, high, thick), color, yaw=yaw, chamfer=.006, edge=SLATE)
        for t in (-.8, -.27, .27, .8):
            x, z = turn(t * hw, hw + thick * .6, yaw)
            m.box((x, y, z), (.03, .03, .02), SLATE, yaw=yaw, chamfer=0)


def lumps(m, center, spread, count, size, colors, pile=0.):
    """Monton de carbon o mineral: piedras facetadas, mas altas en el centro."""
    for _ in range(count):
        a, r = rng.uniform(0, 2 * math.pi), math.sqrt(rng.random())
        s = size * rng.uniform(.75, 1.3)
        ball(m, (center[0] + math.cos(a) * r * spread[0], center[1] + pile * (1 - r) + s * .5, center[2] + math.sin(a) * r * spread[1]),
             s, rng.choice(colors), rng.uniform(.75, 1))


def furnace():
    """Alto horno: boca con brasas, fleje de hierro, chimenea y fuelle. 1.6 de ancho, 2.75 de alto."""
    m, g = Model("Furnace"), Model("GlowMolten")
    spring, r = .42, .32                      # arranque y radio del arco
    def mouth(y):
        return r if y < spring else math.sqrt(max(0, (r + .04) ** 2 - (y - spring) ** 2))
    half = lambda t: .74 - .16 * t            # noqa: E731
    m.box((0, .62, -.1), (1.14, 1.5, .98), SOOT, chamfer=0, taper=.85)
    m.box((0, -.05, 0), (1.66, .2, 1.66), STONE, chamfer=.03, edge=GREY)
    brick_tower(m, .05, 8, .165, half, mouth)
    for k in range(9):                        # dovelas del arco
        a = math.pi * k / 8
        m.box((math.cos(a) * (r + .07), spring + math.sin(a) * (r + .07), .74), (.14, .125, .2), STONE if k % 2 else GREY,
              roll=math.degrees(a), chamfer=.012, edge=SILVER)
    for s in (-1, 1):
        for y in (.13, .3):
            m.box((s * (r + .07), y, .74), (.14, .155, .2), GREY if y > .2 else STONE, chamfer=.012, edge=SILVER)
    band(m, 1.14, .6)
    # hombros y chimenea
    for k, hw in enumerate((.62, .52, .42)):
        m.box((0, 1.41 + k * .1, 0), (hw * 2, .1, hw * 2), (RED, (6, 3), RED)[k], chamfer=.016, edge=TAN)
    brick_tower(m, 1.66, 6, .15, lambda t: .33 - .05 * t)
    band(m, 2.06, .31, high=.045)
    for k, (hw, c) in enumerate(((.34, STONE), (.37, GREY))):
        m.box((0, 2.6 + k * .075, 0), (hw * 2, .075, hw * 2), c, chamfer=.012, edge=SILVER)
    m.box((0, 2.72, 0), (.44, .03, .44), SOOT, chamfer=0)
    # boca: fondo al rojo + brasas y carbon al frente
    g.box((0, .37, .43), (.6, .68, .04), MOLTEN, chamfer=0)
    for _ in range(9):
        ball(g, (rng.uniform(-.23, .23), .1 + rng.uniform(0, .06), .56 + rng.uniform(-.05, .08)), .055, MOLTEN)
    lumps(m, (0, .05, .63), (.26, .08), 10, .05, [SOOT, IRON])
    # fuelle de cuero a un lado
    for k in range(5):
        t = k / 4
        m.box((.98, .42 + .045 * (k - 2) * 1.3, .22), (.3, .05, .5 - .1 * abs(k - 2)), (WARM if k % 2 else BROWN), chamfer=.012, edge=OAK)
    m.box((.98, .59, .2), (.36, .035, .58), WOOD, pitch=5, chamfer=.01, edge=OAK)
    m.box((.98, .25, .2), (.36, .035, .58), WOOD, pitch=-5, chamfer=.01, edge=OAK)
    m.tube([(.98, .42, -.02), (.98, .42, -.2), (.7, .42, -.24)], [.05, .035, .03], IRON, sides=6)
    m.tube([(.98, .61, .42), (1.0, .8, .56)], .018, OAK, sides=5)
    for dz in (0, .42):
        m.log((.98, -.15, dz), .4, .035, lean=0, sides=6)
    return [m.build(), g.build()]


def smithy():
    """Herreria abierta: tejado al fondo, pared con herramientas, fragua encendida y mesa. Frente a +z, 1.7 de ancho."""
    m, g = Model("Smithy"), Model("GlowMolten")
    w = 1.6
    for x in (-w / 2, w / 2):
        m.log((x, -.15, .1), 1.5, .045, lean=.01, sides=7)
        m.log((x, -.15, -.5), 1.85, .05, lean=.01, sides=7)
        m.tube([(x, .95, -.48), (x, 1.3, -.1)], .022, WOOD, sides=5)
    m.box((0, 1.33, .1), (w + .2, .06, .06), WOOD, chamfer=.01, edge=OAK)
    m.box((0, 1.67, -.5), (w + .2, .06, .06), WOOD, chamfer=.01, edge=OAK)
    for row in range(5):                      # tejas de madera solapadas
        t, x = row / 4, -w / 2 - .12
        while x < w / 2 + .08:
            tw = rng.uniform(.14, .22)
            m.box((x + tw / 2, 1.385 + t * .33, .16 - t * .66), (tw - .012, .03, .22), rng.choice([SLATE, SLATE, IRON, WOOD, (3, 7)]),
                  pitch=27 + rng.uniform(-2, 2), roll=rng.uniform(-1.5, 1.5), chamfer=.006, edge=GREY)
            x += tw
    x = -w / 2 + .04                          # pared de tablas
    while x < w / 2 - .06:
        tw = rng.uniform(.13, .19)
        m.box((x + tw / 2, .72 + rng.uniform(-.02, .02), -.5), (tw - .01, 1.5, .03), rng.choice([WOOD, WARM, BROWN, TAN]), chamfer=.006, edge=OAK)
        x += tw
    # fragua de piedra con brasas
    for x in (-.62, -.38, -.14):
        for y in (.1, .28):
            m.box((x, y, .14), (.225, .165, .5), rng.choice([STONE, GREY, SLATE]), chamfer=.016, edge=SILVER)
    for dz in (-.1, .38):
        m.box((-.38, .41, dz), (.74, .09, .07), STONE, chamfer=.012, edge=GREY)
    for dx in (-.71, -.05):
        m.box((dx, .41, .14), (.07, .09, .42), STONE, chamfer=.012, edge=GREY)
    g.box((-.38, .375, .14), (.6, .04, .4), MOLTEN, chamfer=0)
    lumps(m, (-.38, .385, .14), (.28, .18), 13, .035, [SOOT, IRON])
    m.tube([(-.36, .44, .2), (-.1, .5, .52)], .012, IRON, sides=5)
    # mesa con balas recien hechas
    m.box((.42, .45, .12), (.66, .05, .4), OAK, chamfer=.01, edge=PALE)
    for dx in (.14, .7):
        for dz in (-.03, .27):
            m.box((dx, .2, dz), (.06, .46, .06), WOOD, chamfer=.008)
    for k in range(3):
        for j in range(2):
            ball(m, (.24 + k * .13, .535, .06 + j * .13), .062, IRON)
    m.box((.64, .5, .16), (.16, .05, .05), SLATE, yaw=25, chamfer=.008, edge=GREY)   # martillo
    m.tube([(.64, .5, .16), (.58, .49, .3)], .011, OAK, sides=5)
    # herramientas colgadas
    m.box((.3, 1.0, -.47), (.85, .05, .03), BROWN, chamfer=.006, edge=OAK)
    for k, x in enumerate((-.04, .14, .32, .5, .67)):
        length = (.3, .36, .28, .34, .3)[k]
        m.tube([(x, .99, -.44), (x, .99 - length, -.44)], .012, (OAK, IRON, OAK, IRON, OAK)[k], sides=5)
        m.box((x, .99 - length, -.44), ((.11, .04, .13, .05, .1)[k], .05, .04), IRON, chamfer=.006, edge=GREY)
    return [m.build(), g.build()]


def coal_bin():
    """Carbonera de tablones con dos bahias (carbon y mineral) y lingotes apilados. Frente a +z, 1.5 de ancho."""
    m = Model("CoalBin")
    for x in (-.72, 0, .72):
        m.log((x, -.15, -.4), .95, .045, lean=.01, sides=6)
        m.log((x, -.15, .28), .6, .04, lean=.01, sides=6)
        for k in range(3):
            m.box((x, .1 + k * .16, -.06), (.035, .145, .66 - k * .06), rng.choice([WOOD, WARM, BROWN]), chamfer=.008, edge=OAK)
    for side in (-.36, .36):
        for k in range(4):
            m.box((side, .1 + k * .16, -.4), (.68, .145, .035), rng.choice([WOOD, WARM, BROWN]), roll=rng.uniform(-1, 1), chamfer=.008, edge=OAK)
        m.box((side, .09, .28), (.64, .15, .035), rng.choice([WOOD, TAN]), chamfer=.008, edge=OAK)
    for side, cols in ((-.36, [SOOT, SOOT, IRON]), (.36, [RUST, CLAY, SLATE])):
        m.box((side, .13, -.07), (.62, .26, .6), cols[0], chamfer=.02)
        lumps(m, (side, .2, -.08), (.27, .25), 34, .062, cols, pile=.2)
    for layer, n in enumerate((4, 3, 2)):      # lingotes
        for k in range(n):
            m.box((.95 + (k - (n - 1) / 2) * .11, .035 + layer * .062, .3), (.095, .058, .3), GREY if (k + layer) % 2 else STONE, chamfer=.008, edge=SILVER, taper=.8)
    return [m.build()]


TOP = .93                                     # misma altura que el muelle del Mercado
X0, X1, Z0, Z1 = -3.1, .55, -1.85, -3.15      # coordenadas de Game (orilla derecha)
CHANNEL_Z = -2.5


def yard():
    """Patio de colada: plataforma tiznada en la orilla, con escalones a la arena."""
    m = Model("Yard")
    stones = [SLATE, SLATE, STONE, (2, 7), IRON, (6, 3)]
    end = stone_quay(m, X0, X1, Z0, Z1, TOP, stones)
    for k in range(2):
        m.box((-2.2, .84 - k * .09, Z0 + .13 + k * .17), (.8, .1, .19), rng.choice(stones), chamfer=.016, edge=GREY, jitter=.006)
    print("[ok] borde patio z", round(end, 2))
    return [m.build()]


def cannon_outline():
    """Silueta de canon (media, hacia +x): (largo, medio ancho)."""
    return [(-.31, .025), (-.275, .03), (-.26, .075), (-.2, .078), (-.19, .068), (.02, .06), (.03, .068), (.06, .067), (.07, .056),
            (.24, .046), (.255, .06), (.29, .058), (.3, .04)]


def cannon_slab(m, x, y, z, color, high=.012):
    half = cannon_outline()
    pts = half + [(a, -b) for a, b in reversed(half)]
    n = len(pts)
    m.mesh([(x + a, y, z + b) for a, b in pts] + [(x + a, y + high, z + b) for a, b in pts],
           [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], color)


def casting():
    """Colada: cubilote, canal de hierro liquido y cuatro moldes de arena (dos llenos, uno frio, uno vacio). Coordenadas de Game."""
    m, g = Model("Casting"), Model("GlowMolten")
    cx, cz = .12, CHANNEL_Z
    # cubilote redondo
    for k in range(6):
        r = .31 - .012 * k
        for i in range(11):
            a = 2 * math.pi * (i + .5 * (k % 2)) / 11
            if k == 1 and math.cos(a) < -.9:
                continue                      # piquera
            m.box((cx + math.cos(a) * r, TOP + .08 + k * .145, cz + math.sin(a) * r), (.11, .135, .168), rng.choice(BRICKS), yaw=-math.degrees(a), chamfer=.01, edge=TAN)
    lathe(m, (cx, TOP, cz), [(.25, 0), (.22, .8)], SOOT, sides=10)
    for y in (.3, .74):
        lathe(m, (cx, TOP + y, cz), [(.365 - y * .06, 0), (.38 - y * .06, .01), (.38 - y * .06, .045), (.365 - y * .06, .055)], IRON, sides=11)
    lathe(m, (cx, TOP + .87, cz), [(.31, 0), (.33, .03), (.33, .07), (.24, .075)], GREY, sides=11, cap=SOOT)
    lathe(g, (cx, TOP + .935, cz), [(.2, 0), (.2, .02)], MOLTEN, sides=10)
    # canal
    xa, xb = cx - .28, -2.0
    for s in (-1, 1):
        x = xa
        while x > xb - .08:
            w = min(.3, x - xb + .12)
            for gap in (-1.0, -2.0):          # abrir el borde donde sale cada ramal
                if x - w < gap + .05 and x > gap - .05:
                    w = 0
            if w:
                m.box((x - w / 2, TOP + .04, cz + s * .085), (w - .01, .09, .05), rng.choice([STONE, GREY, SLATE]), chamfer=.01, edge=SILVER)
            x -= w or .12
    g.box(((xa + xb) / 2 + .02, TOP + .03, cz), (xa - xb + .1, .03, .12), MOLTEN, chamfer=0)
    # moldes
    for x, s, state in ((-1.0, 1, "hot"), (-2.0, 1, "hot"), (-1.0, -1, "cold"), (-2.0, -1, "empty")):
        z = cz + s * .37
        m.box((x, TOP + .045, z), (.76, .09, .34), PALE, chamfer=.008)
        for dz in (-.185, .185):
            m.box((x, TOP + .055, z + dz), (.86, .125, .04), WOOD, chamfer=.01, edge=OAK)
        for dx in (-.4, .4):
            m.box((x + dx, TOP + .055, z), (.04, .12, .34), BROWN, chamfer=.01, edge=OAK)
        target = g if state == "hot" else m
        cannon_slab(target, x, TOP + .085, z, {"hot": MOLTEN, "cold": IRON, "empty": DARK}[state])
        if state == "hot":
            g.box((x, TOP + .06, cz + s * .12), (.07, .03, .2), MOLTEN, chamfer=0)
    return [m.build(), g.build()]


def ore_cart():
    """Vagoneta de mineral sobre un tramo de rieles; largo en x, 1.7."""
    m = Model("OreCart")
    for k in range(6):
        m.box((-.75 + k * .3, .02, rng.uniform(-.02, .02)), (.1, .05, .74), rng.choice([WOOD, BROWN, WARM]), yaw=rng.uniform(-4, 4), chamfer=.01, edge=OAK)
    for z in (-.22, .22):
        m.box((0, .07, z), (1.72, .05, .035), IRON, chamfer=.006, edge=GREY)
    for x in (-.2, .2):
        m.tube([(x, .17, -.27), (x, .17, .27)], .02, IRON, sides=6)
        for z in (-.24, .24):
            m.tube([(x, .17, z - .025), (x, .17, z + .025)], .085, SLATE, sides=10, cap_color=IRON)
    m.box((0, .24, 0), (.66, .05, .42), IRON, chamfer=.01, edge=SLATE)
    for s in (-1, 1):
        for k in range(3):
            m.box((0, .33 + k * .1, s * (.21 + k * .022)), (.68 + k * .05, .095, .03), rng.choice([WOOD, WARM, OAK]), pitch=s * 12, chamfer=.008, edge=PALE)
            m.box((s * (.33 + k * .022), .33 + k * .1, 0), (.03, .095, .42 + k * .045), rng.choice([WOOD, WARM, OAK]), roll=-s * 12, chamfer=.008, edge=PALE)
        for x in (-.22, .22):
            m.box((x, .43, s * .255), (.045, .34, .02), IRON, pitch=s * 12, chamfer=.004, edge=SLATE)
    m.box((0, .48, 0), (.62, .1, .42), BROWN, chamfer=.02)
    lumps(m, (0, .5, 0), (.27, .17), 24, .06, [RUST, CLAY, SLATE, STONE], pile=.1)
    return [m.build()]


def anvil():
    """Yunque sobre un tronco con martillo, y barril de temple al lado."""
    m = Model("Anvil")
    m.log((0, -.05, 0), .4, .19, lean=0, sides=10)
    lathe(m, (0, .2, 0), [(.2, 0), (.205, .04)], IRON, sides=10)
    m.box((0, .38, 0), (.3, .06, .18), IRON, chamfer=.012, edge=SLATE)
    m.box((0, .45, 0), (.17, .1, .1), IRON, chamfer=.012, edge=SLATE)
    m.box((.02, .54, 0), (.38, .09, .15), SLATE, chamfer=.014, edge=GREY)
    m.tube([(-.16, .55, 0), (-.27, .56, 0), (-.36, .575, 0)], [.055, .04, .01], SLATE, sides=7)
    m.box((.06, .615, .02), (.14, .06, .065), IRON, yaw=30, chamfer=.01, edge=GREY)
    m.tube([(.06, .615, .02), (.17, .612, .2)], .013, OAK, sides=5)
    lathe(m, (.48, 0, -.12), [(.15, 0), (.185, .16), (.185, .24), (.16, .38), (.135, .38)], WOOD, sides=11, cap=(2, 1))
    for y, r in ((.07, .172), (.3, .18)):
        lathe(m, (.48, y, -.12), [(r, 0), (r + .006, .005), (r + .006, .035), (r, .04)], IRON, sides=11)
    m.tube([(.42, .36, -.1), (.6, .62, -.16)], .011, IRON, sides=5)
    return [m.build()]


lp.run({"Foundry_Furnace": furnace, "Foundry_Smithy": smithy, "Foundry_CoalBin": coal_bin, "Foundry_Yard": yard,
        "Foundry_Casting": casting, "Foundry_OreCart": ore_cart, "Foundry_Anvil": anvil})
