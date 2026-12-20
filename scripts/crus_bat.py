"""Write release/BattleForBersiaMP_Crusaders_Install.bat = cmd stub + PowerShell installer + base64 payload (crus_installer.py).

Test 58 (USER 2026-12-17 15:40: "making the two crusaders install options seperate ... one option for the campaign files and one
for the sound files for those who prefer the original heroes voice lines"): two parts, installed / removed on their own -
  missions : the co-op missions + Crusaders music (Test 59: + the 4 campaigns' world maps, briefings, endings)  list BattleForBersiaMP_Crusaders_files.txt  (as before)
  voices   : the manifest entries with part "voices" (Gerald / Kendal / Regnier / Lucretia troop orders, scripts/crus_extras.py)
                                                           list BattleForBersiaMP_Crusaders_voices.txt
  argument : (none) asks 1 missions / 2 voices / 3 both (Enter or no answer = 1 - what launchers up to 1.0.8 expect),
             missions | voices | all | uninstall (both) | uninstall-missions | uninstall-voices
An older list that still holds Gerald's voice line ("path|backup") has it moved to the voices list first, so either part can be
removed on its own afterwards. "Crusaders files are installed." / "Removed" stay the words launchers look for."""
import os as _os_; ROOT = _os_.path.dirname(_os_.path.dirname(_os_.path.abspath(__file__))) + '/'   # repository root

