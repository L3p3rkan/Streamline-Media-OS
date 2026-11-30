$ErrorActionPreference = "Stop"

$SourceRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$InstallRoot = Join-Path $env:LOCALAPPDATA "Programs\Streamline"
$StartupFolder = [Environment]::GetFolderPath("Startup")
$StartMenuFolder = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs"
$DesktopFolder = [Environment]::GetFolderPath("Desktop")
$LaunchPath = Join-Path $InstallRoot "python\pythonw.exe"
$ScriptPath = Join-Path $InstallRoot "streamline-kiosk.py"
$TemporarySource = $null
$RequiredRelativePaths = @(
    "python\pythonw.exe",
    "streamline-kiosk.py",
    "lib\streamline_remote.py",
    "browser-extension\manifest.json",
    "browser-extension\home-control.js",
    "browser-extension\home-control.css",
    "web\index.html"
)

if ($RequiredRelativePaths | Where-Object { -not (Test-Path -LiteralPath (Join-Path $SourceRoot $_) -PathType Leaf) }) {
    $Bundle = Get-ChildItem -LiteralPath $SourceRoot -Filter "StreamMedia-Windows-Setup-*-x64.zip" -File |
        Sort-Object LastWriteTime -Descending |
        Select-Object -First 1
    if (-not $Bundle) {
        $Bundle = Get-ChildItem -LiteralPath $SourceRoot -Filter "Streamline-Windows-Setup-*-x64.zip" -File |
            Sort-Object LastWriteTime -Descending |
            Select-Object -First 1
    }
    if (-not $Bundle) {
        throw "Extract the StreamMedia setup ZIP beside this script, or run the script from its extracted folder."
    }
    $TemporarySource = Join-Path $env:TEMP ("StreamMedia-Setup-" + [guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory -Path $TemporarySource -Force | Out-Null
    Expand-Archive -LiteralPath $Bundle.FullName -DestinationPath $TemporarySource -Force
    $SourceRoot = $TemporarySource
}

foreach ($RelativePath in $RequiredRelativePaths) {
    $RequiredPath = Join-Path $SourceRoot $RelativePath
    if (-not (Test-Path -LiteralPath $RequiredPath -PathType Leaf)) {
        throw "The setup files are incomplete. Missing: $RequiredPath"
    }
}

New-Item -ItemType Directory -Path $InstallRoot -Force | Out-Null
New-Item -ItemType Directory -Path $StartMenuFolder -Force | Out-Null

try {
    $RunningHelpers = Get-CimInstance Win32_Process -Filter "Name = 'pythonw.exe'" |
        Where-Object { $_.ExecutablePath -eq $LaunchPath -and $_.CommandLine -match [regex]::Escape($ScriptPath) }
    foreach ($Process in $RunningHelpers) {
        Stop-Process -Id $Process.ProcessId -Force -ErrorAction SilentlyContinue
    }

    $BrowserProfile = Join-Path $env:LOCALAPPDATA "Streamline\browser-profile"
    $RunningBrowsers = Get-CimInstance Win32_Process -Filter "Name = 'msedge.exe'" |
        Where-Object { $_.CommandLine -like "*$BrowserProfile*" }
    foreach ($Process in $RunningBrowsers) {
        Stop-Process -Id $Process.ProcessId -Force -ErrorAction SilentlyContinue
    }
    Start-Sleep -Seconds 1
} catch {
    Write-Warning "Could not close every existing StreamMedia window. Close it manually before retrying the update."
}

Copy-Item -Path (Join-Path $SourceRoot "*") -Destination $InstallRoot -Recurse -Force
if ($TemporarySource) {
    Remove-Item -LiteralPath $TemporarySource -Recurse -Force
}

$Shell = New-Object -ComObject WScript.Shell
foreach ($StartupShortcut in @(
    (Join-Path $StartupFolder "Streamline.lnk"),
    (Join-Path $StartupFolder "StreamMedia.lnk")
)) {
    if (Test-Path -LiteralPath $StartupShortcut) {
        Remove-Item -LiteralPath $StartupShortcut -Force
    }
}

foreach ($LegacyShortcut in @(
    (Join-Path $StartMenuFolder "Streamline.lnk"),
    (Join-Path $DesktopFolder "Streamline.lnk")
)) {
    if (Test-Path -LiteralPath $LegacyShortcut) {
        Remove-Item -LiteralPath $LegacyShortcut -Force
    }
}

foreach ($ShortcutPath in @(
    (Join-Path $StartMenuFolder "StreamMedia.lnk"),
    (Join-Path $DesktopFolder "StreamMedia.lnk")
)) {
    $Shortcut = $Shell.CreateShortcut($ShortcutPath)
    $Shortcut.TargetPath = $LaunchPath
    $Shortcut.Arguments = "`"$ScriptPath`""
    $Shortcut.WorkingDirectory = $InstallRoot
    $Shortcut.Description = "Start the StreamMedia streaming dashboard"
    $IconPath = Join-Path $InstallRoot "web\favicon.ico"
    if (Test-Path -LiteralPath $IconPath -PathType Leaf) {
        $Shortcut.IconLocation = "$IconPath,0"
    }
    $Shortcut.Save()
}

$FirewallScript = Join-Path $InstallRoot "configure-firewall.ps1"
$FirewallRule = Get-NetFirewallRule -DisplayName "Streamline paired phone remote" -ErrorAction SilentlyContinue
if (-not $FirewallRule) {
    try {
        $FirewallArguments = '-NoProfile -ExecutionPolicy Bypass -File "{0}"' -f $FirewallScript
        $FirewallProcess = Start-Process -FilePath "powershell.exe" `
            -Verb RunAs `
            -Wait `
            -PassThru `
            -ArgumentList $FirewallArguments
        if ($FirewallProcess.ExitCode -ne 0) {
            Write-Warning "The phone remote needs a Windows Firewall rule. Rerun configure-firewall.ps1 as an administrator."
        }
    } catch {
        Write-Warning "The phone remote needs a Windows Firewall rule. You can rerun configure-firewall.ps1 as an administrator later."
    }
}

Write-Host ""
Write-Host "StreamMedia is installed. It will not start automatically."
Write-Host "Launch it from the desktop or Start menu shortcut when you want to use it."
Write-Host "To open Wi-Fi settings, use Settings in StreamMedia."
Write-Host "To remove StreamMedia, run uninstall-streamline.ps1 from the installed folder."
