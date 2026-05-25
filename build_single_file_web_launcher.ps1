$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -LiteralPath $scriptDir

$outputPath = Join-Path $scriptDir "dist\SCUT_Web_OneClick.ps1"
$stagingRoot = Join-Path $scriptDir ".single_file_build"

if (Test-Path -LiteralPath $stagingRoot) {
    Remove-Item -LiteralPath $stagingRoot -Recurse -Force
}

New-Item -ItemType Directory -Path $stagingRoot | Out-Null
New-Item -ItemType Directory -Path (Join-Path $stagingRoot "templates") | Out-Null
New-Item -ItemType Directory -Path (Join-Path $stagingRoot "static") | Out-Null

Copy-Item -LiteralPath (Join-Path $scriptDir "web_app.py") -Destination (Join-Path $stagingRoot "web_app.py")
Copy-Item -LiteralPath (Join-Path $scriptDir "db_helper.py") -Destination (Join-Path $stagingRoot "db_helper.py")
Copy-Item -LiteralPath (Join-Path $scriptDir "web_requirements.txt") -Destination (Join-Path $stagingRoot "web_requirements.txt")
Copy-Item -Path (Join-Path $scriptDir "templates\*") -Destination (Join-Path $stagingRoot "templates") -Recurse
Copy-Item -Path (Join-Path $scriptDir "static\*") -Destination (Join-Path $stagingRoot "static") -Recurse

$zipPath = Join-Path $scriptDir "dist\scut_web_payload.zip"
if (Test-Path -LiteralPath $zipPath) {
    Remove-Item -LiteralPath $zipPath -Force
}
if (-not (Test-Path -LiteralPath (Split-Path -Parent $zipPath))) {
    New-Item -ItemType Directory -Path (Split-Path -Parent $zipPath) | Out-Null
}

Compress-Archive -Path (Join-Path $stagingRoot "*") -DestinationPath $zipPath -Force

$payloadBase64 = [Convert]::ToBase64String([IO.File]::ReadAllBytes($zipPath))

$launcher = @'
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)

function Find-Python {
    $candidates = @("python", "py")
    foreach ($candidate in $candidates) {
        try {
            & $candidate --version | Out-Null
            return $candidate
        } catch {
        }
    }
    return $null
}

$baseDir = Join-Path $env:LOCALAPPDATA "SCUTAcademicWeb"
$appDir = Join-Path $baseDir "app"
$venvDir = Join-Path $baseDir ".venv"
$zipPath = Join-Path $baseDir "payload.zip"
$requirementsStampPath = Join-Path $baseDir "requirements.sha256"

if (-not (Test-Path -LiteralPath $baseDir)) {
    New-Item -ItemType Directory -Path $baseDir -Force | Out-Null
}

$payload = @"
__PAYLOAD_BASE64__
"@

[IO.File]::WriteAllBytes($zipPath, [Convert]::FromBase64String($payload))

if (Test-Path -LiteralPath $appDir) {
    Remove-Item -LiteralPath $appDir -Recurse -Force
}
New-Item -ItemType Directory -Path $appDir -Force | Out-Null
Expand-Archive -LiteralPath $zipPath -DestinationPath $appDir -Force

$pythonCommand = $null
$venvPython = Join-Path $venvDir "Scripts\python.exe"
if (Test-Path -LiteralPath $venvPython) {
    $pythonCommand = $venvPython
} else {
    $systemPython = Find-Python
    if (-not $systemPython) {
        Write-Host ""
        Write-Host "Python runtime was not found on this computer." -ForegroundColor Red
        Write-Host "Please install Python 3.10 or newer, then run this script again." -ForegroundColor Yellow
        Read-Host "Press Enter to exit"
        exit 1
    }

    Write-Host "Creating local runtime environment..." -ForegroundColor Cyan
    & $systemPython -m venv $venvDir
    $pythonCommand = $venvPython
}

$requirementsPath = Join-Path $appDir "web_requirements.txt"
$requirementsHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $requirementsPath).Hash
$savedRequirementsHash = if (Test-Path -LiteralPath $requirementsStampPath) {
    Get-Content -LiteralPath $requirementsStampPath -Raw
} else {
    ""
}

if (($requirementsHash.Trim()) -ne ($savedRequirementsHash.Trim())) {
    Write-Host "Installing or updating web runtime dependencies..." -ForegroundColor Cyan
    & $pythonCommand -m pip install --upgrade pip
    & $pythonCommand -m pip install -r $requirementsPath
    Set-Content -LiteralPath $requirementsStampPath -Value $requirementsHash -Encoding ascii
}

$hostAddress = if ($env:WEB_HOST) { $env:WEB_HOST } else { "0.0.0.0" }
$portNumber = if ($env:WEB_PORT) { $env:WEB_PORT } else { "5000" }
$openUrl = if ($hostAddress -eq "0.0.0.0") { "http://127.0.0.1:${portNumber}/" } else { "http://${hostAddress}:${portNumber}/" }
$probeHost = if ($hostAddress -eq "0.0.0.0") { "127.0.0.1" } else { $hostAddress }

Write-Host ""
Write-Host "SCUT academic web app is starting..." -ForegroundColor Cyan
Write-Host "Open URL: $openUrl" -ForegroundColor Green
Write-Host "Database settings can be configured inside the web page." -ForegroundColor Yellow
Write-Host ""

Set-Location -LiteralPath $appDir

$null = Start-Job -ArgumentList $probeHost, $portNumber, $openUrl -ScriptBlock {
    param($waitHost, $waitPort, $targetUrl)
    for ($i = 0; $i -lt 120; $i++) {
        try {
            $client = New-Object System.Net.Sockets.TcpClient
            $asyncResult = $client.BeginConnect($waitHost, [int]$waitPort, $null, $null)
            if ($asyncResult.AsyncWaitHandle.WaitOne(500)) {
                $client.EndConnect($asyncResult)
                $client.Close()
                Start-Process $targetUrl | Out-Null
                break
            }
            $client.Close()
        } catch {
        }
        Start-Sleep -Milliseconds 500
    }
} | Out-Null

& $pythonCommand "web_app.py"
'@

$launcher = $launcher.Replace("__PAYLOAD_BASE64__", $payloadBase64)
[IO.File]::WriteAllText($outputPath, $launcher, [System.Text.UTF8Encoding]::new($false))

Remove-Item -LiteralPath $stagingRoot -Recurse -Force
Remove-Item -LiteralPath $zipPath -Force

Write-Host ''
Write-Host 'Single-file launcher generated:' -ForegroundColor Green
Write-Host $outputPath -ForegroundColor Cyan
