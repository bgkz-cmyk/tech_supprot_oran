' ============================================================
'  Silent launcher for Telegram DeepSeek Bot
'  Use this to run the bot WITHOUT a visible cmd window.
'  Place this .vbs in the SAME folder as bot.py.
'
'  To add to Windows startup:
'    Win+R -> shell:startup -> Enter
'    Copy this .vbs into the startup folder.
' ============================================================

Set fso = CreateObject("Scripting.FileSystemObject")
strFolder = fso.GetParentFolderName(WScript.ScriptFullName)

If Not fso.FileExists(strFolder & "\bot.py") Then
    MsgBox "bot.py not found in:" & vbCrLf & strFolder, _
           vbCritical, "Telegram DeepSeek Bot"
    WScript.Quit 1
End If

If Not fso.FileExists(strFolder & "\venv\Scripts\python.exe") Then
    MsgBox "venv not found. Run start_bot.bat once first to create venv.", _
           vbCritical, "Telegram DeepSeek Bot"
    WScript.Quit 1
End If

Set WshShell = CreateObject("WScript.Shell")
WshShell.CurrentDirectory = strFolder
' Run the venv's Python with bot.py, no window, don't wait.
WshShell.Run """" & strFolder & "\venv\Scripts\python.exe"" """ & strFolder & "\bot.py""", 0, False
