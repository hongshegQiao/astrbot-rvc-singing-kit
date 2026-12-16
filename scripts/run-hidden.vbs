' run-hidden.vbs - start a .cmd with NO console window and NO taskbar button.
' usage: wscript //B run-hidden.vbs "D:\astrbot-rvc-singing-kit\scripts\start-webui.cmd"
' exit code 0 = launched, 2 = failed (caller can fall back to a minimized window)
Option Explicit
Dim sh, p
If WScript.Arguments.Count < 1 Then WScript.Quit 2
p = WScript.Arguments(0)
Set sh = CreateObject("WScript.Shell")
On Error Resume Next
' 0 = hidden window, False = do not wait for it to finish
sh.Run "cmd /c """ & p & """", 0, False
If Err.Number <> 0 Then WScript.Quit 2
