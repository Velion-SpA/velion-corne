# Velion para el OLED derecho

El diseño final combina el orbe y el divisor fino de la propuesta 3 con **VELION apilado de arriba hacia abajo**, en letras más grandes. El orbe retoma la geometría asimétrica del símbolo original: dos órbitas exteriores inclinadas, un núcleo sólido con estrella y tres satélites. Las órbitas interiores se omiten para mantener limpio el centro a 32 píxeles. Los satélites recorren los trazos en 8 fotogramas; las órbitas, el núcleo y las letras permanecen fijos. El ciclo dura 1,28 segundos (160 ms por fotograma).

- [`preview_final.png`](preview_final.png): primer fotograma, ampliado 8×.
- [`anim_preview.html`](anim_preview.html): abre este archivo en tu navegador para ver el ciclo a escala 6×; necesita [`anim_frames.png`](anim_frames.png) en la misma carpeta.
- [`anim_frames.png`](anim_frames.png): tira con los 8 fotogramas consecutivos, ampliados 6×.
- [`preview_all.png`](preview_all.png): las tres propuestas anteriores, para comparar.

El lienzo **lógico** mide 32 × 128 píxeles con `OLED_ROTATION_270`; configura esa rotación al integrar el logo. Los píxeles se muestran blanco azulado sobre negro en las vistas previas. Conviene comprobar el contraste y la orientación en el OLED físico.

## Regenerar

Desde la raíz del repositorio ejecuta:

```sh
python3 oled/velion_logo.py
```

Solo necesitas Python 3 y su biblioteca estándar. El script regenera el diseño final animado, las vistas previas y las tres propuestas originales con sus headers.

## Formato e integración QMK

[`velion_anim.h`](velion_anim.h) contiene `velion_static[512]` y `velion_orb_frames[VELION_ANIM_FRAMES][VELION_ORB_H * 4]` en `PROGMEM`. La imagen fija tiene **128 filas consecutivas de 4 bytes** y deja vacía la región del orbe. Cada fotograma contiene solo las filas de esa región, desde `VELION_ORB_Y` por `VELION_ORB_H` filas. En ambos arreglos, el bit más significativo de cada byte es el píxel más a la izquierda, y 1 significa encendido. El bitmap fijo ocupa 512 bytes y los 8 fotogramas de 32 filas ocupan 1.024 bytes: **1.536 bytes en total**. No es el formato por páginas de `oled_write_raw`.

Dibuja mediante coordenadas lógicas para que QMK aplique la rotación. Por ejemplo, con el header accesible desde tu keymap:

```c
#include QMK_KEYBOARD_H
#include "velion_anim.h"

// En oled_init_user: return OLED_ROTATION_270;
static void draw_velion(uint8_t frame) {
    frame %= VELION_ANIM_FRAMES;
    for (uint8_t y = 0; y < 128; ++y) {
        for (uint8_t x = 0; x < 32; ++x) {
            uint16_t offset = (uint16_t)y * 4 + x / 8;
            uint8_t byte = pgm_read_byte(&velion_static[offset]);
            if (y >= VELION_ORB_Y && y < VELION_ORB_Y + VELION_ORB_H) {
                uint16_t orb_offset = (uint16_t)(y - VELION_ORB_Y) * 4 + x / 8;
                byte |= pgm_read_byte(&velion_orb_frames[frame][orb_offset]);
            }
            oled_write_pixel(x, y, (byte & (0x80u >> (x % 8))) != 0);
        }
    }
}
```

Llama a `draw_velion(frame)` desde la tarea OLED del lado derecho y avanza `frame` cada `VELION_FRAME_MS` milisegundos, volviendo a cero tras el último fotograma. Adapta la detección de lado y la ruta del header a tu keymap. El ejemplo dibuja también los píxeles apagados, por lo que reemplaza el lienzo lógico completo. Los headers `velion_logo_<n>.h` se conservan para las propuestas anteriores; incluye solo el que uses.
