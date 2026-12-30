# Films every movement the owner has accepted (look\approved) again and says only what differs from it.
#   powershell -NoProfile -ExecutionPolicy Bypass -File Tools\look_check.ps1 [-Only Sword] [-AtOnce 3] [-Project <another copy>]
# Exit code 2: something differs. Look at its pictures: either it broke, or the owner has to accept the new one (look.ps1 ... -Approve).
param([string]$Only = '', [int]$AtOnce = 3, [string]$Project)
$look = Join-Path $PSScriptRoot 'look.ps1'
$todo = @(Get-ChildItem (Join-Path $PSScriptRoot 'look\approved') -Filter "$Only*.json" | ForEach-Object BaseName)
if (-not $todo) { Write-Host "look_check.ps1: FAILED - nothing accepted that begins with '$Only'"; exit 1 }
$run = @(); $worst = 0
function Read-End($r) {
    $r.Game.WaitForExit()
    $text = @(Get-Content $r.Log)
    $code = $r.Game.ExitCode
    if ($code -eq 0) { Write-Host "same     $($r.Name)" }
    else {
        Write-Host "$(if ($code -eq 2) {'DIFFERS '} else {'FAILED  '}) $($r.Name)"
        $text | Where-Object { $_ -match 'DIFFERS|FAILED|ERROR|PATHS' } | ForEach-Object { Write-Host "    $_" }
        $script:worst = if ($code -eq 2 -and $script:worst -ne 1) { 2 } else { 1 }
    }
}
foreach ($name in $todo) {
    while (@($run | Where-Object { -not $_.Game.HasExited }).Count -ge $AtOnce) { Start-Sleep -Milliseconds 500 }
    $parts = $name -split '-'
    $keys = @('-Thing', $parts[0])
    foreach ($p in $parts[1..9]) { switch ($p) { 'paces' { $keys += '-Run' } 'blow' { $keys += '-Blow' } 'walk' { $keys += '-Walk' } 'low' { $keys += '-Low' } 'change' { $keys += '-Change' } 'slope' { $keys += '-Slope' } 'knife' { $keys += '-Knife' } 'shield' { $keys += '-Shield' } } }
    if ($Project) { $keys += @('-Project', "`"$Project`"") }
    $log = [IO.Path]::GetTempFileName()
    $game = Start-Process powershell -ArgumentList (@('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$look`"") + $keys) -RedirectStandardOutput $log -WindowStyle Hidden -PassThru
    $null = $game.Handle
    $run += [pscustomobject]@{ Name = $name; Game = $game; Log = $log }
}
foreach ($r in $run) { Read-End $r }
Write-Host "look_check.ps1: $($todo.Count) movements looked at"
exit $worst
