$ErrorActionPreference = "Stop"
$InstallRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$StartupFolder = [Environment]::GetFolderPath("Startup")
$StartMenuFolder = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs"
$DesktopFolder = [Environment]::GetFolderPath("Desktop")

foreach ($ShortcutPath in @(
    (Join-Path $StartupFolder "Streamline.lnk"),
    (Join-Path $StartMenuFolder "Streamline.lnk"),
    (Join-Path $DesktopFolder "Streamline.lnk"),
    (Join-Path $StartupFolder "StreamMedia.lnk"),
    (Join-Path $StartMenuFolder "StreamMedia.lnk"),
    (Join-Path $DesktopFolder "StreamMedia.lnk")
)) {
    if (Test-Path -LiteralPath $ShortcutPath) {
        Remove-Item -LiteralPath $ShortcutPath -Force
    }
}

try {
    Get-NetFirewallRule -DisplayName "Streamline paired phone remote" -ErrorAction SilentlyContinue |
        Remove-NetFirewallRule -ErrorAction SilentlyContinue
} catch {
    Write-Warning "Could not remove the paired-phone firewall rule. Remove it from Windows Defender Firewall settings."
}

Write-Host "Startup has been disabled."
Write-Host "The existing browser profile and saved passwords remain in $env:LOCALAPPDATA\Streamline."
Write-Host "Close StreamMedia, then remove the program folder manually if you no longer need it: $InstallRoot"
