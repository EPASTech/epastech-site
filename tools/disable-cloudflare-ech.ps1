# Turns off two Cloudflare features for epastech.ir that connections from Iran cannot use:
#   - Encrypted Client Hello (ECH): browsers that use it are cut off by the filtering system.
#   - HTTP/3 (QUIC): also interrupted; browsers then lose time or fail before falling back.
#
# On the Free plan the dashboard has no switch for ECH ("ECH is enabled by default on Free
# zones"), but the zone setting "ech" can still be changed through the Cloudflare API.
# This needs an API token with these permissions, limited to the zone epastech.ir:
#     Zone - Zone Settings - Edit
#     Zone - Zone - Read    (lets the script find the zone by its name; without it the
#                            script asks for the Zone ID instead)
# The token is typed into this window only; it is not saved anywhere.
# The outcome is also written to cloudflare-settings-result.txt next to this file.

$ErrorActionPreference = "Stop"
$zoneName = "epastech.ir"
$apiRoot = "https://api.cloudflare.com/client/v4"
$resultFile = Join-Path $PSScriptRoot "cloudflare-settings-result.txt"

function Write-Result($text) {
    Write-Host $text
    Add-Content -Path $resultFile -Value $text -Encoding UTF8
}

function Get-ErrorText($errorRecord) {
    # Cloudflare explains a refusal in the response body; show it next to the HTTP error.
    $message = $errorRecord.Exception.Message
    if ($errorRecord.ErrorDetails -and $errorRecord.ErrorDetails.Message) {
        return $message + " " + $errorRecord.ErrorDetails.Message
    }
    $response = $errorRecord.Exception.Response
    if ($response) {
        try {
            $stream = $response.GetResponseStream()
            if ($stream.CanSeek) {
                $stream.Position = 0
            }
            $reader = New-Object System.IO.StreamReader($stream)
            $body = $reader.ReadToEnd()
            if ($body) {
                $message = $message + " " + $body
            }
        }
        catch {
            # The body could not be read; the HTTP error alone is shown.
        }
    }
    return $message
}

Set-Content -Path $resultFile -Value ("Run at " + (Get-Date -Format "yyyy-MM-dd HH:mm:ss")) -Encoding UTF8

try {
    $secureToken = Read-Host -Prompt "Paste the Cloudflare API token and press Enter" -AsSecureString
    $tokenPointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secureToken)
    $token = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($tokenPointer).Trim()
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($tokenPointer)
    if (-not $token) {
        throw "No token was pasted."
    }
    $headers = @{ Authorization = "Bearer $token"; "Content-Type" = "application/json" }

    $zoneId = $null
    try {
        $zones = Invoke-RestMethod -Method Get -Uri "$apiRoot/zones?name=$zoneName" -Headers $headers
        if ($zones.result -and $zones.result.Count -gt 0) {
            $zoneId = $zones.result[0].id
            Write-Result ("Zone found: $zoneName (plan: " + $zones.result[0].plan.name + ")")
        }
    }
    catch {
        Write-Result ("Zone lookup by name failed: " + (Get-ErrorText $_))
    }
    if (-not $zoneId) {
        Write-Host "The token could not find $zoneName by name (no 'Zone - Zone - Read' permission, or a wrong token)."
        $zoneId = (Read-Host -Prompt "Paste the Zone ID of $zoneName (Overview page, API section) and press Enter").Trim()
        if (-not $zoneId) {
            throw "No Zone ID was given."
        }
    }

    $failures = 0
    foreach ($setting in @("ech", "http3")) {
        try {
            $before = (Invoke-RestMethod -Method Get -Uri "$apiRoot/zones/$zoneId/settings/$setting" -Headers $headers).result.value
            if ($before -eq "off") {
                Write-Result "$setting : already off"
                continue
            }
            $body = @{ value = "off" } | ConvertTo-Json
            $response = Invoke-RestMethod -Method Patch -Uri "$apiRoot/zones/$zoneId/settings/$setting" -Headers $headers -Body $body
            Write-Result ("$setting : $before -> " + $response.result.value)
            if ($response.result.value -ne "off") {
                $failures++
            }
        }
        catch {
            $failures++
            Write-Result ("$setting : FAILED " + (Get-ErrorText $_))
        }
    }

    if ($failures -eq 0) {
        Write-Result "DONE. Wait 5 to 10 minutes before testing the site."
    }
    else {
        Write-Result "FINISHED WITH ERRORS (see the lines above)."
    }
}
catch {
    Write-Result ("FAILED: " + (Get-ErrorText $_))
}

Write-Host ""
Read-Host -Prompt "Press Enter to close this window"