import base64
K = ROOT
pk = open(K + 'dist/crus_payload.bin', 'rb').read()
b64 = base64.b64encode(pk).decode()
lines = [b64[i:i + 100] for i in range(0, len(b64), 100)]
BAT = r'''@echo off
rem ============================================================================
rem  Battle for Bersia MP - Crusaders missions and voices installer
rem  Put this file in your KUF Heroes folder (next to Heroes.exe) and run it.
rem  It needs Kingdom Under Fire: The Crusaders installed on this PC: every
rem  Crusaders mission, voice and music file is taken from YOUR Crusaders
rem  install - none are included in this file.
rem  Two parts: the co-op missions and campaign world maps (with Crusaders
rem  music), and the Crusaders voices for Gerald, Kendal, Regnier and
rem  Lucretia's troop orders. Run it
rem  and pick 1 (missions), 2 (voices) or 3 (both), or give the part:
rem    BattleForBersiaMP_Crusaders_Install.bat missions | voices | all
rem  To remove: ... uninstall (both) | uninstall-missions | uninstall-voices
rem ============================================================================
setlocal
set "HMP_BAT=%~f0"
set "HMP_MODE=%~1"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$s=[IO.File]::ReadAllText($env:HMP_BAT); $i=$s.IndexOf('#PS'+'START'); $j=$s.IndexOf('#PAY'+'LOAD'); iex $s.Substring($i, $j-$i)"
echo.
pause
exit /b
#PSSTART
$ErrorActionPreference = 'Stop'
$heroes = Split-Path -Parent $env:HMP_BAT
$listFile = Join-Path $heroes 'BattleForBersiaMP_Crusaders_files.txt'
Write-Host ''
Write-Host '  Battle for Bersia MP - Crusaders missions and voices installer' -ForegroundColor Cyan
Write-Host ''
if (-not (Test-Path (Join-Path $heroes 'Data\Mission'))) {
    Write-Host '  This file must be in your KUF Heroes folder (the one with Heroes.exe and the Data folder).' -ForegroundColor Red
    return
}
$voiceFile = Join-Path $heroes 'BattleForBersiaMP_Crusaders_voices.txt'
$mode = "$env:HMP_MODE".Trim().ToLower()
# an older list kept Gerald's voice ("path|backup") with the missions: move such lines to the voices list
if (Test-Path $listFile) {
    $all = @(Get-Content $listFile | Where-Object { $_ })
    $vl = @($all | Where-Object { $_.Contains('|') })
    if ($vl.Count) {
        $old = @(); if (Test-Path $voiceFile) { $old = @(Get-Content $voiceFile | Where-Object { $_ }) }
        Set-Content -LiteralPath $voiceFile -Value (@($old + $vl) | Select-Object -Unique)
        $ml = @($all | Where-Object { -not $_.Contains('|') })
        if ($ml.Count) { Set-Content -LiteralPath $listFile -Value $ml } else { Remove-Item $listFile -Force }
    }
}
function Remove-Part($file, $what) {
    if (-not (Test-Path $file)) { Write-Host "  No Crusaders $what to remove ($(Split-Path -Leaf $file) not found)."; return }
    $n = 0
    foreach ($r in Get-Content $file) {
        if (-not $r) { continue }
        $q = $r.Split('|'); $p = Join-Path $heroes $q[0]
        if ($q.Count -gt 1) {   # a game file this installer replaced: put the original back, never delete it
            if (Test-Path -LiteralPath (Join-Path $heroes $q[1])) { Move-Item -LiteralPath (Join-Path $heroes $q[1]) -Destination $p -Force; Write-Host "  Restored the original $($q[0])"; $n++ }
            else { Write-Host "  No backup of $($q[0]) found - left as it is (Steam > Verify integrity of game files restores it)." -ForegroundColor Yellow }
        }
        elseif (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force; $n++ }
    }
    Remove-Item $file -Force
    Write-Host "  Removed $n Crusaders $what files." -ForegroundColor Green
}
if ($mode -like 'uninstall*') {
    if ($mode -eq 'uninstall' -or $mode -eq 'uninstall-missions') { Remove-Part $listFile 'mission' }
    if ($mode -eq 'uninstall' -or $mode -eq 'uninstall-voices') { Remove-Part $voiceFile 'voice' }
    return
}
if ($mode -and @('missions', 'voices', 'all', 'install') -notcontains $mode) { Write-Host "  Unknown option '$mode' - use missions, voices, all, uninstall, uninstall-missions or uninstall-voices." -ForegroundColor Red; return }
# ---- find the Crusaders install ----
function Test-Crus($p) { return ($p -and (Test-Path (Join-Path $p 'Data\Mission')) -and (Test-Path (Join-Path $p 'Data\Sound'))) }
$crus = $null
$libs = New-Object System.Collections.Generic.List[string]
foreach ($k in 'HKCU:\Software\Valve\Steam', 'HKLM:\SOFTWARE\WOW6432Node\Valve\Steam', 'HKLM:\SOFTWARE\Valve\Steam') {
    try { $v = Get-ItemProperty $k -ErrorAction Stop; foreach ($n in 'SteamPath', 'InstallPath') { if ($v.$n) { $libs.Add(($v.$n -replace '/', '\')) } } } catch {}
}
$libs.Add("${env:ProgramFiles(x86)}\Steam"); $libs.Add("$env:ProgramFiles\Steam")
foreach ($s in @($libs)) {
    $vdf = Join-Path $s 'steamapps\libraryfolders.vdf'
    if (Test-Path $vdf) { foreach ($m in [regex]::Matches((Get-Content $vdf -Raw), '"path"\s+"([^"]+)"')) { $libs.Add(($m.Groups[1].Value -replace '\\\\', '\')) } }
}
foreach ($l in ($libs | Select-Object -Unique)) {
    $c = Join-Path $l 'steamapps\common'
    if (Test-Path $c) { foreach ($d in Get-ChildItem $c -Directory -ErrorAction SilentlyContinue) { if ($d.Name -match 'Crusaders' -and (Test-Crus $d.FullName)) { $crus = $d.FullName; break } } }
    if ($crus) { break }
}
if ($crus) {
    Write-Host "  Found Kingdom Under Fire: The Crusaders at:"; Write-Host "    $crus"
    $a = Read-Host '  Use this folder? (Y/n)'
    if ($a -match '^[nN]') { $crus = $null }
}
while (-not $crus) {
    $p = Read-Host '  Paste the path of your Crusaders folder (the one with the Data folder), or press Enter to cancel'
    if (-not $p) { Write-Host '  Cancelled.'; return }
    $p = $p.Trim('"', ' ')
    if (Test-Crus $p) { $crus = $p } else { Write-Host '  That folder has no Data\Mission and Data\Sound folders - try again.' -ForegroundColor Yellow }
}
# ---- payload ----
$s = [IO.File]::ReadAllText($env:HMP_BAT)
$b64 = ($s.Substring($s.IndexOf('#PAY' + 'LOAD') + 9) -replace '[^A-Za-z0-9+/=]', '')
$gz = New-Object IO.Compression.GZipStream((New-Object IO.MemoryStream(, [Convert]::FromBase64String($b64))), [IO.Compression.CompressionMode]::Decompress)
$ms = New-Object IO.MemoryStream; $gz.CopyTo($ms); $pay = $ms.ToArray()
$jl = [BitConverter]::ToInt32($pay, 0)
$man = [Text.Encoding]::UTF8.GetString($pay, 4, $jl) | ConvertFrom-Json
$dbase = 4 + $jl
# ---- which part ----
if ($mode -eq 'missions') { $pick = '1' } elseif ($mode -eq 'voices') { $pick = '2' } elseif ($mode -eq 'all') { $pick = '3' }
else {
    Write-Host ''
    Write-Host '  What would you like to install?'
    Write-Host '    1  Crusaders co-op missions and campaign world maps (with the Crusaders music)'
    Write-Host '    2  Crusaders voices for Gerald, Kendal, Regnier and Lucretia (their troop orders; replaces their Heroes voices)'
    Write-Host '    3  Both'
    $pick = "$(Read-Host '  Choose 1, 2 or 3 (Enter = 1)')".Trim()
    if (@('1', '2', '3') -notcontains $pick) { $pick = '1' }
}
$wantM = $pick -ne '2'; $wantV = $pick -ne '1'
$man = @($man | Where-Object { if ($_.part -eq 'voices') { $wantV } else { $wantM } })
# ---- index the Crusaders Data folder ----
Write-Host '  Checking your Crusaders files...'
$idx = @{}
foreach ($f in Get-ChildItem (Join-Path $crus 'Data') -Recurse -File -ErrorAction SilentlyContinue) {
    $k = $f.Name.ToLower(); if (-not $idx.ContainsKey($k)) { $idx[$k] = New-Object System.Collections.Generic.List[object] }; $idx[$k].Add($f)
}
$hashes = @{}
function Get-Sha($p) { if (-not $hashes.ContainsKey($p)) { $hashes[$p] = (Get-FileHash -Algorithm SHA256 -LiteralPath $p).Hash.ToLower() }; return $hashes[$p] }
$srcOf = @{}; $missing = New-Object System.Collections.Generic.List[string]
foreach ($e in $man) {
    $hit = $null
    if ($idx.ContainsKey($e.src.ToLower())) {
        foreach ($f in $idx[$e.src.ToLower()]) { if ($f.Length -eq $e.size -and (Get-Sha $f.FullName) -eq $e.sha) { $hit = $f.FullName; break } }
    }
    if ($hit) { $srcOf[$e.out] = $hit } else { $missing.Add($e.src) }
}
if ($missing.Count) {
    Write-Host ''
    Write-Host ("  {0} of the {1} Crusaders files needed were not found or are a different version:" -f $missing.Count, $man.Count) -ForegroundColor Red
    $missing | Select-Object -Unique -First 15 | ForEach-Object { Write-Host "    $_" }
    Write-Host '  This installer needs the Steam version of The Crusaders with English voices. Nothing was changed.' -ForegroundColor Red
    return
}
# ---- build the files ----
Write-Host ("  Installing {0} files into {1}" -f $man.Count, $heroes)
$doneM = New-Object System.Collections.Generic.List[string]; $doneV = New-Object System.Collections.Generic.List[string]; $n = 0
foreach ($e in $man) {
    $dst = Join-Path $heroes $e.out
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dst) | Out-Null
    $rec = $e.out; if ($e.bak) { $rec = $e.out + '|' + $e.bak }
    if ($e.part -eq 'voices') { $done = $doneV } else { $done = $doneM }
    if ((Test-Path $dst) -and ((Get-FileHash -Algorithm SHA256 -LiteralPath $dst).Hash.ToLower() -eq $e.osha)) { $done.Add($rec); continue }
    if ($e.bak -and (Test-Path -LiteralPath $dst) -and -not (Test-Path -LiteralPath (Join-Path $heroes $e.bak))) { Copy-Item -LiteralPath $dst -Destination (Join-Path $heroes $e.bak) -Force; Write-Host "  Backed up the original $($e.out) as $($e.bak)" }
    if ($e.op -eq 'copy') { Copy-Item -LiteralPath $srcOf[$e.out] -Destination $dst -Force }
    else {
        $src = [IO.File]::ReadAllBytes($srcOf[$e.out]); $o = New-Object IO.MemoryStream
        $p = $dbase + $e.off; $end = $p + $e.len
        while ($p -lt $end) {
            if ($pay[$p] -eq 67) { $a = [BitConverter]::ToInt32($pay, $p + 1); $c = [BitConverter]::ToInt32($pay, $p + 5); $o.Write($src, $a, $c); $p += 9 }
            else { $c = [BitConverter]::ToInt32($pay, $p + 1); $o.Write($pay, $p + 5, $c); $p += 5 + $c }
        }
        [IO.File]::WriteAllBytes($dst, $o.ToArray())
    }
    if ((Get-FileHash -Algorithm SHA256 -LiteralPath $dst).Hash.ToLower() -ne $e.osha) { Write-Host "  Failed to build $($e.out)" -ForegroundColor Red; return }
    $done.Add($rec); $n++
    if ($n % 50 -eq 0) { Write-Host "    $n ..." }
}
Write-Host ''
if ($wantM) {
    Set-Content -LiteralPath $listFile -Value $doneM
    Write-Host "  Done - $($doneM.Count) Crusaders files are installed." -ForegroundColor Green
    Write-Host '  Gerald, Lucretia, Regnier and Kendal missions are now in the Co-op mission list, with Crusaders music.'
    Write-Host '  Every player in a Crusaders co-op game needs to install the missions.'
}
if ($wantV) {
    $old = @(); if (Test-Path $voiceFile) { $old = @(Get-Content $voiceFile | Where-Object { $_ }) }
    Set-Content -LiteralPath $voiceFile -Value (@($old + $doneV) | Select-Object -Unique)
    Write-Host "  Done - Crusaders voices are installed ($($doneV.Count) files)." -ForegroundColor Green
    Write-Host "  Gerald, Kendal, Regnier and Lucretia's troop orders (select / move / attack / formations) use their Crusaders voices."
    Write-Host '  To go back to the Heroes voices: run this file with  uninstall-voices'
}
'''
out = BAT.replace('\n', '\r\n') + '#PAYLOAD\r\n' + '\r\n'.join(lines) + '\r\n'
open(K + 'dist/BattleForBersiaMP_Crusaders_Install.bat', 'w', newline='').write(out)
print(len(out))
