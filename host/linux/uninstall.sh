#!/bin/bash
set -euo pipefail
config="${XDG_CONFIG_HOME:-$HOME/.config}"
if command -v systemctl >/dev/null 2>&1 && systemctl --user show-environment >/dev/null 2>&1; then
    systemctl --user disable --now velion-corne-host.service 2>/dev/null || true
fi
for file in "$config/systemd/user/velion-corne-host.service" "$config/autostart/velion-corne-host.desktop"; do
    if [[ -f "$file" ]]; then unlink "$file"; fi
done
if command -v systemctl >/dev/null 2>&1 && systemctl --user show-environment >/dev/null 2>&1; then
    systemctl --user daemon-reload
fi
echo 'Autostart desinstalado; se conservan el entorno virtual, el registro y la regla udev.'
echo 'Si quieres quitar la regla udev, bórrala manualmente con privilegios y recarga udev.'
