; NSIS Installer Hooks for spc-monitor
; See: https://v2.tauri.app/distribute/windows-installer/#extending-the-installer
; 用户配置/数据保护：安装前备份，安装后恢复，避免覆盖工厂现场配置与采集数据。

!macro NSIS_HOOK_PREINSTALL
  ; Kill ft1-backend.exe if still running from a previous installation.
  ; This prevents "Error opening file for writing" when upgrading.
  DetailPrint "检查后端服务 ft1-backend.exe..."
  nsExec::ExecToStack 'taskkill /F /IM ft1-backend.exe'
  Pop $0
  Pop $1
  ${If} $0 == 0
    DetailPrint "已停止后端服务 ft1-backend.exe"
    ; Wait for the process to fully exit and release file locks
    Sleep 2000
  ${EndIf}

  ; Also kill any orphan uvicorn/python processes on port 18080
  DetailPrint "检查端口 18080..."
  nsExec::ExecToStack 'cmd /c "for /f "tokens=5" %a in (''netstat -ano ^| findstr :18080 ^| findstr LISTENING'') do taskkill /F /PID %a"'
  Pop $0
  Pop $1
  ${If} $0 == 0
    DetailPrint "已释放端口 18080"
    Sleep 500
  ${EndIf}

  ; ---- 备份用户配置与采集数据（安装后恢复）----
  DetailPrint "备份用户配置与数据..."
  ; 先清空旧备份，中断重试时避免残留备份混入/覆盖
  RMDir /r "$TEMP\ft1-monitor-userdata"
  CreateDirectory "$TEMP\ft1-monitor-userdata\conf"
  CreateDirectory "$TEMP\ft1-monitor-userdata\data"
  ; conf 下用户可写配置
  nsExec::ExecToStack 'cmd /c if exist "$INSTDIR\ft1-backend\conf\*.json" copy /Y "$INSTDIR\ft1-backend\conf\*.json" "$TEMP\ft1-monitor-userdata\conf\" >nul'
  Pop $0
  Pop $1
  ; 采集库与日志
  nsExec::ExecToStack 'cmd /c if exist "$INSTDIR\ft1-backend\data\monitor.db" copy /Y "$INSTDIR\ft1-backend\data\monitor.db" "$TEMP\ft1-monitor-userdata\data\" >nul'
  Pop $0
  Pop $1
  nsExec::ExecToStack 'cmd /c if exist "$INSTDIR\ft1-backend\data\monitor.db-wal" copy /Y "$INSTDIR\ft1-backend\data\monitor.db-wal" "$TEMP\ft1-monitor-userdata\data\" >nul'
  Pop $0
  Pop $1
  nsExec::ExecToStack 'cmd /c if exist "$INSTDIR\ft1-backend\data\monitor.db-shm" copy /Y "$INSTDIR\ft1-backend\data\monitor.db-shm" "$TEMP\ft1-monitor-userdata\data\" >nul'
  Pop $0
  Pop $1
  DetailPrint "用户数据备份完成"
!macroend

!macro NSIS_HOOK_POSTINSTALL
  ; ---- 恢复用户配置与采集数据 ----
  DetailPrint "恢复用户配置与数据..."
  StrCpy $R0 0
  nsExec::ExecToStack 'cmd /c if exist "$TEMP\ft1-monitor-userdata\conf\*.json" copy /Y "$TEMP\ft1-monitor-userdata\conf\*.json" "$INSTDIR\ft1-backend\conf\" >nul'
  Pop $0
  Pop $1
  ${If} $0 <> 0
    StrCpy $R0 1
  ${EndIf}
  nsExec::ExecToStack 'cmd /c if exist "$TEMP\ft1-monitor-userdata\data\monitor.db" copy /Y "$TEMP\ft1-monitor-userdata\data\monitor.db" "$INSTDIR\ft1-backend\data\" >nul'
  Pop $0
  Pop $1
  ${If} $0 <> 0
    StrCpy $R0 1
  ${EndIf}
  nsExec::ExecToStack 'cmd /c if exist "$TEMP\ft1-monitor-userdata\data\monitor.db-wal" copy /Y "$TEMP\ft1-monitor-userdata\data\monitor.db-wal" "$INSTDIR\ft1-backend\data\" >nul'
  Pop $0
  Pop $1
  ${If} $0 <> 0
    StrCpy $R0 1
  ${EndIf}
  nsExec::ExecToStack 'cmd /c if exist "$TEMP\ft1-monitor-userdata\data\monitor.db-shm" copy /Y "$TEMP\ft1-monitor-userdata\data\monitor.db-shm" "$INSTDIR\ft1-backend\data\" >nul'
  Pop $0
  Pop $1
  ${If} $0 <> 0
    StrCpy $R0 1
  ${EndIf}
  ; 同步到持久化用户目录：目标已存在即为权威，仅补缺失文件
  nsExec::ExecToStack 'cmd /c mkdir "%LOCALAPPDATA%\ft1-monitor\conf" 2>nul & for %f in ("$INSTDIR\ft1-backend\conf\*.json") do @if not exist "%LOCALAPPDATA%\ft1-monitor\conf\%~nxf" copy /Y "%~f" "%LOCALAPPDATA%\ft1-monitor\conf\" >nul'
  Pop $0
  Pop $1
  ${If} $R0 <> 0
    DetailPrint "警告：部分用户数据恢复失败，备份保留在 $TEMP\ft1-monitor-userdata"
  ${Else}
    DetailPrint "用户数据恢复完成"
    RMDir /r "$TEMP\ft1-monitor-userdata"
  ${EndIf}
!macroend

!macro NSIS_HOOK_PREUNINSTALL
  ; 卸载会移除安装目录，先备份采集库到持久化用户目录
  DetailPrint "备份采集数据到用户目录..."
  nsExec::ExecToStack 'cmd /c mkdir "%LOCALAPPDATA%\ft1-monitor\data" 2>nul'
  Pop $0
  Pop $1
  nsExec::ExecToStack 'cmd /c if exist "$INSTDIR\ft1-backend\data\monitor.db" copy /Y "$INSTDIR\ft1-backend\data\monitor.db" "%LOCALAPPDATA%\ft1-monitor\data\" >nul'
  Pop $0
  Pop $1
  nsExec::ExecToStack 'cmd /c if exist "$INSTDIR\ft1-backend\data\monitor.db-wal" copy /Y "$INSTDIR\ft1-backend\data\monitor.db-wal" "%LOCALAPPDATA%\ft1-monitor\data\" >nul'
  Pop $0
  Pop $1
  nsExec::ExecToStack 'cmd /c if exist "$INSTDIR\ft1-backend\data\monitor.db-shm" copy /Y "$INSTDIR\ft1-backend\data\monitor.db-shm" "%LOCALAPPDATA%\ft1-monitor\data\" >nul'
  Pop $0
  Pop $1
  nsExec::ExecToStack 'cmd /c if exist "$INSTDIR\ft1-backend\data\monitor.db-journal" copy /Y "$INSTDIR\ft1-backend\data\monitor.db-journal" "%LOCALAPPDATA%\ft1-monitor\data\" >nul'
  Pop $0
  Pop $1
  DetailPrint "采集数据已备份到用户数据目录 ft1-monitor\data"
!macroend
