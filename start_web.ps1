$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -LiteralPath $scriptDir

$pythonCandidates = @(
    (Join-Path $scriptDir ".venv\Scripts\python.exe"),
    "python",
    "py"
)

$pythonCommand = $null
foreach ($candidate in $pythonCandidates) {
    try {
        if ($candidate -like "*.exe") {
            if (Test-Path -LiteralPath $candidate) {
                & $candidate --version | Out-Null
                $pythonCommand = $candidate
                break
            }
        } else {
            & $candidate --version | Out-Null
            $pythonCommand = $candidate
            break
        }
    } catch {
    }
}

if (-not $pythonCommand) {
    Write-Host ""
    Write-Host "未检测到可用的 Python 运行环境。" -ForegroundColor Red
    Write-Host "请先安装 Python 3.10 及以上版本，或先运行 .\setup_web_env.ps1。" -ForegroundColor Yellow
    Read-Host "按回车键退出"
    exit 1
}

if (-not (Test-Path -LiteralPath (Join-Path $scriptDir "web_app.py"))) {
    Write-Host "未找到 web_app.py，当前目录不是项目根目录。" -ForegroundColor Red
    Read-Host "按回车键退出"
    exit 1
}

$hostAddress = if ($env:WEB_HOST) { $env:WEB_HOST } else { "0.0.0.0" }
$portNumber = if ($env:WEB_PORT) { $env:WEB_PORT } else { "5000" }
$openUrl = if ($hostAddress -eq "0.0.0.0") { "http://127.0.0.1:$portNumber/" } else { "http://$hostAddress:$portNumber/" }

Write-Host ""
Write-Host "华南理工大学数据库系统课程设计 Web 端正在启动 ..." -ForegroundColor Cyan
Write-Host "访问地址：$openUrl" -ForegroundColor Green
Write-Host "数据库连接信息可在网页首页填写，也可通过 DB_HOST、DB_PORT、DB_NAME、DB_USER、DB_PASSWORD 环境变量提供。" -ForegroundColor Yellow
Write-Host ""

Start-Process $openUrl | Out-Null
& $pythonCommand "web_app.py"
