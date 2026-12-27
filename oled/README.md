# Velion para el OLED derecho

El diseño final combina el orbe y el divisor fino de la propuesta 3 con **VELION apilado de arriba hacia abajo**. Dos órbitas inclinadas, un núcleo y tres satélites forman el orbe. Los satélites recorren los trazos en 8 fotogramas de 160 ms.

- [`preview_final.png`](preview_final.png): primer fotograma, ampliado 8×.
- [`anim_preview.html`](anim_preview.html): animación ampliada 6× (necesita [`anim_frames.png`](anim_frames.png)).
- [`preview_all.png`](preview_all.png): las tres propuestas anteriores.

El lienzo lógico es de 32 × 128 píxeles con `OLED_ROTATION_270`. Las vistas previas muestran los píxeles blanco azulado sobre negro; comprueba el contraste y la orientación en el OLED físico.

## Regenerar

```sh
python3 oled/velion_logo.py
```

El script solo necesita Python 3 y su biblioteca estándar. Regenera los headers y las vistas previas, además de la copia de respaldo `firmware/stub/velion_anim.h`. Comprueba que los 8 fotogramas y las 8 transiciones reconstruidas sean idénticos a los bitmaps originales.

## Formato e integración QMK

[`velion_anim.h`](velion_anim.h) contiene en `PROGMEM` un bitmap `velion_static[512]` de 128 filas consecutivas de 4 bytes, con el bit más significativo a la izquierda. Incluye el texto, las órbitas y el núcleo. `velion_satellites[8][3][2]` guarda las coordenadas lógicas x, y del centro de cada satélite de 3 × 3 píxeles. En total son **560 bytes** de datos, frente a 1.536 antes; el cambio neto de firmware debe medirse con una compilación.

Dibuja el bitmap fijo y los tres satélites iniciales con `oled_write_pixel`. Para avanzar, restaura los 3 × 3 píxeles de cada satélite anterior a sus valores del bitmap fijo y después dibuja los tres satélites nuevos. Así se conservan las órbitas que quedan debajo sin redibujar toda la pantalla. `firmware/velion/keymap.c` implementa este procedimiento usando coordenadas lógicas y `VELION_FRAME_MS`.

## Pantalla izquierda

[`left_preview.png`](left_preview.png) muestra, de izquierda a derecha, BASE sin datos del host, NAV con ⌘, NÚMEROS con 72 WPM y SÍMBOLOS con Caps Lock. Los últimos tres ejemplos también muestran datos de host ficticios. Sin host aparece el orbe fijo, reutilizando el bitmap de la pantalla derecha; desaparece al recibir datos y vuelve tras el tiempo de espera. `FIJO` indica una capa conmutada y `HOLD` una capa mantenida. La barra de WPM alcanza el máximo a 120 WPM; la barra `C` indica CPU. Los modificadores y Caps se invierten cuando están activos. La marquesina usa cinco caracteres, pasa a mayúsculas y reemplaza los caracteres no representables por `?`.

```sh
python3 -B oled/left_ui.py
python3 -B oled/test_host_protocol.py
```

El generador crea `firmware/velion/velion_font.h` (384 bytes para el texto y 7 para el icono ⌘) y compila temporalmente el mismo `firmware/velion/left_ui.h` utilizado por el firmware para producir la vista previa. Comprueba que los cambios incrementales coincidan con redibujos completos y que un estado inalterado no dibuje. Necesita un compilador de C disponible como `cc`, además de Python 3. El OLED físico sigue necesitando comprobación de contraste y orientación.

## Datos del host por VIA

Se admiten informes `id_custom_set_value` (`0x07`), canal personalizado `0x00`: hora (`0x01`, h/m/s), CPU (`0x02`, 0–100), RAM (`0x03`, 0–100), estado multimedia (`0x04`, 0/1/2), fragmento ASCII (`0x05`, offset/longitud/hasta 26 bytes) y confirmación del texto (`0x06`, longitud hasta 48). El handler deja intacto un informe válido y devuelve `0xFF` en el primer byte para uno no admitido o inválido. La RAM se recibe pero no se muestra por falta de espacio. El reloj avanza localmente y los widgets del host se ocultan tras 10 segundos sin informes válidos; VIA y los controles de luces siguen usando sus propios canales.
