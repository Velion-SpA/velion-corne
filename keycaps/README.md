# Keycaps MX para Corne

Modelos paramétricos en milímetros para el Corne de 42 teclas, con vástago Cherry MX. Son aproximaciones diseñadas desde cero, no copias de los modelos de referencia ni una garantía de ajuste: **imprime el kit primero** y prueba con tus switches y tu impresora. La base mide 18 × 18 mm para 1u y 18 × 27 mm para los dos pulgares interiores 1,5u; su lado largo va de adelante hacia atrás. El origen de cada STL está en el centro del borde inferior; +Z apunta hacia la tapa y −Y hacia ti.

## Perfiles y diseños

- **Plano**: uniforme, 8,5 mm, tapa plana para diseños de acento.
- **DSA**: uniforme, 7,6 mm, tapa cóncava esférica; el pulgar 1,5u tiene una concavidad alargada.
- **SA**: alto, cerca de 12 mm, con concavidad esférica e inclinación para fila superior (r1), central (r2), inferior (r3) y pulgares.
- **Bajo ergonómico**: cerca de 5,9 mm, cóncavo cilíndrico y esculpido por fila. Se inspira en la idea de los Choc v2 ergonómicos pero tiene vástago MX; no es compatible con switches Choc. Para conservar el grosor del techo su ranura de inserción es de aproximadamente 3,35 mm en vez de 4 mm: prueba con cuidado que tu switch no haga tope antes de asentar la tecla.

Puedes elegir una tapa sin diseño o una con incrustación AMS: **orbe** y **V** de Velion; **órbita**, dibujada una sola vez sobre el teclado completo y recortada para cada tecla lateral o de pulgar; y **letra** para las 30 posiciones alfa en plano y DSA. Las leyendas corresponden a la capa base de `layout.js`: incluyen Ñ y los signos `,`, `.` y `-`. El orbe y la V son redibujos simplificados para impresión, no calcos exactos. Las incrustaciones tienen aproximadamente 0,6 mm de profundidad y siguen la superficie superior. Las filas esculpidas usan r1 arriba, r2 en la fila de inicio, r3 abajo y `thumb` en los pulgares.

La opción artesanal de mezclar residuos en un molde es un proyecto aparte: aquí **no se incluye ni se ha probado** el molde externo mencionado en la propuesta. Antes de calentar restos, revisa las instrucciones y compatibilidad del fabricante, la ventilación y la seguridad de la impresora/equipo; no supongas que ese molde sirve para estos vástagos.

## Regenerar

Desde la raíz del repositorio, con Python 3 y `manifold3d`, `trimesh` y `numpy` instalados en `.venv`:

```sh
.venv/bin/python -I -B keycaps/gen/build.py
.venv/bin/python -I -B keycaps/gen/test_keycaps.py
```

Opciones del generador:

```sh
.venv/bin/python -I -B keycaps/gen/build.py --quick
.venv/bin/python -I -B keycaps/gen/build.py --clearance 0.15
.venv/bin/python -I -B keycaps/gen/build.py --only dsa --quick
```

`--quick` reduce la resolución circular para previsualizar; omítelo para la versión de mayor resolución. `--clearance` suma holgura al ancho de ambas ranuras de la cruz MX (valor predeterminado 0,10 mm; rango admitido 0–0,5 mm). No altera los cuatro cupones con sus holguras fijas. `--only` limita los perfiles del manifiesto generado, pero siempre genera el kit; reconstruye sin `--only` para recuperar todos los perfiles en el manifiesto. Los archivos antiguos no se borran automáticamente.

Los STL binarios, `manifest.json` y `kit/kit.3mf` quedan en `keycaps/models/`. Los cuerpos normales están en `bodies/`; para una incrustación usa **su cuerpo con bolsillo**, en `legends/`, junto con su STL `inlay` correspondiente, no el cuerpo normal sin bolsillo. El manifiesto vincula cada pareja y conserva sus posiciones. No cambies la posición relativa de los STL de una pareja.

## Modelos descargados y conversión local

Para probar tus modelos originales, deja los STL que descargaste en estas carpetas, sin ejecutar programas incluidos en las descargas:

- `keycaps/upstream/klp-lame-kailh-low-profile-choc-keycaps/`
- `keycaps/upstream/kailh-choc-ergonomic-sculpted-keycaps/`
- `keycaps/upstream/simple-cherry-mx-keycap/`

Si existe `keycaps/upstream/`, el comando de regeneración también produce la biblioteca local; puedes usar `--upstream` para solicitarla explícitamente o `--no-upstream` para omitirla. Se leen solo los STL reconocidos como datos de malla. La conversión muestrea la superficie superior, reconstruye el faldón y añade la cruz MX del generador: **tampoco se conservan los soportes ni los vástagos Choc originales**. Simple MX se reconstruye con el mismo procedimiento usando su superficie plana; ya no es una copia sin cambios del STL descargado.

