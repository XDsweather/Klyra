# Run from scripts/setup_gpu_server.bat on the private Windows inference machine.
param([switch]$FirewallOnly)
$ErrorActionPreference = "Stop"
$ollama = (Get-Command ollama.exe -ErrorAction Stop).Source
$null = Get-Command nvidia-smi.exe -ErrorAction Stop
$private = Get-NetConnectionProfile | Where-Object { $_.NetworkCategory -eq "Private" -and $_.IPv4Connectivity -ne "Disconnected" } | Select-Object -First 1
if (-not $private) { throw "A private network is required. The firewall was not changed." }
$ip = Get-NetIPAddress -InterfaceIndex $private.InterfaceIndex -AddressFamily IPv4 |
    Where-Object { $_.IPAddress -notlike "169.254.*" -and $_.AddressState -eq "Preferred" } |
    Select-Object -ExpandProperty IPAddress -First 1
if (-not $ip) { throw "No LAN IPv4 address on the private interface." }
# Only the firewall update requires an elevated process.
if ($FirewallOnly) {
    $ruleName = "Klyra-Ollama-Private-11434"
    if (Get-NetFirewallRule -Name $ruleName -ErrorAction SilentlyContinue) {
        Remove-NetFirewallRule -Name $ruleName
    }
    New-NetFirewallRule -Name $ruleName -DisplayName "Klyra Ollama private LAN" -Program $ollama -Direction Inbound -Action Allow -Protocol TCP -LocalPort 11434 -Profile Private -RemoteAddress LocalSubnet | Out-Null
    exit 0
}
$listener = Get-NetTCPConnection -State Listen -LocalPort 11434 -ErrorAction SilentlyContinue
if ($listener) {
    foreach ($socket in $listener) {
        $owner = Get-Process -Id $socket.OwningProcess
        if ($owner.Path -ne $ollama -or $socket.LocalAddress -notin @("0.0.0.0","::",$ip)) {
            throw "Port 11434 is already in use. Exit the local Ollama tray app and rerun setup."
        }
    }
}
Write-Host "Allow the Windows permission prompt to update the private Ollama firewall rule."
$arguments = '-NoLogo -NoProfile -File "' + $PSCommandPath + '" -FirewallOnly'
$firewall = Start-Process -FilePath "$PSHOME\powershell.exe" -ArgumentList $arguments -Verb RunAs -Wait -PassThru
if ($firewall.ExitCode -ne 0) { throw "Could not create the private firewall rule." }
$env:OLLAMA_HOST = "0.0.0.0:11434"
[Environment]::SetEnvironmentVariable("OLLAMA_HOST", $env:OLLAMA_HOST, "User")
$env:OLLAMA_NO_CLOUD = "1"
$env:OLLAMA_MAX_LOADED_MODELS = "2"
$env:OLLAMA_NUM_PARALLEL = "1"
if (-not $listener) {
    Start-Process -FilePath $ollama -ArgumentList "serve" -WindowStyle Hidden
}
$ready = $false
for ($i=0; $i -lt 30; $i++) {
    try {
        $null = Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 2
        $ready = $true
        break
    } catch { Start-Sleep -Seconds 1 }
}
if (-not $ready) { throw "Ollama is not responding on port 11434." }
$env:KLYRA_PC_IP = $ip
Write-Host "Private LAN address $ip"
Write-Host "OLLAMA_URL=http://$($ip):11434"
& ".\.venv\Scripts\python.exe" -m backend.tools.stage setup_gpu_server
if ($LASTEXITCODE -ne 0) { throw "GPU setup did not finish. Check output above." }
