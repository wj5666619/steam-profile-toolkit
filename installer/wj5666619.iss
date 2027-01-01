; wj5666619 安装包脚本（Inno Setup 6）
; 编译：ISCC.exe installer\wj5666619.iss
; 产物：dist\SteamCanvas-<版本>-setup.exe（作者版 SteamCanvas-author）
;
; 三条关键决策：
;
; 1. PrivilegesRequired=lowest —— 安装全程不需要管理员权限。
;    默认目录放 {localappdata}\Programs，用户可自行改到任意「有写权限」的位置
;    （D 盘等）。为什么不装 Program Files：那里只有管理员能写，程序每次
;    自更新都会弹一次 UAC。本项目没有代码签名证书，那个弹窗的样式和
;    杀软警告极像，会让一部分用户以为中招而放弃。
;
; 2. data/ 全外置，与 exe 同级。自动更新只替换 exe，不碰这里的资源与配置。
;    卸载时不删整个 data/（里面可能有用户自己抓的背景图）。
;
; 3. 排除 settings.json / update.json / version.example.json：
;    settings.json 是开发机配置，照搬会把作者的本地设置发给用户；
;    update.json 首次启动由 updater.manifest 按默认地址自动生成；
;    version.example.json 是给开发者看的字段说明，用户不需要。

#ifdef AuthorEdition
  #define MyAppName "SteamCanvas 作者版"
  #define MyAppExeName "SteamCanvas-author.exe"
  #define PackageName "SteamCanvas-author"
#else
  #define MyAppName "SteamCanvas"
  #define MyAppExeName "SteamCanvas.exe"
  #define PackageName "SteamCanvas"
#endif
#ifndef BinaryDir
  #define BinaryDir "..\dist"
#endif
#ifndef MyAppVersion
  #define MyAppVersion "2.0"
#endif
#ifndef MyAppVersionTuple
  #define MyAppVersionTuple "2.0.0.0"
#endif
#define MyAppPublisher "SteamCanvas"

[Setup]
#ifdef AuthorEdition
AppId={{715F7F20-6684-4DF1-A84B-F290922717B4}
#else
AppId={{8E4B2A91-5C7D-4F3E-9A61-2D8F7C5B1E40}
#endif
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
DisableDirPage=no
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename={#PackageName}-{#MyAppVersion}-setup
SetupIconFile=..\data\resource\app.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ShowLanguageDialog=no
ArchitecturesAllowed=x64compatible
VersionInfoVersion={#MyAppVersionTuple}
VersionInfoCompany={#MyAppPublisher}
VersionInfoDescription={#MyAppName} 安装程序
VersionInfoProductName={#MyAppName}
VersionInfoProductVersion={#MyAppVersion}

[Languages]
Name: "chinesesimp"; MessagesFile: "ChineseSimplified.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "{#BinaryDir}\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\data\bin\ffmpeg.exe"; DestDir: "{app}\data\bin"; Flags: ignoreversion
Source: "..\data\bin\gifsicle.exe"; DestDir: "{app}\data\bin"; Flags: ignoreversion
Source: "..\data\resource\*"; DestDir: "{app}\data\resource"; Flags: ignoreversion recursesubdirs; Excludes: "workshop-skin.js,extension\wj5666619-manager\*,drivers\*,*.log,*.tmp,*.bak,Thumbs.db"
Source: "..\data\template\text template.json"; DestDir: "{app}\data\template"; Flags: ignoreversion
Source: "..\data\template\Neko_tpl\*.neko"; DestDir: "{app}\data\template\Neko_tpl"; Flags: ignoreversion
; 许可声明：MIT 主体 + 第三方组件（PySide6 的 LGPL、ffmpeg、Inno 中文语言文件）。
; 开源分发时这份清单要随二进制一起到用户手上，不能只放在仓库里。
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\licenses\*"; DestDir: "{app}\licenses"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\卸载 {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}\data\update"
