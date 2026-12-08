$ErrorActionPreference='Continue'
$UE='C:\Program Files\Epic Games\UE_5.7\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$Proj='D:/Epic/Codex-IndependentGames-20261204/Paperbound'
$LogDir="$Proj/Saved/MCode"
Set-Item -Path 'Env:UE-LocalDataCachePath' -Value "$Proj/DerivedDataCache"
$ueProc=Get-Process -Name 'UnrealEditor','UnrealEditor-Cmd' -ErrorAction SilentlyContinue
if($ueProc){ 'ABORT_UE_RUNNING'; exit 1 }
& $UE "$Proj/Paperbound.uproject" "-ExecutePythonScript=$Proj/ArtSource/PirateHouse/Scripts/import_pirates.py" -unattended -nop4 -nosplash -NoSound -RenderOffScreen "-abslog=$LogDir/import_pirates.log" 2>&1 | Out-Null
'IMPORT_DONE'
