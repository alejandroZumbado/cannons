"""Zip del build web para itch.io (2026-12-23).

itch.io pide un .zip con index.html en la raíz, <= 1000 archivos, <= 500 MB y rutas <= 240 caracteres;
aquí se comprueba todo antes de escribir el zip, para no enterarse al subirlo. Falla con código 1.
Uso (desde la raíz del repo, tras Dev > Build WebGL (itch.io)): python scripts/zip_itch.py
"""
import os
import sys
import zipfile

SRC = r"E:\Users\Alejandro\Opal\Builds\Cannons_itch"
DST = r"E:\Users\Alejandro\Opal\Builds\Cannons_itch.zip"
MAX_FILES, MAX_BYTES, MAX_PATH = 1000, 500 * 1024 * 1024, 240


def collect(root):
    files = []
    for folder, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d != ".git"]  # por si algún día la carpeta es un clon
        for name in names:
            full = os.path.join(folder, name)
            files.append((full, os.path.relpath(full, root).replace(os.sep, "/")))
    return files


def main():
    if not os.path.isfile(os.path.join(SRC, "index.html")):
        sys.exit(f"Falta {SRC}\\index.html: correr antes el build de itch.io")
    files = collect(SRC)
    total = sum(os.path.getsize(f) for f, _ in files)
    long_paths = [rel for _, rel in files if len(rel) > MAX_PATH]
    if len(files) > MAX_FILES or total > MAX_BYTES or long_paths:
        sys.exit(f"No cumple itch.io: {len(files)} archivos, {total / 2**20:.1f} MB, rutas largas: {long_paths[:3]}")
    # sin compresión extra: Build/ ya viene en Brotli y recomprimir no ahorra nada
    with zipfile.ZipFile(DST, "w", zipfile.ZIP_STORED) as z:
        for full, rel in files:
            z.write(full, rel)
    print(f"OK {DST}: {len(files)} archivos, {total / 2**20:.1f} MB")


if __name__ == "__main__":
    main()
