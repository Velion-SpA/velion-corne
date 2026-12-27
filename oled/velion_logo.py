#!/usr/bin/env python3
"""Dibuja las propuestas y el logo animado para el OLED lógico de 32 × 128.

Los trazos se diseñaron para esta resolución; no se rasterizan los SVG de marca.
Ejecuta este archivo para regenerar las imágenes y los headers junto a él.
"""

import math
import re
import struct
import zlib
from pathlib import Path

WIDTH, HEIGHT = 32, 128
HERE = Path(__file__).resolve().parent
FRAMES, ORB_Y, ORB_H, FRAME_MS = 8, 3, 32, 160

# Glifos dibujados a mano, de 5 × 7. Los caracteres en minúscula conservan
# ascendentes, descendentes visuales y el punto de la i en una grilla mínima.
FONT = {
    "V": ("10001", "10001", "10001", "10001", "01010", "01010", "00100"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "N": ("10001", "11001", "11001", "10101", "10011", "10011", "10001"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01111"),
    "l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    "n": ("00000", "00000", "10110", "11001", "10001", "10001", "10001"),
}


def canvas(width=WIDTH, height=HEIGHT):
    return [[0] * width for _ in range(height)]


def pixel(image, x, y):
    if 0 <= x < len(image[0]) and 0 <= y < len(image):
        image[y][x] = 1


def line(image, x0, y0, x1, y1):
    """Segmento entero de un píxel de espesor (Bresenham)."""
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    error = dx + dy
    while True:
        pixel(image, x0, y0)
        if (x0, y0) == (x1, y1):
            break
        twice = 2 * error
        if twice >= dy:
            error += dy
            x0 += sx
        if twice <= dx:
            error += dx
            y0 += sy


def ellipse(image, cx, cy, rx, ry, angle):
    """Órbita de un píxel: proporciones elegidas para la grilla, no un SVG."""
    angle = math.radians(angle)
    ca, sa = math.cos(angle), math.sin(angle)
    points = []
    for step in range(129):
        t = step * math.tau / 128
        x, y = rx * math.cos(t), ry * math.sin(t)
        points.append((round(cx + x * ca - y * sa), round(cy + x * sa + y * ca)))
    for a, b in zip(points, points[1:]):
        line(image, *a, *b)


def orb(image, top):
    # Dos órbitas exteriores cruzadas y dos interiores más pequeñas. Los tres
    # satélites son de 2 × 2; el núcleo se simplifica a una estrella sólida.
    cx, cy = 15, top + 14
    ellipse(image, cx, cy, 13, 6, -13)
    ellipse(image, cx, cy, 13, 6, 72)
    ellipse(image, cx, cy, 7, 4, 39)
    ellipse(image, cx, cy, 7, 4, 117)
    for x, y in ((4, top + 15), (20, top + 3), (16, top + 25)):
        for dy in range(2):
            for dx in range(2):
                pixel(image, x + dx, y + dy)
    # Despejar la intersección evita que las cuatro órbitas se vuelvan una
    # mancha en el centro y conserva una estrella reconocible a tamaño real.
    for dy in range(-3, 4):
        for dx in range(-3, 4):
            image[cy + dy][cx + dx] = 0
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            if abs(dx) + abs(dy) <= 2:
                pixel(image, cx + dx, cy + dy)
    for d in (-3, 3):
        pixel(image, cx + d, cy)
        pixel(image, cx, cy + d)


def mark(image, top):
    # Dos trazos geométricos independientes, adaptados de la V de Velion.
    rows = (
        "111111..............1111111",
        "111111..............111111.",
        ".111111............111111..",
        ".111111............111111..",
        "..111111..........111111...",
        "..111111..........111111...",
        "...111111........111111....",
        "...111111........111111....",
        "....111111......111111.....",
        "....111111......111111.....",
        ".....111111....111111......",
        ".....111111....111111......",
        "......111111..111111.......",
        "......111111..11111........",
        ".......11111111111.........",
        ".......1111111111..........",
        "........11111111...........",
        "........1111111............",
        ".........111111............",
        ".........111111............",
        "..........11111............",
        "..........1111.............",
        "...........11..............",
    )
    for y, row in enumerate(rows):
        for x, bit in enumerate(row):
            if bit == "1":
                pixel(image, x + 2, y + top)


def glyph(image, char, left, top):
    for y, row in enumerate(FONT[char]):
        for x, bit in enumerate(row):
            if bit == "1":
                pixel(image, left + x, top + y)


def stacked(image):
    for index, char in enumerate("VELION"):
        glyph(image, char, 13, 52 + index * 11)


def rotated_word(image, top):
    # Se dibuja horizontal y luego se gira 90° antihorario. Escala 2× para
    # conservar legibilidad; el texto se lee desde abajo hacia arriba.
    word = canvas(35, 7)
    for index, char in enumerate("Velion"):
        glyph(word, char, index * 6, 0)
    for y, row in enumerate(word):
        for x, value in enumerate(row):
            if value:
                left, upper = 9 + 2 * y, top + 2 * (34 - x)
                for dy in range(2):
                    for dx in range(2):
                        pixel(image, left + dx, upper + dy)


def candidates():
    first, second, third = canvas(), canvas(), canvas()
    orb(first, 6)
    stacked(first)
    mark(second, 10)
    rotated_word(second, 49)
    orb(third, 5)
    for x in range(6, 26):
        pixel(third, x, 43)
    rotated_word(third, 52)
    return (first, second, third)


def bitmap(image):
    return bytes(sum(image[y][x + bit] << (7 - bit) for bit in range(8))
                 for y in range(HEIGHT) for x in range(0, WIDTH, 8))


def write_header(path, image, number):
    data = bitmap(image)
    rows = ["    " + ", ".join(f"0x{b:02X}" for b in data[i:i + 16]) + ","
            for i in range(0, len(data), 16)]
    path.write_text(
        f"// Velion: propuesta {number}, 32 × 128, filas MSB primero.\n"
        "#pragma once\n\n#include <stdint.h>\n\n"
        "static const uint8_t PROGMEM velion_logo[512] = {\n"
        + "\n".join(rows) + "\n};\n", encoding="utf-8")


def chunk(kind, data):
    return (struct.pack(">I", len(data)) + kind + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff))


def write_preview(path, images, scale=8, gap=32):
    width = len(images) * WIDTH * scale + (len(images) - 1) * gap
    height = HEIGHT * scale
    raw = bytearray()
    for y in range(height):
        raw.append(0)  # filtro PNG: ninguno
        for x in range(width):
            panel, local_x = divmod(x, WIDTH * scale + gap)
            lit = (panel < len(images) and local_x < WIDTH * scale
                   and local_x % scale < scale - 1 and y % scale < scale - 1
                   and images[panel][y // scale][local_x // scale])
            raw.extend((218, 246, 255) if lit else (0, 0, 0))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    path.write_bytes(png)


def final_static():
    image = canvas()
    for x in range(6, 26):
        pixel(image, x, 39)
    # Glifos de 15 × 11: 3 píxeles de ancho por columna y alturas
    # remuestreadas desde la grilla original, centrados y sin rotación.
    for index, char in enumerate("VELION"):
        for y in range(11):
            row = FONT[char][(0, 0, 1, 2, 2, 3, 4, 4, 5, 6, 6)[y]]
            for x, bit in enumerate(row):
                if bit == "1":
                    for dx in range(3):
                        pixel(image, 8 + 3 * x + dx, 46 + 13 * index + y)
    return image


# Contornos cerrados de un píxel, ajustados sobre las elipses exteriores del
# SVG (rx:ry ≈ 2,25:1; giros -13° y 72°). Guardar cada píxel también permite
# mover los satélites exactamente sobre el trazo sin volver a rasterizarlo.
ORB_PATHS = (
    ((13,-2),(12,-1),(11,0),(10,1),(9,2),(8,3),(7,4),(6,4),(5,5),
     (4,5),(3,5),(2,6),(1,6),(0,6),(-1,6),(-2,6),(-3,6),(-4,6),
     (-5,6),(-6,6),(-7,6),(-8,6),(-9,6),(-10,5),(-11,5),(-12,4),
     (-13,3),(-13,2),(-12,1),(-11,0),(-10,-1),(-9,-2),(-8,-3),
     (-7,-4),(-6,-4),(-5,-5),(-4,-5),(-3,-5),(-2,-6),(-1,-6),
     (0,-6),(1,-6),(2,-6),(3,-6),(4,-6),(5,-6),(6,-6),(7,-6),
     (8,-6),(9,-6),(10,-5),(11,-5),(12,-4),(12,-3)),
    ((4,12),(3,12),(2,12),(1,11),(0,11),(-1,10),(-2,9),(-3,8),
     (-3,7),(-4,6),(-4,5),(-5,4),(-5,3),(-6,2),(-6,1),(-6,0),
     (-6,-1),(-7,-2),(-7,-3),(-7,-4),(-7,-5),(-7,-6),(-7,-7),
     (-7,-8),(-6,-9),(-6,-10),(-5,-11),(-4,-12),(-3,-12),(-2,-12),
     (-1,-11),(0,-11),(1,-10),(2,-9),(3,-8),(3,-7),(4,-6),(4,-5),
     (5,-4),(5,-3),(6,-2),(6,-1),(6,0),(6,1),(7,2),(7,3),(7,4),
     (7,5),(7,6),(7,7),(7,8),(6,9),(6,10),(5,11)),
)


def final_orb(frame):
    image = canvas()
    cx, cy = 15, ORB_Y + 16
    for path in ORB_PATHS:
        # Cada contorno es continuo y sin bloques de 2 × 2; los cruces entre
        # órbitas y los satélites sí pueden formar zonas más anchas.
        points = set(path)
        assert len(points) == len(path)
        assert all(max(abs(x - nx), abs(y - ny)) == 1
                   for (x, y), (nx, ny) in zip(path, path[1:] + path[:1]))
        assert not any({(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)} <= points
                       for x, y in points)
        for x, y in path:
            pixel(image, cx + x, cy + y)

    # Núcleo sólido con estrella de cuatro puntas. Las dos órbitas interiores
    # del SVG se omiten a esta escala para no amontonar el centro.
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            if abs(dx) + abs(dy) <= 2:
                pixel(image, cx + dx, cy + dy)
    for d in (-3, 3):
        pixel(image, cx + d, cy)
        pixel(image, cx, cy + d)

    # Tres satélites parten a la izquierda, arriba a la derecha y abajo.
    # Desplazarse por contornos fijos evita que las órbitas vibren.
    for path_index, start in ((0, 27), (1, 34), (1, 0)):
        path = ORB_PATHS[path_index]
        x, y = path[(start + frame * len(path) // FRAMES) % len(path)]
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                pixel(image, cx + x + dx, cy + y + dy)
    return image


def write_anim_header(path, static, orbs):
    # Pixels shared by all original frames can be stored once. Reconstructing
    # the full original frames below guards this optimization against drift.
    fixed = bytearray(bitmap(static))
    orb_data = [bitmap(orb) for orb in orbs]
    for i in range(len(fixed)):
        common = 0xFF
        for data in orb_data:
            common &= data[i]
        fixed[i] |= common
    static_data = bytes(fixed)
    positions = []
    for frame in range(FRAMES):
        for path_index, start in ((0, 27), (1, 34), (1, 0)):
            orbit = ORB_PATHS[path_index]
            x, y = orbit[(start + frame * len(orbit) // FRAMES) % len(orbit)]
            positions.extend((15 + x, ORB_Y + 16 + y))
    assert 1 <= FRAMES <= 8 and 120 <= FRAME_MS <= 200

    def rows(data):
        return "\n".join("    " + ", ".join(f"0x{b:02X}" for b in data[i:i + 16]) + ","
                         for i in range(0, len(data), 16))

    total = len(static_data) + len(positions)
    position_rows = []
    for frame in range(FRAMES):
        pairs = positions[frame * 6:frame * 6 + 6]
        position_rows.append("    {" + ", ".join(
            f"{{0x{pairs[i]:02X}, 0x{pairs[i + 1]:02X}}}" for i in range(0, 6, 2)) + "},")
    path.write_text(
        f"// Velion: 32 x 128, MSB-first rows; {total} bytes "
        f"(512 static + {len(positions)} satellite coordinates).\n"
        "#pragma once\n\n#include <stdint.h>\n\n"
        f"#define VELION_ANIM_FRAMES {FRAMES}\n#define VELION_ORB_Y {ORB_Y}\n"
        f"#define VELION_ORB_H {ORB_H}\n#define VELION_FRAME_MS {FRAME_MS}\n\n"
        "static const uint8_t PROGMEM velion_static[512] = {\n"
        + rows(static_data) + "\n};\n\n"
        "static const uint8_t PROGMEM velion_satellites[VELION_ANIM_FRAMES][3][2] = {\n"
        + "\n".join(position_rows) + "\n};\n", encoding="utf-8")


def write_anim_html(path):
    path.write_text(f'''<!doctype html>
<html lang="es"><meta charset="utf-8"><title>Velion animado</title>
<style>body {{ background: #111; color: #daf6ff; font-family: sans-serif; text-align: center }}
canvas {{ max-width: 100%; image-rendering: pixelated }}</style>
<h1>Velion animado</h1><p>OLED lógico 32 × 128 · {FRAME_MS} ms por fotograma</p>
<canvas id="oled" width="192" height="768" aria-label="Logo Velion animado"></canvas>
<script>
const image = new Image(), canvas = document.getElementById('oled');
const ctx = canvas.getContext('2d');
image.onload = () => {{
  const start = performance.now();
  function draw(now) {{
    const frame = Math.floor((now - start) / {FRAME_MS}) % {FRAMES};
    ctx.drawImage(image, frame * 192, 0, 192, 768, 0, 0, 192, 768);
    requestAnimationFrame(draw);
  }}
  requestAnimationFrame(draw);
}};
image.src = 'anim_frames.png';
</script></html>
''', encoding="utf-8")


def verify_animation_header(path, expected):
    """Compare the emitted static bitmap and satellite positions to every original frame."""
    header = path.read_text(encoding="utf-8")
    def values(name):
        match = re.search(r"\b" + name + r"\[[^=]+?=\s*\{(.*?)\};", header, re.S)
        assert match, f"missing {name}"
        return [int(value, 16) for value in re.findall(r"0x([0-9A-Fa-f]{2})", match.group(1))]
    static = values("velion_static")
    positions = values("velion_satellites")
    assert len(static) == 512 and len(positions) == FRAMES * 3 * 2
    for frame in range(FRAMES):
        actual = static.copy()
        for i in range(3):
            x, y = positions[frame * 6 + i * 2:frame * 6 + i * 2 + 2]
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    px, py = x + dx, y + dy
                    assert 0 <= px < WIDTH and 0 <= py < HEIGHT
                    actual[py * 4 + px // 8] |= 0x80 >> (px % 8)
        assert bytes(actual) == bitmap(expected[frame]), f"frame {frame} differs"
    # Check the same restore-old, draw-new transition used on the display.
    for frame in range(FRAMES):
        pixels = [row[:] for row in expected[frame]]
        for i in range(3):
            x, y = positions[frame * 6 + i * 2:frame * 6 + i * 2 + 2]
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    px, py = x + dx, y + dy
                    pixels[py][px] = bool(static[py * 4 + px // 8] & (0x80 >> (px % 8)))
        next_frame = (frame + 1) % FRAMES
        for i in range(3):
            x, y = positions[next_frame * 6 + i * 2:next_frame * 6 + i * 2 + 2]
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    pixels[y + dy][x + dx] = 1
        assert bitmap(pixels) == bitmap(expected[next_frame]), f"transition {frame} differs"
    print(f"OK: {FRAMES} satellite frames and transitions match the original bitmaps")


def main():
    images = candidates()
    for number, image in enumerate(images, 1):
        write_header(HERE / f"velion_logo_{number}.h", image, number)
        write_preview(HERE / f"preview_{number}.png", (image,))
    write_preview(HERE / "preview_all.png", images)
    static = final_static()
    orbs = [final_orb(frame) for frame in range(FRAMES)]
    final = [[[a | b for a, b in zip(static_row, orb_row)]
              for static_row, orb_row in zip(static, orb)] for orb in orbs]
    write_anim_header(HERE / "velion_anim.h", static, orbs)
    verify_animation_header(HERE / "velion_anim.h", final)
    # build.sh uses the stub if the generated OLED asset is unavailable.
    (HERE.parent / "firmware/stub/velion_anim.h").write_text(
        (HERE / "velion_anim.h").read_text(encoding="utf-8"), encoding="utf-8")
    write_preview(HERE / "preview_final.png", final[:1])
    write_preview(HERE / "anim_frames.png", final, scale=6, gap=0)
    write_anim_html(HERE / "anim_preview.html")


if __name__ == "__main__":
    main()
