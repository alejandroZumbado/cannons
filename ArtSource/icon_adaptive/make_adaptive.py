"""Capas del icono adaptable de Android desde Assets/UI/iconApp.png (2026-12-23, OK de Alejandro).

Por qué así: iconApp.png ya trae su propio marco redondeado y borde difuminado, y la escena (cañón,
torre, bandera) llena casi todo el cuadro. Android recorta la capa de 108 dp a 72 dp visibles (y el
círculo, aún más), así que la escena entera no puede ser el fondo: se perderían la boca del cañón y la
bandera. Entonces:
  - frente: el arte sin marco, ocupando los 72 dp visibles (288 de 432 px) más un borde suave que cae
    fuera de la máscara, para que no se note la costura;
  - fondo: el mismo arte ampliado y difuminado, para que el borde se vea continuo con cualquier máscara.
Salida: Assets/UI/AdaptiveIcon/icon_fg.png y icon_bg.png (432x432) + icon_round.png (512, Android 7.1 redondo). Uso: python make_adaptive.py
"""
import os
from PIL import Image, ImageFilter, ImageDraw

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..'))
SRC = os.path.join(ROOT, 'Assets', 'UI', 'iconApp.png')
OUT = os.path.join(ROOT, 'Assets', 'UI', 'AdaptiveIcon')
SIZE = 432                  # 108 dp a xxxhdpi (lo que pide Unity para el slot adaptable)
VISIBLE = SIZE * 72 // 108  # 288 px: zona que muestran las máscaras cuadradas redondeadas
CROP = 0.075                # quita el marco propio de iconApp (borde oscuro + esquinas redondas)
FEATHER = 10                # px de borde suave del frente
FG_SIZE = VISIBLE + 2 * FEATHER  # el borde suave queda fuera de la zona visible: sin banda borrosa

def inner_art():
    art = Image.open(SRC).convert('RGB')
    w, h = art.size
    m = int(w * CROP)
    return art.crop((m, m, w - m, h - m))

def foreground(art):
    fg = art.resize((FG_SIZE, FG_SIZE), Image.LANCZOS).convert('RGBA')
    mask = Image.new('L', (FG_SIZE, FG_SIZE), 0)
    ImageDraw.Draw(mask).rectangle((FEATHER, FEATHER, FG_SIZE - FEATHER, FG_SIZE - FEATHER), fill=255)
    fg.putalpha(mask.filter(ImageFilter.GaussianBlur(FEATHER / 2)))
    layer = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
    off = (SIZE - FG_SIZE) // 2
    layer.paste(fg, (off, off), fg)
    return layer

def background(art):
    big = art.resize((int(SIZE * 1.15),) * 2, Image.LANCZOS)
    off = (big.width - SIZE) // 2
    return big.crop((off, off, off + SIZE, off + SIZE)).filter(ImageFilter.GaussianBlur(14))

def round_icon(art, size=512):
    # Android 7.1 (API 25, nuestro mínimo) usa el icono redondo: el arte sin marco en un círculo
    icon = art.resize((size, size), Image.LANCZOS).convert('RGBA')
    mask = Image.new('L', (size * 4, size * 4), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size * 4 - 1, size * 4 - 1), fill=255)
    icon.putalpha(mask.resize((size, size), Image.LANCZOS))  # x4 y reducir = borde sin dientes
    return icon

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    art = inner_art()
    foreground(art).save(os.path.join(OUT, 'icon_fg.png'))
    background(art).convert('RGBA').save(os.path.join(OUT, 'icon_bg.png'))
    round_icon(art).save(os.path.join(OUT, 'icon_round.png'))
    print('ok', OUT)
