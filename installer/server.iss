#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif

[Setup]
AppId={{D0201100-7F4A-4A58-9C51-5A8D11E88881}
AppName=Dozorniy Server
AppVersion={#AppVersion}
AppPublisher=Dozorniy
DefaultDirName={autopf}\DozorniyServer
DefaultGroupName=Dozorniy
PrivilegesRequired=admin
OutputDir=..\dist_installers
OutputBaseFilename=DozorniyServer-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\src\main_app\dist\DozorniyServer\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; Не перезаписываем существующий .env при обновлении, чтобы сохранить ROOM кабинета
Source: "server.env.example"; DestDir: "{app}"; DestName: ".env"; Flags: onlyifdoesntexist

[Icons]
Name: "{commonprograms}\Dozorniy\Dozorniy Server"; Filename: "{app}\DozorniyServer.exe"
Name: "{commondesktop}\Dozorniy Server"; Filename: "{app}\DozorniyServer.exe"; Tasks: desktopicon

[Run]
; Открываем входящие порты TCP 8888 (WebSocket) и UDP 8889 (Discovery) для всех профилей сети
Filename: "{cmd}"; Parameters: "/C netsh advfirewall firewall delete rule name=""Dozorniy Server WS"" & netsh advfirewall firewall add rule name=""Dozorniy Server WS"" dir=in action=allow protocol=TCP localport=8888 profile=any"; Flags: runhidden
Filename: "{cmd}"; Parameters: "/C netsh advfirewall firewall delete rule name=""Dozorniy Server Discovery"" & netsh advfirewall firewall add rule name=""Dozorniy Server Discovery"" dir=in action=allow protocol=UDP localport=8889 profile=any"; Flags: runhidden
Filename: "{app}\DozorniyServer.exe"; Description: "{cm:LaunchProgram,Dozorniy Server}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{cmd}"; Parameters: "/C taskkill /F /IM DozorniyServer.exe"; Flags: runhidden; RunOnceId: "KillDozorniyServer"
Filename: "{cmd}"; Parameters: "/C netsh advfirewall firewall delete rule name=""Dozorniy Server WS"""; Flags: runhidden; RunOnceId: "DelDozorniyWSRule"
Filename: "{cmd}"; Parameters: "/C netsh advfirewall firewall delete rule name=""Dozorniy Server Discovery"""; Flags: runhidden; RunOnceId: "DelDozorniyUdpRule"
