param([switch]$Offline, [switch]$Avatar)
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
$service = $null
$prior = @($env:VOXCPM2_API_URL,$env:VOXCPM2_STREAM_URL,$env:VOXCPM2_PROTOCOL,$env:AVATAR_RENDER_COMMAND,$env:HF_ENDPOINT)
try {
    $backend = '.\.venv\Scripts\python.exe'
    & $backend -m tools.check_voice_v11 --offline
    if ($LASTEXITCODE) { throw 'Offline validation failed' }
    if ($Offline) { return }
    $python = if ($env:VOICE_PYTHON) { $env:VOICE_PYTHON } else { '.\runtime\voice-venv\Scripts\python.exe' }
    if (!$env:VOICE_PYTHON -and !(Test-Path $python)) {
        & $backend -m venv runtime/voice-venv
        if ($LASTEXITCODE) { throw 'Cannot create voice environment' }
    }
    $port = if ($env:VOICE_API_PORT) { [int]$env:VOICE_API_PORT } else { 8420 }
    $base = "http://127.0.0.1:$port"
    function Get-ClassroomVoiceHealth {
        try { Invoke-RestMethod "$base/health" -TimeoutSec 3 -ErrorAction Stop } catch { return $null }
    }
    $health = Get-ClassroomVoiceHealth
    if (!$health) {
        if (!$env:VOICE_PYTHON) {
            & $python -c "import importlib.util as u,sys;sys.exit(int(any(u.find_spec(x) is None for x in ['torch','torchaudio'])))"
            if ($LASTEXITCODE) {
                & $python -m pip install --index-url https://download.pytorch.org/whl/cu128 torch torchaudio
                if ($LASTEXITCODE) { throw 'CUDA PyTorch installation failed. Check network access.' }
            }
            & $python -m pip install -r requirements-voice.txt
            if ($LASTEXITCODE) { throw 'Voice dependency installation failed.' }
        }
        & $python -c "import fastapi,uvicorn,voxcpm,torch,soundfile;print('CUDA:',torch.cuda.is_available())"
        if ($LASTEXITCODE) { throw 'Check voice Python dependencies' }
        if (!$env:HF_ENDPOINT) { $env:HF_ENDPOINT = 'https://huggingface.co' }
        $service = Start-Process -FilePath (Resolve-Path $python).Path -ArgumentList '-u','runtime/voice-package/v1.1/api_example/voice_api.py' -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput 'runtime/voice-v11.log' -RedirectStandardError 'runtime/voice-v11-error.log'
        $until = (Get-Date).AddMinutes(45)
        do {
            Start-Sleep 3
            if ($service.HasExited) { Get-Content runtime/voice-v11-error.log -Tail 20; throw 'Voice service exited' }
            $health = Get-ClassroomVoiceHealth
        } until ($health.ready -or (Get-Date) -gt $until)
    }
    if (!$health.ready -or $health.voice_id -ne 'ref_16k' -or $health.sample_rate -ne 48000) { throw 'Expected v1.1 with 48 kHz ref_16k' }
    $env:VOXCPM2_API_URL = $base
    $env:VOXCPM2_STREAM_URL = $base
    $env:VOXCPM2_PROTOCOL = 'v1.1'
    $options = @()
    if ($Avatar) {
        if (!$env:AVATAR_RENDER_COMMAND) { $env:AVATAR_RENDER_COMMAND = '[".venv/Scripts/python.exe","tools/ty1_render.py"]' }
        $options += '--avatar'
    }
    & $backend -m tools.check_voice_v11 @options
    if ($LASTEXITCODE) { throw 'Live verification failed' }
    & .\start.ps1 -VoiceV11
} finally {
    if ($service -and !$service.HasExited) { $service.Kill() }
    $env:VOXCPM2_API_URL,$env:VOXCPM2_STREAM_URL,$env:VOXCPM2_PROTOCOL,$env:AVATAR_RENDER_COMMAND,$env:HF_ENDPOINT = $prior
    Pop-Location
}
