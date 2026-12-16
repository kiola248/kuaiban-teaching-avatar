param([switch]$VoiceV11)
$previous = @($env:VOXCPM2_API_URL, $env:VOXCPM2_STREAM_URL, $env:VOXCPM2_PROTOCOL)
try {
if ($VoiceV11) {
    $port = if ($env:VOICE_API_PORT) { [int]$env:VOICE_API_PORT } else { 8420 }
    $base = "http://127.0.0.1:$port"
    $health = Invoke-RestMethod "$base/health" -TimeoutSec 5 -ErrorAction Stop
    $voices = Invoke-RestMethod "$base/voices" -TimeoutSec 5 -ErrorAction Stop
    if (!$health.ready -or !$voices.locked -or $voices.default -ne 'ref_16k') { throw 'Voice v1.1 is not ready.' }
    $env:VOXCPM2_API_URL = $base
    $env:VOXCPM2_STREAM_URL = $base
    $env:VOXCPM2_PROTOCOL = 'v1.1'
}
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$pythonPath = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $pythonPath)) { throw 'Please create .venv and install backend/requirements.txt first. See README.md.' }
if (-not (Test-Path -LiteralPath 'frontend/dist/index.html')) { throw 'Please run npm install and npm run build in frontend first.' }
& $pythonPath -m backend.app


} finally {
    if ($VoiceV11) {
        $env:VOXCPM2_API_URL, $env:VOXCPM2_STREAM_URL, $env:VOXCPM2_PROTOCOL = $previous
    }
}
