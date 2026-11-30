param(
    [string]$Version = "0.2.0"
)

$ErrorActionPreference = "Stop"
$WorkspaceRoot = Split-Path -Parent $PSScriptRoot
$DistRoot = Join-Path $PSScriptRoot "dist"
$StageRoot = Join-Path $DistRoot "Streamline"
$PythonZip = Join-Path $DistRoot "python-3.12.10-embed-amd64.zip"
$ZipName = "StreamMedia-Windows-Setup-$Version-x64.zip"
$ZipPath = Join-Path $DistRoot $ZipName
$DashboardDist = Join-Path $WorkspaceRoot "artifacts\streamline-dashboard\dist\public"

if ($Version -notmatch '^[0-9]+\.[0-9]+\.[0-9]+([.-][A-Za-z0-9.-]+)?$') {
    throw "Invalid version: $Version"
}

if (-not (Test-Path -LiteralPath (Join-Path $DashboardDist "index.html"))) {
    throw "The prebuilt dashboard is missing. Build it on Linux or download the dashboard artifact from GitHub Actions first."
}

if (Test-Path -LiteralPath $DistRoot) {
    Remove-Item -LiteralPath $DistRoot -Recurse -Force
}
New-Item -ItemType Directory -Path $StageRoot -Force | Out-Null

New-Item -ItemType Directory -Path `
    (Join-Path $StageRoot "web"), `
    (Join-Path $StageRoot "lib"), `
    (Join-Path $StageRoot "python"), `
    (Join-Path $StageRoot "browser-extension") -Force | Out-Null
Copy-Item -Path (Join-Path $DashboardDist "*") -Destination (Join-Path $StageRoot "web") -Recurse -Force
Copy-Item `
    -Path (Join-Path $PSScriptRoot "browser-extension\*") `
    -Destination (Join-Path $StageRoot "browser-extension") `
    -Recurse `
    -Force
Copy-Item `
    -LiteralPath (Join-Path $WorkspaceRoot "streamline-os\config\includes.chroot\usr\local\bin\streamline-kiosk") `
    -Destination (Join-Path $StageRoot "streamline-kiosk.py")
Copy-Item `
    -LiteralPath (Join-Path $WorkspaceRoot "streamline-os\config\includes.chroot\usr\local\lib\streamline\streamline_remote.py") `
    -Destination (Join-Path $StageRoot "lib\streamline_remote.py")

Invoke-WebRequest `
    -Uri "https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip" `
    -OutFile $PythonZip
Expand-Archive -LiteralPath $PythonZip -DestinationPath (Join-Path $StageRoot "python") -Force
Remove-Item -LiteralPath $PythonZip -Force
if (-not (Test-Path -LiteralPath (Join-Path $StageRoot "python\pythonw.exe") -PathType Leaf)) {
    throw "The portable Python runtime does not include pythonw.exe."
}

Copy-Item -Path (Join-Path $PSScriptRoot "install-streamline.ps1") -Destination $StageRoot
Copy-Item -Path (Join-Path $PSScriptRoot "configure-firewall.ps1") -Destination $StageRoot
Copy-Item -Path (Join-Path $PSScriptRoot "uninstall-streamline.ps1") -Destination $StageRoot
Copy-Item -Path (Join-Path $PSScriptRoot "install-streamline.cmd") -Destination $StageRoot
Copy-Item -Path (Join-Path $PSScriptRoot "README.md") -Destination $StageRoot
Set-Content -LiteralPath (Join-Path $StageRoot "VERSION.txt") -Value $Version -Encoding ascii

Compress-Archive -Path (Join-Path $StageRoot "*") -DestinationPath $ZipPath -CompressionLevel Optimal
$Hash = (Get-FileHash -LiteralPath $ZipPath -Algorithm SHA256).Hash.ToLowerInvariant()
Set-Content -LiteralPath "$ZipPath.sha256" -Value "$Hash  $ZipName" -Encoding ascii

Write-Host "Built: $ZipPath"
Write-Host "SHA-256: $Hash"
