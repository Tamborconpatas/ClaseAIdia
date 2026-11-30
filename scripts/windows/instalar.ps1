# Deja el servidor de ClaseAIdia arrancando solo cada vez que el usuario inicia sesion en Windows (no pide administrador).
#   .\instalar.ps1            instala (o actualiza) el inicio automatico y arranca el servidor ahora
#   .\instalar.ps1 -Quitar    lo desinstala y detiene el servidor
# Para que tambien vuelva solo despues de un corte de luz, Windows debe iniciar sesion solo (ver README, "Servidor 24/7").
param([switch]$Quitar)
$ErrorActionPreference = 'Stop'
$nombre = 'ClaseAIdia-servidor'

function Procesos-Del-Servidor {
    Get-CimInstance Win32_Process |
        Where-Object { ($_.CommandLine -match 'scripts[\\/]windows[\\/]servidor\.ps1' -or $_.CommandLine -match 'uvicorn api:app' -or $_.ExecutablePath -match '[\\/]ClaseAIdia\.exe$') -and $_.ProcessId -ne $PID }
}

function Detener-Servidor {
    try { Stop-ScheduledTask -TaskName $nombre -ErrorAction Stop } catch { }
    # Detener la tarea no cierra al servidor que lanzo: se buscan el supervisor y uvicorn por su linea de comando.
    # Primero el supervisor (si no, levantaria otro uvicorn al ver caer el primero) y luego lo que haya quedado.
    for ($i = 0; $i -lt 3; $i++) {
        $procesos = @(Procesos-Del-Servidor | Sort-Object { $_.Name -ne 'powershell.exe' })
        if ($procesos.Count -eq 0) { break }
        foreach ($p in $procesos) { Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue }
        Start-Sleep -Seconds 1
    }
}

# Regla del cortafuegos para que entren los otros equipos del colegio (solo con el programa portable). Es lo unico que pide administrador:
# si la cuenta no lo es, Windows pide permiso; si no se da, el servidor queda instalado igual y se explica como hacerlo a mano.
function Cortafuegos([switch]$Quitar) {
    $exe = Join-Path (Split-Path -Parent (Split-Path -Parent $PSScriptRoot)) 'ClaseAIdia.exe'
    if (-not (Test-Path $exe)) { return }  # con el codigo fuente no hay .exe
    $argumentos = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSScriptRoot\cortafuegos.ps1`"", '-Programa', "`"$exe`"")
    if ($Quitar) { $argumentos += '-Quitar' }
    $admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    $pedir = @{}
    if (-not $admin) {
        Write-Host 'Para que los otros equipos del colegio puedan entrar, Windows va a pedir permiso de administrador (cortafuegos).'
        $pedir = @{ Verb = 'RunAs' }
    }
    try {
        $p = Start-Process powershell.exe -ArgumentList $argumentos -Wait -PassThru -WindowStyle Hidden @pedir
        if ($p.ExitCode -ne 0) { throw "codigo $($p.ExitCode)" }
        Write-Host $(if ($Quitar) { 'Cortafuegos: regla quitada.' } else { 'Cortafuegos: los otros equipos del colegio ya pueden entrar.' })
    } catch {
        Write-Host "Cortafuegos: no se pudo ($_). El servidor funciona, pero los otros equipos no podran entrar hasta que alguien con administrador corra"
        Write-Host "  scripts\windows\cortafuegos.ps1 -Programa `"$exe`"   (ver LEEME.txt, punto 4)."
    }
}

if ($Quitar) {
    Detener-Servidor
    Unregister-ScheduledTask -TaskName $nombre -Confirm:$false -ErrorAction SilentlyContinue
    Cortafuegos -Quitar
    Write-Host 'Listo: el servidor ya no arranca solo.'
    exit 0
}

$script = Join-Path $PSScriptRoot 'servidor.ps1'
$accion = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$script`""
$disparador = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
$config = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable `
    -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 99 -RestartInterval (New-TimeSpan -Minutes 1) -MultipleInstances IgnoreNew
Detener-Servidor
Register-ScheduledTask -TaskName $nombre -Action $accion -Trigger $disparador -Settings $config -Force `
    -Description 'Mantiene encendido el servidor de ClaseAIdia (se reinicia solo si se cae).' | Out-Null

# Con corriente conectada, que el equipo no se suspenda ni hiberne (cambia el plan de energia actual del usuario).
powercfg /change standby-timeout-ac 0
powercfg /change hibernate-timeout-ac 0

# Antes de arrancar: si el servidor abre el puerto sin regla, Windows pregunta en una sesion que nadie mira y deja un bloqueo.
Cortafuegos

Start-ScheduledTask -TaskName $nombre
Write-Host 'Listo: el servidor arranca solo al iniciar sesion y se levanta si se cae. Ya esta corriendo.'
Write-Host 'Registros en la carpeta logs\ . Para desinstalar: instalar.ps1 -Quitar'
