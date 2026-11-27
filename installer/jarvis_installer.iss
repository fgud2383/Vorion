; JARVIS Windows Kurulum Sihirbazi (V2)
;
; Bu dosyayi Inno Setup Compiler ile derleyin (installer\build_installer.bat
; bunu otomatik yapar). Cikti: installer\output\JARVIS_Setup.exe
; Bu TEK dosyayi baska bir Windows bilgisayara kopyalayip cift tikladiginda
; JARVIS kurulur, fontlar kurulur, Baslat menusune ve masaustune kisayol
; eklenir.

#define MyAppName "JARVIS"
#define MyAppVersion "2.0"
#define MyAppPublisher "Efe Gudur"
#define MyAppExeName "JARVIS.exe"

[Setup]
AppId={{7A2F1C4E-9D3B-4E2A-8C1F-3B6D2E9A7F41}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=output
OutputBaseFilename=JARVIS_Setup
Compression=lzma2
SolidCompression=yes
SetupIconFile=..\Icon\jarvis.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
WizardStyle=modern
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "autostart"; Description: "Windows acilisinda JARVIS'i otomatik baslat"; GroupDescription: "Ek secenekler:"; Flags: unchecked

[Files]
Source: "..\dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\Fonts\Grift-Regular.ttf"; DestDir: "{fonts}"; FontInstall: "Grift"; Flags: onlyifdoesntexist uninsneveruninstall
Source: "..\Fonts\Grift-Bold.ttf"; DestDir: "{fonts}"; FontInstall: "Grift Bold"; Flags: onlyifdoesntexist uninsneveruninstall
Source: "..\Fonts\Grift-ExtraBold.ttf"; DestDir: "{fonts}"; FontInstall: "Grift ExtraBold"; Flags: onlyifdoesntexist uninsneveruninstall

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon
Name: "{userstartup}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: autostart

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent

; Uygulamayi kaldirirken kullanicinin hafizasi/sifreli kayitlari SILINMEZ
; (bunlar %LOCALAPPDATA%\JARVIS klasorunde kalir, boylece yeniden kurulumda
; kaybolmazlar). Kullanici isterse bu klasoru elle silebilir.
