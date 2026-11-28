
#define AppName "Clinic Reception"
#define AppVersion "1.0.1"
#define AppPublisher "Clinic Reception"
#define AppExeName "ClinicReception.exe"

[Setup]
AppId={{E2A2D2E5-FA5A-4E32-A584-69A4CF8F0A8C}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={autopf}\ClinicReception
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
OutputDir=..\dist\installer
OutputBaseFilename=ClinicReception-Setup
Compression=lzma
SolidCompression=yes
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\{#AppExeName}

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Additional shortcuts:"

[Files]
Source: "..\dist\ClinicReception\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Dirs]
; Preserve clinic data and backups after uninstall.
Name: "{commonappdata}\ClinicReception"; Flags: uninsneveruninstall
Name: "{commonappdata}\ClinicReception\data"; Flags: uninsneveruninstall
Name: "{commonappdata}\ClinicReception\backup"; Flags: uninsneveruninstall
Name: "{commonappdata}\ClinicReception\logs"; Flags: uninsneveruninstall

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExeName}"; IconFilename: "{app}\_internal\app.ico"; IconIndex: 0
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; IconFilename: "{app}\_internal\app.ico"; IconIndex: 0; Tasks: desktopicon

[Code]
procedure RemoveOldBackupTask;
var
  ResultCode: Integer;
begin
  Exec(
    ExpandConstant('{sys}\schtasks.exe'),
    '/Delete /F /TN "ClinicReception Daily Backup"',
    '',
    SW_HIDE,
    ewWaitUntilTerminated,
    ResultCode
  );
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
    RemoveOldBackupTask;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then
    RemoveOldBackupTask;
end;
