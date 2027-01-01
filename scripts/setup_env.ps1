# wj5666619：一键创建虚拟环境并安装运行依赖
# 用法：在项目根目录执行  powershell -ExecutionPolicy Bypass -File scripts\setup_env.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$venv = Join-Path $root ".venv"
if (-not (Test-Path (Join-Path $venv "Scripts\python.exe"))) {
    Write-Host "[1/2] 创建虚拟环境 .venv ..."
    python -m venv $venv
} else {
    Write-Host "[1/2] 虚拟环境已存在，跳过创建。"
}

$py = Join-Path $venv "Scripts\python.exe"
Write-Host "[2/2] 安装运行依赖 ..."
& $py -m pip install --upgrade pip
& $py -m pip install -r (Join-Path $root "requirements.txt")

Write-Host "完成。可双击「启动.bat」或运行："
Write-Host "  .venv\Scripts\python.exe wj5666619_app.py"
