[Setup]
AppName=VaultGrid PC Agent
AppVersion=3.1.0
AppPublisher=VaultGrid Cloud OS
DefaultDirName={autopf}\VaultGrid
DefaultGroupName=VaultGrid PC Agent
PrivilegesRequired=admin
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
; Automatická oprava Windows WebDAV (BasicAuthLevel = 2 + limit souborů 4 GB)
Root: HKLM; Subkey: "SYSTEM\CurrentControlSet\Services\WebClient\Parameters"; ValueType: dword; ValueName: "BasicAuthLevel"; ValueData: "2"
Root: HKLM; Subkey: "SYSTEM\CurrentControlSet\Services\WebClient\Parameters"; ValueType: dword; ValueName: "FileSizeLimitInBytes"; ValueData: "$ffffffff"
; Auto-Start po zapnutí Windows
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "VaultGridAgent"; ValueData: """{app}\VaultGrid-Agent.exe"" --tray"; Flags: uninsdeletevalue; Tasks: autostart

[Run]
; Automatické spuštění a povolení služby WebClient ve Windows
Filename: "sc.exe"; Parameters: "config WebClient start= auto"; Flags: runhidden waituntilterminated
Filename: "net.exe"; Parameters: "stop WebClient"; Flags: runhidden waituntilterminated
Filename: "net.exe"; Parameters: "start WebClient"; Flags: runhidden waituntilterminated
Filename: "{app}\VaultGrid-Agent.exe"; Description: "Spustit VaultGrid PC Agent ihned"; Flags: nowait postinstall skipifsilent