La biblioteca queda en `keycaps/models/upstream/`, con su propio `manifest.local.json` y `contact-sheet.png`; las rutas del manifiesto son relativas a esa carpeta. Ofrece tamaños originales con separaciones mayores y versiones escaladas a 18 × 18 mm, además de pulgares alargados 1,5u. KLP incluye Normal, Tilted, Homing, Thumb y variantes Saddle; mugika incluye flat, angled, home y thumb. Homing se identifica para F y J. Los originales y **todas** estas salidas se mantienen locales: ambas carpetas están en `.gitignore` y excluidas del despliegue. Así evitas publicar accidentalmente derivados con condiciones de compartir igual o uso no comercial; incluso el derivado CC BY se mantiene local en este flujo. El manifiesto público no los referencia.

Atribuciones de las fichas descargadas:

- [KLP Lame](https://www.printables.com/model/552557-klp-lame-kailh-low-profile-choc-keycaps), de **braindefender**, **CC BY-SA 4.0**; las conversiones son adaptaciones para vástago MX.
- [Kailh Choc Ergonomic Sculpted Keycaps](https://www.printables.com/model/400911-kailh-choc-ergonomic-sculpted-keycaps), de **mugika9**, **CC BY-NC 4.0**; las conversiones son adaptaciones para vástago MX y la licencia no permite uso comercial.
- [Simple Cherry MX Keycap](https://www.printables.com/model/118708-simple-cherry-mx-keycap), de **3dNerdcave**, **CC BY 4.0**; aquí se reconstruye y adapta su superficie.

Para compartir cualquier derivado, revisa primero la licencia aplicable y conserva la atribución, el enlace, la indicación de cambios y las demás condiciones. No publiques los archivos de este flujo local por accidente. Para imprimir una conversión, prueba primero con el borde inferior sobre la cama y la superficie esculpida hacia arriba; revisa la vista por capas y los puentes antes de decidir si hacen falta soportes desde la cama. Imprime una pieza de prueba, comprueba la holgura del switch y el acabado de la tapa, y evita forzar la cruz.

## Kit de prueba

Abre `keycaps/models/kit/kit.3mf` en Bambu Studio u OrcaSlicer para ver las piezas separadas y agrupadas por prueba:

1. **Cuatro cupones MX 0,05 / 0,10 / 0,15 / 0,20 mm**, marcados en la tapa: compara qué holgura encaja firme sin forzar ni agrietar el vástago. Prueba varias veces; la calibración, orientación y material afectan el resultado.
2. **Acento con orbe**: compara el ajuste del bolsillo, colores AMS y un posible filamento translúcido.
3. **Alfa DSA**: revisa comodidad y acabado de una superficie cóncava.
4. **Pulgar plano 1,5u**: comprueba espacio, orientación y comodidad de la tecla larga antes de imprimir el juego completo.

## Impresión y AMS

- En el slicer, importa el cuerpo con bolsillo y su leyenda **como un objeto con piezas**, manteniendo coordenadas compartidas, y asigna un filamento a cada pieza. Si el importador pregunta si son partes de un mismo objeto, responde que sí. El 3MF del kit ya agrupa cuerpo y leyenda; revisa el resultado y la vista por capas antes de imprimir.
- Empieza con **PLA** y ajusta temperaturas, ventilación y retracción según el fabricante del filamento. Usa capas de **0,12 mm o más finas** para las leyendas; revisa que las líneas delgadas aparezcan en la vista previa y que tu boquilla pueda reproducirlas.
- **Plano:** puedes apoyar la tapa plana contra la cama para un acabado liso y reducir soportes internos; verifica adhesión y el detalle de la incrustación. Si prefieres la tapa hacia arriba, prueba planchado (*ironing*) en las superficies planas y mira el resultado en el cupón.
- **DSA, SA y bajo:** normalmente prueba con el borde inferior sobre la cama y la concavidad hacia arriba, para no deformar la forma de contacto. Las filas SA/bajas están inclinadas y el planchado plano no reproduce la concavidad; compara el acabado en el kit. Para techos internos o puentes difíciles podrías necesitar soportes desde la cama: usa bloqueadores alrededor de la cruz y retíralos con cuidado. Según impresora y orientación, prueba sin soportes primero y revisa el resultado.
- No uses **acetona para alisar PLA**: no es el tratamiento apropiado. Para mejorar el acabado prueba capas más finas, planchado solo en zonas planas, lijado progresivo y, si corresponde, imprimación/pintura compatible. Evita forzar la cruz al instalar o retirar una tecla.
