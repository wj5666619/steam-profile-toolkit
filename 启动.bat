@echo off
chcp 65001 >nul
rem wj5666619 启动器：由 launch.vbs 隐藏窗口拉起 GUI，不弹黑色控制台
rem 优先使用项目内 .venv 虚拟环境（vbs 内已兜底系统 python）
start "" wscript.exe //nologo "%~dp0launch.vbs"
