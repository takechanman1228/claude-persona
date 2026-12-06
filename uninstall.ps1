# persona-skills uninstaller (Windows PowerShell)
# Removes the `persona` skill installed by install.ps1.

$Targets = @(
    (Join-Path $env:USERPROFILE ".claude\skills\persona"),
    (Join-Path $env:USERPROFILE ".agents\skills\persona")
)
$Found = @($Targets | Where-Object { Test-Path $_ })

if ($Found.Count -eq 0) {
    Write-Host "The persona skill is not installed in ~\.claude\skills or ~\.agents\skills."
    exit 0
}

Write-Host "This will remove:"
$Found | ForEach-Object { Write-Host "  $_" }
$confirm = Read-Host "Continue? [y/N]"

if ($confirm -ne "y" -and $confirm -ne "Y") {
    Write-Host "Cancelled."
    exit 0
}

$Found | ForEach-Object { Remove-Item -Recurse -Force $_ }
Write-Host "[ok] Removed. Restart your agent to complete removal."
