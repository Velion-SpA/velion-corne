$ErrorActionPreference = 'Stop'
$taskName = 'VelionCorneHost-' + [System.Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$task = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
if ($task) {
    Stop-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
    Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
}
Write-Host 'Autostart desinstalado; se conservan el entorno virtual y los registros en %LOCALAPPDATA%\VelionCorne.'
