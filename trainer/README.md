# Entrenador Corne

Abre `index.html` directamente en Chrome u otro navegador moderno: no necesitas servidor, instalación ni conexión. El progreso y los ajustes se guardan en el almacenamiento local del navegador; pueden desaparecer si borras los datos del sitio o usas navegación privada. El acceso a almacenamiento para archivos locales depende del navegador.

Avanza en orden desde la fila central. Puedes volver a una lección y consultar o reproducir su último intento. La guía destaca la tecla siguiente y las teclas que debes mantener; en las tildes, primero toca la tecla muerta y luego la vocal. Usa las flechas del teclado para las lecciones de navegación. En Ajustes puedes cambiar el manejo de errores, los sonidos, la voz y las guías; también puedes borrar el progreso con confirmación. En Practicar puedes pegar texto, hacer pruebas de 30, 60 o 120 segundos o una evaluación inicial de un minuto. El juego usa letras ya desbloqueadas.

La página carga `../layout.js` mediante un script clásico y construye el índice de teclas desde `window.CORNE_LAYOUT`: primero la base, después las capas al mantener y finalmente las alternadas. El teclado, las capas y la asignación de dedos también se leen de ese objeto. Para que un carácter agregado al corpus funcione, debe existir en el layout o ser una mayúscula o una vocal con tilde derivable de él. `tests.html` comprueba las rutas representativas y que las lecciones sean resolubles. Abre esa página en el navegador para ver los resultados.

Las pulsaciones y los tiempos registrados representan lo que recibe el navegador, no una medición física del firmware. La voz depende de las voces españolas instaladas en el sistema. Las pruebas de ubicación entregan métricas, pero no desbloquean lecciones automáticamente.

## Conectar el teclado

En **Conectar**, autoriza el Corne por USB en Chrome o Edge con WebHID. La página publicada por HTTPS no requiere instalación y envía solo la hora local: al conectar y luego en cada límite de minuto y cada cinco segundos. El teclado confirma la recepción; si el firmware no soporta los datos, verás un aviso. Al volver a abrir la página se busca automáticamente un teclado autorizado, sin mostrar el selector; también se intenta reconectar al enchufarlo de nuevo. Si WebHID no está disponible, incluso al abrir el archivo local, prueba la página publicada por HTTPS. Safari y Firefox no son compatibles.

Mantén la pestaña abierta, incluso mientras usas otras secciones del entrenador. Los navegadores pueden retrasar los temporizadores en segundo plano: la pantalla puede ocultar temporalmente los datos tras diez segundos sin mensajes y recuperarlos al volver a la pestaña. La web no lee CPU, RAM ni música; para eso instala el [compañero de escritorio](https://github.com/Velion-SpA/velion-corne/tree/main/host). Como el firmware conserva los últimos valores de CPU y música, al usar solo la web podrían mostrarse valores anteriores o CPU en cero, no mediciones actuales.

## Pruebas de interacción

Desde la raíz del repositorio, ejecuta `node trainer/e2e/run.mjs` con Node 22 o posterior y Google Chrome instalado en `/Applications/Google Chrome.app`. La prueba abre Chrome sin interfaz, usa un perfil temporal y lo elimina al terminar; no modifica tu progreso. Simula pulsaciones y composición mediante el protocolo de Chrome, por lo que no sustituye la prueba con el teclado físico.
