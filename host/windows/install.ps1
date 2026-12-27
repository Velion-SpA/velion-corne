$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$venv = Join-Path $PSScriptRoot '.venv'
$python = Join-Path $venv 'Scripts/python.exe'
$pythonw = Join-Path $venv 'Scripts/pythonw.exe'
$script = Join-Path $repo 'host/velion_corne_host.py'
$logs = Join-Path $env:LOCALAPPDATA 'VelionCorne'
New-Item -ItemType Directory -Force -Path $logs | Out-Null
& py -3 -m venv $venv
if ($LASTEXITCODE -ne 0) { throw 'No se pudo crear el entorno virtual.' }
& $python -m pip install hidapi
if ($LASTEXITCODE -ne 0) { throw 'No se pudo instalar hidapi.' }
& $python -m pip install winsdk
if ($LASTEXITCODE -ne 0) { Write-Warning 'No se pudo instalar winsdk; se intentará PowerShell para música.' }
$log = Join-Path $logs 'host.log'
$arguments = '"{0}" --verbose --log-file "{1}"' -f $script, $log
$action = New-ScheduledTaskAction -Execute $pythonw -Argument $arguments -WorkingDirectory $repo
$trigger = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
$settings = New-ScheduledTaskSettingsSet -Hidden -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Seconds 0)
$taskName = 'VelionCorneHost-' + [System.Security.Principal.WindowsIdentity]::GetCurrent().User.Value
Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null
Start-ScheduledTask -TaskName $taskName
Write-Host "Instalado para tu usuario. Registro: $log"
