$ErrorActionPreference = "Stop"
$InstallRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$StartupShortcut = Join-Path ([Environment]::GetFolderPath("Startup")) "Streamline.lnk"
$StartMenuShortcut = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\Streamline.lnk"
$DesktopShortcut = Join-Path ([Environment]::GetFolderPath("Desktop")) "Streamline.lnk"

foreach ($ShortcutPath in @($StartupShortcut, $StartMenuShortcut, $DesktopShortcut)) {
    if (Test-Path -LiteralPath $ShortcutPath) {
        Remove-Item -LiteralPath $ShortcutPath -Force
    }
}

try {
    Get-NetFirewallRule -DisplayName "Streamline paired phone remote" -ErrorAction SilentlyContinue |
        Remove-NetFirewallRule -ErrorAction SilentlyContinue
} catch {
    Write-Warning "Could not remove the Streamline firewall rule. Remove it from Windows Defender Firewall settings."
}

Write-Host "Startup has been disabled."
Write-Host "The browser profile and saved passwords are kept in $env:LOCALAPPDATA\Streamline."
Write-Host "Close Streamline, then remove the program folder manually if you no longer need it: $InstallRoot"
