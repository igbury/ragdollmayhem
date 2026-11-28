#Requires AutoHotkey v2.0
; One-off: publishes Ragdoll Mayhem from the open Roblox Studio (File > Publish = Alt+P).
; Run by Windows Task Scheduler task "RagdollMayhemPublish" at 17:30 on 2026-11-28; the update's
; content itself opens at 18:00 Polish time in code (src/shared/Release.luau).
; Logs what it did to publish_at_18.log next to this script.

log(msg) {
    FileAppend(FormatTime(, "yyyy-MM-dd HH:mm:ss") " " msg "`n", A_ScriptDir "\publish_at_18.log", "UTF-8")
}

target := "Ragdoll Mayhem - Roblox Studio ahk_exe RobloxStudioBeta.exe"
if !WinExist(target) {
    log("ABORT: no Roblox Studio window titled 'Ragdoll Mayhem - Roblox Studio'")
    ExitApp(1)
}
WinActivate(target)
if !WinWaitActive(target, , 10) {
    log("ABORT: could not bring Studio to the front")
    ExitApp(1)
}
Sleep(500)
Send("!p")
log("sent Alt+P (File > Publish)")
Sleep(8000)
; what Studio shows afterwards, for the 18:05 check
for hwnd in WinGetList("ahk_exe RobloxStudioBeta.exe")
    log("window after publish: '" WinGetTitle(hwnd) "'")
ExitApp(0)
