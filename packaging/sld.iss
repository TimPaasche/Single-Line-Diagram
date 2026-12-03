; Inno-Setup-Skript für sld (Windows-Installer)
;
; Bauen (nach "pyinstaller packaging/sld.spec" aus dem Repository-Wurzelverzeichnis):
;   iscc /DAppVersion=1.2.3 packaging\sld.iss
; Ergebnis: dist\sld-<version>-setup.exe
;
; Installierte Struktur im gewählten Verzeichnis:
;   sld.exe                  Doppelklick: alle Configs -> Outputs (PDF)
;   Configs\                 eigene Konfigurationen (.yaml/.yml/.json/.toml)
;   Configs\sld.schema.json  JSON-Schema für Editor-Autovervollständigung
;   Configs\Beispiele\       Beispielkonfigurationen
;   Outputs\                 erzeugte Pläne
;
; Installiert wird ohne Administratorrechte in den Benutzerbereich, damit
; sld.exe in Configs/Outputs schreiben darf. Bei der Deinstallation bleiben
; eigene Konfigurationen und erzeugte Pläne erhalten.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

#define AppName "SLD Single-Line-Diagram"
#define AppExe "sld.exe"

[Setup]
AppId={{6A0C3E52-7E5B-4C59-9E3B-5D1F2B7C9A41}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=Tim Paasche
AppPublisherURL=https://github.com/TimPaasche/Single-Line-Diagram
DefaultDirName={userdocs}\Single-Line-Diagram
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
DirExistsWarning=no
LicenseFile=..\LICENSE
OutputDir=..\dist
OutputBaseFilename=sld-{#AppVersion}-setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ChangesEnvironment=yes
UninstallDisplayIcon={app}\{#AppExe}
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "german"; MessagesFile: "compiler:Languages\German.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "addtopath"; Description: "sld zur PATH-Variable hinzufügen (Aufruf 'sld' in jeder Konsole)"; Flags: unchecked
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Dirs]
Name: "{app}\Configs"; Flags: uninsneveruninstall
Name: "{app}\Outputs"; Flags: uninsneveruninstall

[Files]
Source: "..\dist\{#AppExe}"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\sld.schema.json"; DestDir: "{app}\Configs"; Flags: ignoreversion
Source: "..\examples\*"; DestDir: "{app}\Configs\Beispiele"; Flags: onlyifdoesntexist uninsneveruninstall
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion

[Icons]
Name: "{group}\Alle Configs rendern"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"
Name: "{group}\Konsole im Programmordner"; Filename: "{cmd}"; Parameters: "/k ""{app}\{#AppExe}"" --help"; WorkingDir: "{app}"
Name: "{group}\Configs-Ordner"; Filename: "{app}\Configs"
Name: "{group}\Outputs-Ordner"; Filename: "{app}\Outputs"
Name: "{group}\{cm:UninstallProgram,{#AppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\SLD rendern"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\Configs"; Description: "Configs-Ordner öffnen"; Flags: postinstall shellexec skipifsilent nowait

[Code]
const
  EnvKeyUser = 'Environment';
  EnvKeySystem = 'SYSTEM\CurrentControlSet\Control\Session Manager\Environment';

function EnvRoot: Integer;
begin
  if IsAdminInstallMode then Result := HKEY_LOCAL_MACHINE else Result := HKEY_CURRENT_USER;
end;

function EnvKey: String;
begin
  if IsAdminInstallMode then Result := EnvKeySystem else Result := EnvKeyUser;
end;

function PathContains(const Paths, Dir: String): Boolean;
begin
  Result := Pos(';' + Uppercase(Dir) + ';', ';' + Uppercase(Paths) + ';') > 0;
end;

procedure AddToPath(const Dir: String);
var
  Paths: String;
begin
  if not RegQueryStringValue(EnvRoot, EnvKey, 'Path', Paths) then Paths := '';
  if PathContains(Paths, Dir) then exit;
  if (Paths <> '') and (Copy(Paths, Length(Paths), 1) <> ';') then Paths := Paths + ';';
  RegWriteExpandStringValue(EnvRoot, EnvKey, 'Path', Paths + Dir);
end;

procedure RemoveFromPath(const Dir: String);
var
  Paths: String;
  P: Integer;
begin
  if not RegQueryStringValue(EnvRoot, EnvKey, 'Path', Paths) then exit;
  Paths := ';' + Paths + ';';
  P := Pos(';' + Uppercase(Dir) + ';', Uppercase(Paths));
  if P = 0 then exit;
  Delete(Paths, P, Length(Dir) + 1);
  Paths := Copy(Paths, 2, Length(Paths) - 2);
  RegWriteExpandStringValue(EnvRoot, EnvKey, 'Path', Paths);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if (CurStep = ssPostInstall) and WizardIsTaskSelected('addtopath') then
    AddToPath(ExpandConstant('{app}'));
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
    RemoveFromPath(ExpandConstant('{app}'));
end;
