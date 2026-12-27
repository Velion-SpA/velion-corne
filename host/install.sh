#!/bin/bash
set -euo pipefail

repo="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
python="$repo/.venv/bin/python"
agent="$HOME/Library/LaunchAgents/com.velion.corne-host.plist"
if [[ ! -x "$python" ]]; then
    echo "Falta $python; crea .venv e instala hidapi primero." >&2
    exit 1
fi
mkdir -p "$HOME/Library/LaunchAgents" "$HOME/Library/Logs"
launchctl bootout "gui/$UID/com.velion.corne-host" 2>/dev/null || true
"$python" - "$repo" "$HOME" "$agent" <<'PY'
import plistlib
import sys
from pathlib import Path

repo, home, target = sys.argv[1:]
with open(Path(repo) / 'host/com.velion.corne-host.plist', 'rb') as f:
    data = plistlib.load(f)
data['ProgramArguments'] = [arg.replace('__REPO_PATH__', repo) for arg in data['ProgramArguments']]
for key in ('StandardOutPath', 'StandardErrorPath'):
    data[key] = data[key].replace('__HOME_PATH__', home)
with open(target, 'wb') as f:
    plistlib.dump(data, f)
PY
launchctl bootstrap "gui/$UID" "$agent"
echo "Instalado. Log: $HOME/Library/Logs/velion-corne-host.log"
