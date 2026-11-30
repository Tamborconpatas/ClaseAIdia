# Deja pasar al ClaseAIdia.exe por el cortafuegos de Windows (o quita esa regla). Necesita administrador; lo llama instalar.ps1.
#   cortafuegos.ps1 -Programa C:\ClaseAIdia\ClaseAIdia.exe [-Quitar]
# Windows crea por su cuenta una regla por ruta del programa cuando alguien contesta el aviso de la primera vez; si el aviso no se
# contesta a tiempo la deja en *bloquear*, y un bloqueo gana sobre cualquier permitir. Por eso primero se borran las de bloqueo.
param([Parameter(Mandatory)][string]$Programa, [switch]$Quitar)
$ErrorActionPreference = 'Stop'
$nombre = 'ClaseAIdia (servidor)'

Get-NetFirewallApplicationFilter -Program $Programa -ErrorAction SilentlyContinue | Get-NetFirewallRule |
    Where-Object { $_.Action -eq 'Block' -or $_.DisplayName -eq $nombre } | Remove-NetFirewallRule
if ($Quitar) { exit 0 }

# TCP basta (la interfaz y la API van por http/https). Todos los perfiles: una red de colegio suele quedar como «Pública».
New-NetFirewallRule -DisplayName $nombre -Direction Inbound -Program $Programa -Protocol TCP -Action Allow -Profile Any | Out-Null
