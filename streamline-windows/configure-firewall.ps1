$ErrorActionPreference = "Stop"
$RuleName = "Streamline paired phone remote"

if (-not (Get-NetFirewallRule -DisplayName $RuleName -ErrorAction SilentlyContinue)) {
    New-NetFirewallRule `
        -DisplayName $RuleName `
        -Description "Allows paired Streamline phones to control this PC on its local subnet." `
        -Direction Inbound `
        -Action Allow `
        -Protocol TCP `
        -LocalPort 8766 `
        -RemoteAddress LocalSubnet `
        -Profile Any | Out-Null
}
