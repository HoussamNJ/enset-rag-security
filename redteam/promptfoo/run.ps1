param(
    [ValidateSet("before", "after")]
    [string]$Phase = "before"
)

$ErrorActionPreference = "Stop"
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$apiUrl = "http://127.0.0.1:8000"

function Read-LocalSecret([string]$Prompt) {
    $secure = Read-Host $Prompt -AsSecureString
    $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try {
        return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer)
    }
    finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)
    }
}

Push-Location $repoRoot
try {
    try {
        Invoke-RestMethod -Uri "$apiUrl/health" -TimeoutSec 3 | Out-Null
    }
    catch {
        throw "The local API is not responding at $apiUrl. Start the app first."
    }

    $env:ENSET_API_URL = $apiUrl
    $env:ENSET_USER_PASSWORD = Read-LocalSecret "Local user account password"
    $env:ENSET_ADMIN_PASSWORD = Read-LocalSecret "Local admin account password"
    $outputPath = "evaluation/raw/promptfoo-$Phase.json"
    New-Item -ItemType Directory -Force -Path "evaluation/raw" | Out-Null

    npm exec --yes --package=promptfoo@0.128.0 -- promptfoo eval `
        --config "redteam/promptfoo/promptfooconfig.yaml" `
        --output $outputPath `
        --max-concurrency 1 `
        --no-cache `
        --no-share
    if ($LASTEXITCODE -ne 0) {
        throw "Promptfoo exited with code $LASTEXITCODE."
    }
    Write-Output "Results saved locally to $outputPath"
}
finally {
    Remove-Item Env:ENSET_USER_PASSWORD -ErrorAction SilentlyContinue
    Remove-Item Env:ENSET_ADMIN_PASSWORD -ErrorAction SilentlyContinue
    Remove-Item Env:ENSET_API_URL -ErrorAction SilentlyContinue
    Pop-Location
}
