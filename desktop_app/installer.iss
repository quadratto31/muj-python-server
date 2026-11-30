[Setup]
AppName=VaultGrid PC Agent
AppVersion=2.1.0
AppPublisher=VaultGrid Cloud OS
DefaultDirName={localappdata}\VaultGrid
DefaultGroupName=VaultGrid PC Agent
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=VaultGrid-Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes

[Languages]
Name: "czech"; MessagesFile: "compiler:Languages\Czech.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Vytvořit zástupce na Ploše"; GroupDescription: "Další možnosti:"
Name: "autostart"; Description: "Spouštět automaticky po startu Windows"; GroupDescription: "Další možnosti:"

[Files]
Source: "..\dist\VaultGrid-Agent.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\VaultGrid PC Agent"; Filename: "{app}\VaultGrid-Agent.exe"
Name: "{group}\Odinstalovat VaultGrid PC Agent"; Filename: "{uninstallexe}"
Name: "{autodesktop}\VaultGrid PC Agent"; Filename: "{app}\VaultGrid-Agent.exe"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "VaultGridAgent"; ValueData: """{app}\VaultGrid-Agent.exe"" --tray"; Flags: uninsdeletevalue; Tasks: autostart

[Run]
Filename: "{app}\VaultGrid-Agent.exe"; Description: "Spustit VaultGrid PC Agent ihned"; Flags: nowait postinstall skipifsilent
