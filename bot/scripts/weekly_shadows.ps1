# Run without arguments from Task Scheduler. -Register installs this job only.
param([switch]$Register)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
if ($Register) {
    $action = New-ScheduledTaskAction -Execute 'powershell.exe' -WorkingDirectory $root `
        -Argument "-NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$PSCommandPath`""
    $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -WakeToRun `
        -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew `
        -ExecutionTimeLimit (New-TimeSpan -Hours 1) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 20)
    $task = @{
        TaskPath = '\Edgelord\'
        TaskName = 'WeeklyShadows'
        Description = 'Freeze free Ridge and Blend forecasts, grade finals and publish to Firestore.'
        Action = $action
        Trigger = New-ScheduledTaskTrigger -Daily -At '10:00'
        Settings = $settings
    }
    $principal = New-ScheduledTaskPrincipal -UserId ([System.Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType S4U -RunLevel Limited
    try {
        Register-ScheduledTask @task -Principal $principal -Force -ErrorAction Stop
    } catch {
        Write-Warning "Background registration failed, using logged-in mode. $_"
        Register-ScheduledTask @task -Force -ErrorAction Stop
    }
    return
}

Set-Location -LiteralPath $root
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONUTF8 = '1'
$logDir = Join-Path $root 'logs'
New-Item -ItemType Directory -Path $logDir -Force | Out-Null
$log = Join-Path $logDir ("shadows-{0}.log" -f (Get-Date -Format 'yyyy-MM'))
Add-Content -LiteralPath $log -Value "$(Get-Date -Format o) starting weekly shadows" -Encoding utf8
$python = Join-Path $root '.venv\Scripts\python.exe'
# Windows PowerShell treats redirected native stderr as errors. Use the process exit code.
$ErrorActionPreference = 'Continue'
& $python -u -m edgelord.cli weekly-shadows 2>&1 | ForEach-Object {
    Add-Content -LiteralPath $log -Value "$_" -Encoding utf8
}
$code = $LASTEXITCODE
if ($null -eq $code) { $code = 1 }
Add-Content -LiteralPath $log -Value "$(Get-Date -Format o) exit $code" -Encoding utf8
exit $code
