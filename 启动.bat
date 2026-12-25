@echo off
chcp 65001 >nul
rem wj5666619 源码启动器：优先使用项目内 .venv 虚拟环境
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [提示] 未找到 .venv 虚拟环境，正在使用系统 python 尝试启动...
    echo 建议先运行 scripts\setup_env.ps1 创建虚拟环境并安装依赖。
    set PY=python
) else (
    set PY=.venv\Scripts\python.exe
)

"%PY%" wj5666619_app.py
if errorlevel 1 pause
