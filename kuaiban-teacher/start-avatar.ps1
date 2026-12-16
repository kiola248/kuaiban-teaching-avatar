Push-Location $PSScriptRoot
try {
    & .\.venv\Scripts\python.exe -m tools.local_classroom
} finally { Pop-Location }
