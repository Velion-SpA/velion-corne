# Datos de tu computador en el Corne

El acompañante envía hora, CPU, RAM y canción actual a la OLED izquierda por el canal personalizado de VIA. Actualiza CPU y RAM cada dos segundos, y reenvía la hora y el estado de reproducción cada cinco segundos aunque no cambien (el nombre de la canción se envía solo cuando cambia, para no reiniciar la marquesina); también actualiza la hora al cambiar el minuto y consulta las aplicaciones de música cada tres segundos. Las consultas lentas no bloquean esos envíos: mientras esperan se conserva el último resultado. Necesitas el firmware compatible con S12: con uno anterior se reintenta sin cambiar el keymap ni la EEPROM. Al desconectar el teclado se busca nuevamente cada tres segundos. Instálalo una vez en cada computador; no se instala automáticamente al conectar el Corne. Si mueves el repositorio, vuelve a instalar el autoinicio.

## macOS

Necesitas Python 3, `hidapi` y una sesión gráfica:

```sh
python3 -m venv .venv
.venv/bin/pip install hidapi
bash host/install.sh
```

El instalador inicia un LaunchAgent para tu usuario; el registro queda en `~/Library/Logs/velion-corne-host.log`. La primera vez que consultes Music o Spotify, macOS puede pedir permiso de **Automatización**. Acéptalo o revísalo en Configuración del Sistema → Privacidad y seguridad → Automatización. Solo se consulta una app si ya está abierta; si ambas reproducen, se prioriza Music. La RAM es una estimación que considera recuperables las páginas libres e inactivas.

Para desinstalar el agente, sin borrar el registro:

```sh
bash host/uninstall.sh
```

## Windows

Necesitas Python 3 con el lanzador `py`, una sesión de usuario y PowerShell. Desde la raíz del repositorio:

```powershell
powershell -ExecutionPolicy Bypass -File host/windows/install.ps1
```

Se crea `host/windows/.venv`, se instala `hidapi` y se intenta instalar `winsdk` (opcional). Se registra una tarea programada oculta que se inicia al entrar a tu cuenta; los registros quedan en `%LOCALAPPDATA%\VelionCorne\host.log`. La consulta de música usa sesiones multimedia de Windows: la aplicación debe publicar su información y permitir el acceso a medios según sus permisos y la configuración de tu equipo. Si no está disponible el paquete WinRT, se intenta consultar con PowerShell; si tampoco funciona, no se muestra música.

Para quitar el autoinicio, conservando entorno y registros:

```powershell
powershell -ExecutionPolicy Bypass -File host/windows/uninstall.ps1
```

## Linux

Necesitas Python 3 con soporte de `venv`, `pip` y una sesión de usuario. Para música instala también `playerctl` y usa un reproductor compatible con MPRIS.

```sh
bash host/linux/install.sh
```

Se crea `host/linux/.venv` y se instala `hidapi`. Se habilita un servicio `systemd --user`; si no está disponible, se instala un autoinicio XDG que se ejecutará al entrar al escritorio. Con systemd, consulta el registro con `journalctl --user -u velion-corne-host.service`.

Para dar acceso al dispositivo hidraw, el instalador imprime los comandos `sudo` para copiar `host/linux/99-velion-corne.rules` y recargar udev; **no ejecuta sudo por ti**. Ejecútalos tú y vuelve a conectar el teclado. La regla usa `uaccess`, por lo que requiere una sesión local activa y soporte de logind; entornos sin ese soporte necesitan una política de permisos equivalente configurada por su administrador. La RAM se calcula con `MemAvailable` de `/proc/meminfo`.

Para quitar el autoinicio:

```sh
bash host/linux/uninstall.sh
```

Se conservan el entorno, los registros y la regla udev. Si ya no la necesitas, quítala manualmente con privilegios y recarga las reglas.

## Prueba y limitaciones

En macOS puedes probar una muestra sin abrir HID con:

```sh
.venv/bin/python host/velion_corne_host.py --dry-run --once --verbose
```

En Linux usa `host/linux/.venv/bin/python` y en Windows `host\windows\.venv\Scripts\python.exe` con las mismas opciones. También puedes ejecutar el programa sin opciones en primer plano; `--once` envía una muestra, `--verbose` muestra detalles y `--log-file RUTA` guarda el registro.

En macOS solo se detectan Music y Spotify, no audio del navegador como YouTube. En Linux depende de `playerctl` y MPRIS; en Windows depende de las sesiones multimedia y sus permisos. Si no hay reproductor compatible o la consulta falla, se indica que no hay música. Solo se muestra el nombre de la canción (sin el artista), convertido a ASCII y limitado a 48 caracteres. La disponibilidad depende de los permisos y de que las aplicaciones respondan. La escritura HID tiene tiempo límite; un controlador que quede bloqueado reiteradamente puede impedir nuevos intentos hasta reiniciar el acompañante.
