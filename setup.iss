#define MyAppName "Gestion Magasin PRO"
#define MyAppVersion "2.0.0"
#define MyAppPublisher "Gestion PRO ULTRA"
#define MyAppExeName "login.exe"

[Setup]
AppId={{8A5B1F2C-3E4D-4F6A-B7C8-9D0E1F2A3B4C}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={pf}\{#MyAppName}
DefaultGroupName={#MyAppName}
OutputDir=.
OutputBaseFilename=GestionMagasin_PRO
Compression=lzma
SolidCompression=yes
WizardStyle=modern
SetupIconFile=login.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
PrivilegesRequired=admin
CloseApplications=yes
DisableProgramGroupPage=yes

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; Flags: unchecked

[Files]
Source: "dist_final\main\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "dist_final\*.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist_final\*.db"; DestDir: "{app}"; Flags: onlyifdoesntexist skipifsourcedoesntexist; Permissions: everyone-modify
Source: "dist_final\*.ico"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist
Source: "dist_final\*.png"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist

[Dirs]
Name: "{localappdata}\GestionMagasin"; Permissions: everyone-modify
Name: "{app}\rapports"; Permissions: everyone-modify
Name: "{app}\backups"; Permissions: everyone-modify

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\login.ico"; WorkingDir: "{app}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{commondesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon; IconFilename: "{app}\login.ico"; WorkingDir: "{app}"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Lancer {#MyAppName}"; Flags: nowait postinstall skipifsilent

[Code]
procedure CurStepChanged(CurStep: TSetupStep);
var
  DataDir: string;
begin
  if CurStep = ssPostInstall then
  begin
    DataDir := ExpandConstant('{localappdata}\GestionMagasin');
    if not DirExists(DataDir) then CreateDir(DataDir);
    if FileExists(ExpandConstant('{app}\gestion_benefices.db')) then
      if not FileExists(DataDir + '\gestion_benefices.db') then
        FileCopy(ExpandConstant('{app}\gestion_benefices.db'), DataDir + '\gestion_benefices.db', False);
  end;
end;