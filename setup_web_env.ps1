$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -LiteralPath $scriptDir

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

$pythonCommand = Find-Python
if (-not $pythonCommand) {
    Write-Host ""
    Write-Host "未检测到 Python，请先安装 Python 3.10 及以上版本。" -ForegroundColor Red
    Read-Host "按回车键退出"
    exit 1
}

$venvPython = Join-Path $scriptDir ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $venvPython)) {
    Write-Host "正在创建本地虚拟环境 .venv ..." -ForegroundColor Cyan
    & $pythonCommand -m venv .venv
}

Write-Host "正在安装 Web 端依赖 ..." -ForegroundColor Cyan
& $venvPython -m pip install --upgrade pip
& $venvPython -m pip install -r web_requirements.txt

Write-Host ""
Write-Host "环境初始化完成。" -ForegroundColor Green
Write-Host "后续可运行 .\start_web.ps1 启动 Web 端。" -ForegroundColor Green
Read-Host "按回车键结束"
