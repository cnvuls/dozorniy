#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif

[Setup]
AppId={{D0201100-7F4A-4A58-9C51-5A8D11E88882}
AppName=Dozorniy Agent
AppVersion={#AppVersion}
AppPublisher=Dozorniy
DefaultDirName={autopf}\DozorniyAgent
DefaultGroupName=Dozorniy
PrivilegesRequired=admin
OutputDir=..\dist_installers
OutputBaseFilename=DozorniyAgent-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"

[Files]
Source: "..\src\user_app\dist\DozorniyAgent\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "update_agent.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "check_update.ps1"; DestDir: "{app}"; Flags: ignoreversion
; Перезаписывается при каждом обновлении, чтобы апдейтер знал точную установленную версию
Source: "version.txt"; DestDir: "{app}"; Flags: ignoreversion
; Не перезаписываем существующий .env при обновлении, чтобы сохранить AGENT_NAME и ROOM
Source: "agent.env.example"; DestDir: "{app}"; DestName: ".env"; Flags: onlyifdoesntexist

[Run]
; Запуск при входе любого пользователя в живой сессии (Session 1+), чтобы работал mss
Filename: "{sys}\schtasks.exe"; Parameters: "/Create /TN ""DozorniyAgent"" /TR ""\""{app}\DozorniyAgent.exe\"""" /SC ONLOGON /RL LIMITED /F"; Flags: runhidden
; Автообновление при старте ПК от имени SYSTEM (до входа учеников)
Filename: "{sys}\schtasks.exe"; Parameters: "/Create /TN ""DozorniyAgentUpdater"" /TR ""powershell.exe -NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File \""{app}\check_update.ps1\"""" /SC ONSTART /RU SYSTEM /RL HIGHEST /F"; Flags: runhidden

[UninstallRun]
Filename: "{cmd}"; Parameters: "/C taskkill /F /IM DozorniyAgent.exe"; Flags: runhidden; RunOnceId: "KillDozorniyAgent"
Filename: "{sys}\schtasks.exe"; Parameters: "/Delete /TN ""DozorniyAgent"" /F"; Flags: runhidden; RunOnceId: "DelDozorniyAgentTask"
Filename: "{sys}\schtasks.exe"; Parameters: "/Delete /TN ""DozorniyAgentUpdater"" /F"; Flags: runhidden; RunOnceId: "DelDozorniyAgentUpdaterTask"
