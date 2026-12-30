# Films the hero taking a thing out, holding it and putting it away, from before and from behind, and lays the pictures on one sheet.
#   powershell -NoProfile -ExecutionPolicy Bypass -File Tools\look.ps1 -Thing Sword
#   ... -Thing Seax -Walk        while he walks
#   ... -Thing Hands -Run        instead: walk, run and sprint one beside the other (Hands: bare)
#   ... -Thing Sword -Blow       instead: light and heavy blow standing, running, and from the crouch (Torch: with the axe in his right hand)
#   ... -Thing Sword -Change     instead: walk into run into sprint, stopping, down and up again, turning about
#   ... -Thing Sword -Slope      instead: up and down a slope and stairs
#   ... -Foe                     instead: an enemy who comes at him and fights
#   ... -Around                  with any of them: the worst moments from three sides at once (three games side by side)
#   ... -Thing Sword -Low        in the crouch
#   ... -Thing Torch -Knife      the knife in his right hand instead of the axe (also with -Blow)
#   ... -Approve                 the owner has accepted this movement: keep its numbers in look\approved, to compare with later
# Beside the pictures it draws the paths of his fists and elbows and how fast they go: a jerk is a sharp spike.
#   ... -Thing Sword -Shield     his shield in his hand from the beginning; otherwise on his back (he takes it himself with a sword)
# Changes nothing in the project and saves no world. Needs a finished build; takes a minute or two.
param(
    # Anything that can be held: the name of its item, Content\Items\DA_Item_<Thing>; or Hands, bare.
    [string]$Thing = 'Sword',
    [switch]$Walk,
    [switch]$Run,
    [switch]$Blow,
    [switch]$Low,
    [switch]$Knife,
    [switch]$Change,
    [switch]$Slope,
    [switch]$Foe,
    [switch]$Around,
    [switch]$Approve,
    [switch]$Shield,
    [string]$Out = (Join-Path $env:TEMP 'look'),
    # Another copy of the project to film, to have something to compare with.
    [string]$Project
)
. (Join-Path $PSScriptRoot 'env.ps1')
if ($Project) { $Root = $Project; $Proj = Join-Path $Root 'LastHearth.uproject' }
& (Join-Path $PSScriptRoot 'check_built.ps1') -Root $Root
if ($LASTEXITCODE -ne 0) { exit 1 }
if ($Thing -notin 'Axe', 'Hands' -and -not (Test-Path (Join-Path $Root "Content\Items\DA_Item_$Thing.uasset"))) { Write-Host "look.ps1: FAILED - there is no item DA_Item_$Thing"; exit 1 }
if ($Thing -eq 'Hands' -and -not $Run -and -not $Change -and -not $Slope) { Write-Host 'look.ps1: Hands goes with -Run or -Change'; exit 1 }
$name = "$Thing-$(if ($Run) {'paces'} elseif ($Blow) {'blow'} elseif ($Change) {'change'} elseif ($Slope) {'slope'} elseif ($Foe) {'foe'} elseif ($Walk) {'walk'} else {'stand'})$(if ($Low) {'-low'})$(if ($Knife) {'-knife'})$(if ($Shield) {'-shield'})"
$approved = Join-Path $PSScriptRoot "look\approved\$name.json"
$name = "$name-$(Split-Path -Leaf $Root)-$(Get-Date -Format 'HHmmss')"
$folder = Join-Path $Out $name
New-Item -ItemType Directory -Force $folder | Out-Null
$env:LOOK_OUT = $folder.Replace('\', '/'); $env:LOOK_THING = $Thing
$env:LOOK_WALK = [int][bool]$Walk; $env:LOOK_SHIELD = [int][bool]$Shield; $env:LOOK_RUN = [int][bool]$Run; $env:LOOK_BLOW = [int][bool]$Blow; $env:LOOK_LOW = [int][bool]$Low; $env:LOOK_KNIFE = [int][bool]$Knife; $env:LOOK_CHANGE = [int][bool]$Change; $env:LOOK_SLOPE = [int][bool]$Slope; $env:LOOK_FOE = [int][bool]$Foe; $env:LOOK_ANGLE = 0
$log = Join-Path $folder 'game.log'
$film = (Join-Path $PSScriptRoot 'look\film.py').Replace('\', '/')
$arguments = "`"$Proj`" /Game/Maps/L_M1 -game -RenderOffscreen -windowed -ForceRes -ResX=900 -ResY=900 -ExecCmds=`"py $film`"" +
    " -unattended -nosplash -nosound -FixedSeed -UseFixedTimeStep -FPS=30 -NoLiveCoding -abslog=`"$log`""
$game = Start-Process (Join-Path $UE 'Engine\Binaries\Win64\UnrealEditor.exe') -ArgumentList $arguments -WorkingDirectory $Root -PassThru
$null = $game.Handle
$others = @()
if ($Around) {
    foreach ($turn in 120, 240) {
        $side = Join-Path $folder "turned$turn"
        New-Item -ItemType Directory -Force $side | Out-Null
        $env:LOOK_OUT = $side.Replace('\', '/'); $env:LOOK_ANGLE = $turn
        $other = Start-Process (Join-Path $UE 'Engine\Binaries\Win64\UnrealEditor.exe') -ArgumentList $arguments.Replace($log, (Join-Path $side 'game.log')) -WorkingDirectory $Root -PassThru
        $null = $other.Handle; $others += $other
    }
}
try { $game.PriorityClass = 'BelowNormal' } catch { }
if (-not $game.WaitForExit(420000)) { $game.Kill(); Write-Host 'look.ps1: FAILED - the game did not finish in seven minutes'; exit 1 }
foreach ($other in $others) { if (-not $other.WaitForExit(120000)) { $other.Kill(); Write-Host 'look.ps1: a view from another side did not finish' } }
Select-String -Path $log -Pattern 'LOOK\|' | ForEach-Object { ($_.Line -split 'LOOK\| ')[1] }
$sheet = "$folder.jpg"
$global:LASTEXITCODE = 1
if (-not $Run -and -not $Blow -and -not $Change -and -not $Slope -and -not $Foe) {
    uv run --no-project --with pillow python (Join-Path $PSScriptRoot 'look\sheet.py') $folder $sheet
    if ($LASTEXITCODE -ne 0) { Write-Host "look.ps1: FAILED - no sheet, see $log"; exit 1 }
    Write-Host "SHEET: $sheet"
}
$global:LASTEXITCODE = 1
uv run --no-project --with pillow python (Join-Path $PSScriptRoot 'look\trail.py') $folder "$folder-paths.jpg"
if ($LASTEXITCODE -ne 0) { Write-Host "look.ps1: FAILED - no paths, see $log"; exit 1 }
Write-Host "PATHS: $folder-paths.jpg"
$global:LASTEXITCODE = 1
uv run --no-project python (Join-Path $PSScriptRoot 'look\measure.py') $folder $approved $(if ($Approve) {'approve'})
$code = $LASTEXITCODE
uv run --no-project --with pillow python (Join-Path $PSScriptRoot 'look\close.py') $folder "$folder-worst.jpg"
if (Test-Path "$folder-worst.jpg") { Write-Host "WORST: $folder-worst.jpg" }
exit $code
