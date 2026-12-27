# Datos de tu Mac en el Corne

Este acompañante para macOS envía hora, CPU, RAM y canción actual a la pantalla OLED izquierda por el canal personalizado de VIA. Necesitas firmware compatible con S12: con firmware anterior se reintenta sin cambiar el keymap ni la EEPROM. Si desconectas el teclado, vuelve a buscarlo cada tres segundos. La RAM es una estimación que considera recuperables las páginas libres e inactivas.

## Instalar

Necesitas Python 3, `hidapi` en `.venv` y una sesión gráfica de macOS:

```sh
python3 -m venv .venv
.venv/bin/pip install hidapi
bash host/install.sh
```

El instalador genera el LaunchAgent con la ruta absoluta del repositorio y lo inicia para tu usuario. Si mueves el repositorio, vuelve a instalarlo. El registro queda en `~/Library/Logs/velion-corne-host.log`.

La primera vez que consultes Music o Spotify, macOS puede pedirte permiso de **Automatización** para controlarlo. Acéptalo; también puedes revisarlo en Configuración del Sistema → Privacidad y seguridad → Automatización. Solo se consulta una app si ya está abierta, para no iniciarla. Si ambas reproducen, se prioriza Music.

Para probar una muestra sin abrir HID:

```sh
.venv/bin/python host/velion_corne_host.py --dry-run --once --verbose
```

También puedes ejecutar el programa sin opciones en primer plano; `--once` envía una sola muestra y `--verbose` muestra detalles.

## Desinstalar

```sh
bash host/uninstall.sh
```

El registro no se borra.

## Limitaciones

Solo se detectan Music y Spotify; no se detecta audio del navegador como YouTube. MediaRemote está restringido en versiones recientes de macOS, por eso no se usa. Los textos se convierten a ASCII y se limitan a 48 caracteres. La disponibilidad de los datos depende de los permisos y de que las apps respondan.
