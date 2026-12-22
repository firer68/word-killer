; 专注单词 安装包脚本（Inno Setup 6）
; 编译：ISCC.exe installer\FocusWord.iss
; 安装到当前用户目录，无需管理员权限；进度数据库保存在安装目录 data 下。

#define MyAppName "专注单词"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "软件工程课程设计"
#define MyAppExeName "FocusWord.exe"

[Setup]
AppId={{B7E3C2A1-5F4D-4A9B-9C7E-2D6F8A0B1C34}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\FocusWord
DefaultGroupName={#MyAppName}
DisableDirPage=no
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=FocusWord_Setup_{#MyAppVersion}
SetupIconFile=..\assets\app.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "chinesesimp"; MessagesFile: "ChineseSimplified.isl"

[Tasks]
Name: "desktopicon"; Description: "创建桌面快捷方式"; GroupDescription: "附加任务："

[Files]
Source: "..\dist\FocusWord\*"; DestDir: "{app}"; Excludes: "data\*.db"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion isreadme
Source: "..\docs\软件工程设计报告.docx"; DestDir: "{app}\docs"; Flags: ignoreversion
Source: "..\docs\uml\*"; DestDir: "{app}\docs\uml"; Flags: ignoreversion recursesubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\卸载 {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "立即运行 {#MyAppName}"; Flags: nowait postinstall skipifsilent

[Code]
{ 安装目录需要可写：程序会把进度数据库保存在安装目录的 data 子目录下。 }
function CanWriteToDir(const Dir: string): Boolean;
var
  TempFile: string;
  Stream: TFileStream;
begin
  Result := False;
  TempFile := AddBackslash(Dir) + '.focusword_write_test.tmp';
  try
    Stream := TFileStream.Create(TempFile, fmCreate);
    Stream.Free();
    Result := True;
  except
    Result := False;
  end;
  if Result then
    DeleteFile(TempFile);
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if CurPageID = wpSelectDir then
  begin
    if not DirExists(WizardDirValue) then
      ForceDirectories(WizardDirValue);
    if not CanWriteToDir(WizardDirValue) then
    begin
      MsgBox('当前目录没有写入权限，程序无法保存学习进度。' + #13#10 +
             '请选择其他目录，或使用默认的用户目录。', mbError, MB_OK);
      Result := False;
    end;
  end;
end;
