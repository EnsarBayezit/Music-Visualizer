Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")

desktopDir = fso.GetParentFolderName(WScript.ScriptFullName)
baseDir = fso.GetParentFolderName(desktopDir)
pythonw = baseDir & "\.venv\Scripts\pythonw.exe"
script = desktopDir & "\launcher.py"

If Not fso.FileExists(pythonw) Then
    MsgBox "Sanal ortam (.venv) bulunamadi. Lutfen once desktop\setup.bat dosyasini calistirin.", vbCritical, "Music Visualizer"
    WScript.Quit 1
End If

shell.CurrentDirectory = baseDir
shell.Run """" & pythonw & """ """ & script & """", 0, False
