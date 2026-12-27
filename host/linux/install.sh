#!/bin/bash
set -euo pipefail
repo="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)"
venv="$repo/host/linux/.venv"
config="${XDG_CONFIG_HOME:-$HOME/.config}"
python3 -m venv "$venv"
"$venv/bin/python" -m pip install hidapi
mkdir -p "$config/systemd/user" "$config/autostart"
if command -v systemctl >/dev/null 2>&1 && systemctl --user show-environment >/dev/null 2>&1; then
    "$venv/bin/python" - "$repo" "$config" <<'PY'
import sys
from pathlib import Path
repo, config = map(Path, sys.argv[1:])
def quote(path):
    return '"' + str(path).replace('\\', '\\\\').replace('"', '\\"').replace('%', '%%') + '"'
template = (repo / 'host/linux/velion-corne-host.service').read_text()
output = template.replace('@PYTHON@', quote(repo / 'host/linux/.venv/bin/python')).replace('@SCRIPT@', quote(repo / 'host/velion_corne_host.py'))
(config / 'systemd/user/velion-corne-host.service').write_text(output)
PY
    systemctl --user daemon-reload
    systemctl --user enable --now velion-corne-host.service
    echo "Servicio habilitado. Log: journalctl --user -u velion-corne-host.service"
else
    "$venv/bin/python" - "$repo" "$config" <<'PY'
import sys
from pathlib import Path
repo, config = map(Path, sys.argv[1:])
def quote(path):
    return '"' + str(path).replace('\\', '\\\\').replace('"', '\\"').replace('`', '\\`').replace('$', '\\$').replace('%', '%%') + '"'
exec_line = quote(repo / 'host/linux/.venv/bin/python') + ' ' + quote(repo / 'host/velion_corne_host.py')
(config / 'autostart/velion-corne-host.desktop').write_text('[Desktop Entry]\nType=Application\nName=Velion Corne Host\nExec=' + exec_line + '\nTerminal=false\n')
PY
    echo "Autostart XDG instalado; se iniciará al entrar a tu escritorio."
fi
printf '\nPara otorgar acceso al teclado, ejecuta tú estos comandos y vuelve a conectarlo:\n'
printf 'sudo cp %q /etc/udev/rules.d/99-velion-corne.rules\n' "$repo/host/linux/99-velion-corne.rules"
printf '%s\n' 'sudo udevadm control --reload-rules' 'sudo udevadm trigger'
