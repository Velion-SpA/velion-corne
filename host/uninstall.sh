#!/bin/bash
set -euo pipefail

agent="$HOME/Library/LaunchAgents/com.velion.corne-host.plist"
launchctl bootout "gui/$UID/com.velion.corne-host" 2>/dev/null || true
if [[ -f "$agent" ]]; then
    unlink "$agent"
fi
echo "Agente desinstalado; el log se conserva en ~/Library/Logs/velion-corne-host.log."
