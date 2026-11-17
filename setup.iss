; setup.iss — Installateur Gestion Magasin PRO (Inno Setup)
; Place ce fichier AU MÊME ENDROIT que dist_final/ (à côté de build.py)
; Puis : clic droit -> Compile, ou F9 dans Inno Setup Compiler
#define MyAppName "Gestion Magasin PRO"
#define MyAppVersion "2.1"
#define MyAppPublisher "Vodiyo Dev"
#define MyAppExeName "login.exe"

[Setup]
AppId={{A1B2C3D4-E5F6-7890-1234-567890ABCDEF}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
; Installation dans %LOCALAPPDATA% et NON dans Program Files :
; -> Windows autorise l'écriture de gestion_benefices.db, session.txt, backups/
; -> plus d'erreur "Permission denied: essai.json" comme la dernière fois
DefaultDirName={localappdata}\{#MyAppName}
DefaultGroupName={#MyAppName}
OutputDir=.
OutputBaseFilename=Setup_Gestion_Magasin_PRO_v2.1
Compression=lzma
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64
DisableProgramGroupPage=yes
PrivilegesRequired=lowest

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Files]
Source: "dist_final\*.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist_final\*.db"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist
Source: "dist_final\*.ico"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist
Source: "dist_final\*.png"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\login.ico"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon; IconFilename: "{app}\login.ico"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
