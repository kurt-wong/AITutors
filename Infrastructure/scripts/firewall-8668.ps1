# AITutors LAN entry firewall rule (requires Administrator).
# Only TCP 8668 from the trusted LAN subnet; internal service ports stay closed.
$ErrorActionPreference = 'Stop'
$name = 'AITutors LAN 8668'

# Remove the obsolete 6668 rule (Chrome blocks 6668 as ERR_UNSAFE_PORT).
$old = Get-NetFirewallRule -DisplayName 'AITutors LAN 6668' -ErrorAction SilentlyContinue
if ($old) {
    Remove-NetFirewallRule -DisplayName 'AITutors LAN 6668'
    Write-Output 'removed: AITutors LAN 6668'
}

$existing = Get-NetFirewallRule -DisplayName $name -ErrorAction SilentlyContinue
if ($existing) {
    Write-Output "exists: $name"
} else {
    New-NetFirewallRule -DisplayName $name `
        -Description 'AITutors LAN unified entry; LAN subnet only' `
        -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8668 `
        -RemoteAddress '192.168.0.0/24' -Profile Private,Public | Out-Null
    Write-Output "created: $name"
}
# The active Ethernet profile is Public on this host; keep the rule effective
# there while still limiting RemoteAddress to the LAN subnet.
Set-NetFirewallRule -DisplayName $name -Profile Private,Public | Out-Null
Get-NetFirewallRule -DisplayName $name | Get-NetFirewallPortFilter | Select-Object Protocol, LocalPort
Get-NetFirewallRule -DisplayName $name | Get-NetFirewallAddressFilter | Select-Object RemoteAddress
Get-NetFirewallRule -DisplayName $name | Select-Object Enabled, Direction, Action, Profile

# Defense in depth: DeepTutor's host processes bind 0.0.0.0:3782/18010.
# They must stay reachable from localhost (nginx -> frontend; frontend ->
# backend) but not from LAN clients. Loopback traffic bypasses Windows
# Firewall, so block only the LAN subnet.
foreach ($port in 3782, 18010) {
    $blockName = "AITutors Block Internal $port"
    if (-not (Get-NetFirewallRule -DisplayName $blockName -ErrorAction SilentlyContinue)) {
        New-NetFirewallRule -DisplayName $blockName `
            -Description 'Keep DeepTutor internal ports off the LAN; loopback unaffected' `
            -Direction Inbound -Action Block -Protocol TCP -LocalPort $port `
            -RemoteAddress '192.168.0.0/24' -Profile Private,Public | Out-Null
        Write-Output "created: $blockName"
    } else {
        Set-NetFirewallRule -DisplayName $blockName -Profile Private,Public | Out-Null
        Write-Output "exists: $blockName"
    }
}
