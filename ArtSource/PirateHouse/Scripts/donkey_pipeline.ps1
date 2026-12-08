$ErrorActionPreference='Continue'
$UE='C:\Program Files\Epic Games\UE_5.7\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$BL='C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
$Proj='D:/Epic/Codex-IndependentGames-20261204/Paperbound'
$LogDir="$Proj/Saved/MCode"
Set-Item -Path 'Env:UE-LocalDataCachePath' -Value "$Proj/DerivedDataCache"
$ueProc=Get-Process -Name 'UnrealEditor','UnrealEditor-Cmd' -ErrorAction SilentlyContinue
if($ueProc){ 'ABORT_UE_RUNNING'; exit 1 }
$env:ONLY_ANIMAL='OldDonkey'
$o=(& $BL --background --python "$Proj/ArtSource/TripoAssets/animal_gaits.py" 2>&1 | Out-String)
if($o -notmatch 'ANIMAL_BAKED OldDonkey'){ 'FAIL_GAITS'; $o.Substring([Math]::Max(0,$o.Length-3000)); exit 1 }
'STEP1_GAITS_OK'
& $UE "$Proj/Paperbound.uproject" "-ExecutePythonScript=$Proj/ArtSource/Mill/refresh_donkey.py" -unattended -nop4 -nosplash -NoSound -RenderOffScreen "-abslog=$LogDir/refresh_donkey.log" 2>&1 | Out-Null
'STEP2_REFRESH_DONE'
& $UE "$Proj/Paperbound.uproject" "-ExecutePythonScript=$Proj/ArtSource/Mill/import_animal_gaits.py" -unattended -nop4 -nosplash -NoSound -RenderOffScreen "-abslog=$LogDir/import_animal_gaits.log" 2>&1 | Out-Null
'STEP3_GAITS_IMPORT_DONE'
& $UE "$Proj/Paperbound.uproject" /Engine/Maps/Entry -game -windowed -RenderOffScreen -ResX=1280 -ResY=720 -nosound -nosplash -unattended -DDC=InstalledNoZenLocalFallback "-UserDir=$Proj/Saved/MCode/Users/Reg_AnimalRoaming" '-ExecCmds=Automation RunTests Paperbound.Mill.AnimalRoaming' '-TestExit=Automation Test Queue Empty' "-abslog=$LogDir/Reg_AnimalRoaming.log" 2>&1 | Out-Null
'STEP4_REGRESSION_DONE'
