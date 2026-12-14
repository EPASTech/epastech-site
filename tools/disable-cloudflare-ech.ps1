# Turns off two Cloudflare features for epastech.ir that connections from Iran cannot use:
#   - Encrypted Client Hello (ECH): browsers that use it are cut off by the filtering system.
#   - HTTP/3 (QUIC): also interrupted; browsers then lose time before falling back.
#
# The Free plan has no dashboard switch for ECH, so this uses the Cloudflare API.
# It needs an API token with these permissions, limited to the zone epastech.ir:
#     Zone - Zone Settings - Edit
#     Zone - Zone - Read
# The token is typed into this window only; it is not saved anywhere.

$ErrorActionPreference = "Stop"
$zoneName = "epastech.ir"
$apiRoot = "https://api.cloudflare.com/client/v4"
$resultFile = Join-Path $PSScriptRoot "cloudflare-settings-result.txt"

function Write-Result($text) {
    Write-Host $text
    Add-Content -Path $resultFile -Value $text -Encoding UTF8
}

Set-Content -Path $resultFile -Value ("Run at " + (Get-Date -Format "yyyy-MM-dd HH:mm:ss")) -Encoding UTF8

try {
    $secureToken = Read-Host -Prompt "Paste the Cloudflare API token and press Enter" -AsSecureString
    $tokenPointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secureToken)
    $token = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($tokenPointer).Trim()
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($tokenPointer)
    $headers = @{ Authorization = "Bearer $token"; "Content-Type" = "application/json" }

    $zones = Invoke-RestMethod -Method Get -Uri "$apiRoot/zones?name=$zoneName" -Headers $headers
    if (-not $zones.result -or $zones.result.Count -eq 0) {
        throw "The token cannot see the zone $zoneName. Check the token's zone and permissions."
    }
    $zoneId = $zones.result[0].id
    Write-Result "Zone found: $zoneName"

    foreach ($setting in @("ech", "http3")) {
        $before = (Invoke-RestMethod -Method Get -Uri "$apiRoot/zones/$zoneId/settings/$setting" -Headers $headers).result.value
        if ($before -eq "off") {
            Write-Result "$setting : already off"
            continue
        }
        $body = @{ value = "off" } | ConvertTo-Json
        $after = (Invoke-RestMethod -Method Patch -Uri "$apiRoot/zones/$zoneId/settings/$setting" -Headers $headers -Body $body).result.value
        Write-Result "$setting : $before -> $after"
    }
    Write-Result "DONE"
}
catch {
    Write-Result ("FAILED: " + $_.Exception.Message)
}

Write-Host ""
Read-Host -Prompt "Press Enter to close this window"
