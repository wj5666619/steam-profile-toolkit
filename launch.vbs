' Hidden launcher: starts the GUI without a black console window.
' Double-click this file (or the shortcut) to open the app directly.
Option Explicit

Dim fso, sh, root, py, cmd
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")

root = fso.GetParentFolderName(WScript.ScriptFullName)
py = root & "\.venv\Scripts\python.exe"
If Not fso.FileExists(py) Then py = "python"

sh.CurrentDirectory = root
cmd = """" & py & """ """ & root & "\wj5666619_app.py"""
' 0 = hidden window, False = do not wait for the GUI to exit.
sh.Run cmd, 0, False
