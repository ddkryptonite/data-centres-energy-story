Option Explicit
Dim shell, fso, folder, runtime, command
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
folder = fso.GetParentFolderName(WScript.ScriptFullName)
runtime = folder & "\.venv\Scripts\pythonw.exe"
If Not fso.FileExists(runtime) Then
 MsgBox "The local Python environment is missing. Ask Codex to recreate .venv from requirements.txt, or run refresh_app.pyw using Python with openpyxl installed.", 48, "Data Engines"
 WScript.Quit 1
End If
command = Chr(34) & runtime & Chr(34) & " " & Chr(34) & folder & "\refresh_app.pyw" & Chr(34)
shell.Run command, 0, False

