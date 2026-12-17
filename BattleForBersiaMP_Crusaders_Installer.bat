@echo off
rem ============================================================================
rem  Battle for Bersia MP - Crusaders missions and voices installer
rem  Put this file in your KUF Heroes folder (next to Heroes.exe) and run it.
rem  It needs Kingdom Under Fire: The Crusaders installed on this PC: every
rem  Crusaders mission, voice and music file is taken from YOUR Crusaders
rem  install - none are included in this file.
rem  Two parts: the co-op missions (with Crusaders music) and the Crusaders
rem  voices for Gerald, Kendal, Regnier and Lucretia's troop orders. Run it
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
    Write-Host '    1  Crusaders co-op missions (with the Crusaders music)'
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
#PAYLOAD
H4sIAAAAAAAC/+zdS8x17XkX9tcJJIEQkuAmDkkIqXGttCHJOh9QlCb5DDHgACHkQEn5WEdscOzIdvKaVlVRxaGDTppBhdpR1WE7
RlEZVFUnHaCqHRQhOqrUSSUGbQcVULX0d+3nfffaz9773ut5sjhVbsCf32+9j+9nXfe6D9fh//9f/81//JE3f+bf/vgXf/UrH/8D
H//U8JXhl37p57/4uWn5pV/6g3/sp/wjz7Psh7/65fHjv//jX/7S5Gcun8yf+1I8+WM/FX/7uX9r+fgfyLOq8OfPDp7P85w3bTlU
XdeM/TIs05yVfZu3eTPmY1H5Y9OP3dRUVV6O3VBMfVOuw9QWQ9Fl7WzQL/6KcaYv/spfij//Exr13/n9u+a+vTH37X1z27xos+q9
wWVbrks+VO3SFNk69Es3NvW8Vm0x5YOXLed5HPuqy6elqceymtus7toiz7xg36zDfYMPj7pjcH7zffP0922b8+etu3zox6qr27ps
sro391M/r9PazENfTVPf9VXpo2Sdz9Ct/nLNm2yau2Vm0djet/bwqC+w9u2NtYnPW3d9V5w/7zCWc151bdlWrXfp8zorujFv576d
s66qh3yKD5GP3s4anIeqqOcsq/q5boY6L+4bfHjUPYOLm89bJD9vWZZna5tyqtp27JpmbPN1rapubuuqzvN6btusb6a27vNqmMq6
abOsbKd2GOq667J+qLuhSlh7dNQXWPv2xtrE522cDOfl3JVZPg9F3uQ+weBzlGOZNVZiXuZTs5bTvC7lNFRVO09FtuR12a1Fvgxj
VszrvK737T086p699c3XrZNft+q789ncVkPRz3PTtf2yVMVaNGvbl6WvUUzt2oxzX3RFO5Rt03jPPF8Ke7HsfI28XKcmcTYfHfUF
1r69sTbxdYuqbpvsvcG5hdUNczfkfZ13dbcM/q1Y1tmVMC/N1LVT4zjNprwo+nxZ864v6yVbG5aM/ZRYzodH3TO4ufm8TfpsLvr3
1k5jPTnYzPTUDOvcV76Db5KvzdBnY5H7IuXgtKyqpuuctFU3rUs2t70X9nLLfWsPj/oCa9/eWJv4vFWTddn58xZDVqwuPbfxXPfT
Wtf1WNXFmDXDMhf92lfVXBVL5Yv0zZwvTtuxqfq+nLpy6PPpvsGHR90xuLi5eov01Vs2zXtrGwdlyeupJh9gnPJsmfu6bfN+Wlqr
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
D7/xiTdvPvpsnv+3Tzyb5/MIf+eT90f+P3/g/vPv/MGERT/07Hl8x9Ob/OKPvHnzDXeefzV/9nyzqLw//t+s7z//O23i/fvE+/9o
4v1/LPFFfjzxRX4y8UU+lXj/P5R4/08n3v+PJN7/pxPv/8cT7/8ziff/2cT7/9z97/gbv3D/O/7dP33/+T/4M/e/73f+2cT7/7nE
+4+J958T778m5v+zifn/C2/e/Am78XVn7LfdnLEf/ad2xv6ju2fsxakYh+rve/4Jzifwv/TB7/jGZyfw+Yj4rt9284FOz7tvvv/8
F7/l2fP4pU8b+Vvv//zf+Pb7z3/jo/ef/93vuP/8H3zs/u/9ru++/7z73sT7f9/951/9/sT7fzzx/p9IbIRPJjbCD9wf57t+MDH/
P3TfrquDdJv/PPH+ZeL96/vj/N32/vN/0Cfm/0cT8/9jiff/8cT7/+T953/jU/ef/8YfSrz/pxPr548k3t9B+tu/y/Pf/Xzjf/3X
x8995M1Hnn7+J/zjr9/b/b/73aY//+Ez4Xi9/7+LU+DmB09/iDE+8623x8EHf+uvvnnzI/H8r3mBv/L+N//fjx2t35ZytE7/+o0f
/P3f8uxvnx0R33h9RFw5XeeVfHUybFf8tySu+G+9mfnvjD/8h06Gb7l3xXw0sbNedjJsO+u7749zdTJs7/99iff//vvPr06G7f2P
nQzn51cnw/b+P5R4/5e5WNv7l4n3rxPv3ybev0+8/48m3v/HEu//44n3/8nE+38q8f5/KPH+n068/x9JvP9PJ07mP564WX4m8f4/
m3j/n0u8Pxfr13/mzon05t2J9ObxiRSuw8cu/3Dtj9z+wHc9O7Ku/JKbH39+JP0/ySPpgz/6ve+jjq97FnU8O5V+271TKR37pY6h
+LHXHEPbZ/j2xAXz0Xfn+buD9aM3B+u9U2m7L29PpVOI+Du++1mI+E/7VNrM+UTivvzkMzP//iffmfmN75bDX/6v3nzwPzuhfs89
W37wnS2XP/wv/9C7H758+BM/cn+Ez+f3ZyPOpn/jY/+s3fFLssaeO/6PH9/E33a+iT/4R9/0bqD/8d3Nd/qB33le9qcf+L7TmvmG
i2/xO8/38ekHPvF1lz/5fvFvT94v++3JecH/1vcf4oN/ly2/99kPvb9styfnBf38f3ZKJ/3vH3u6sreffn/JXrza99682vfdvNr3
Xz95v2wv3uwTN2/2yesncXX+evPPeplcspj2lsmbH3y4TL7rocP2ncmjcfs2//ibnj7pxaPf+803j/71b7l59OG3vnuUOg8v9+9/
+tE7m/q//o53D5+/ze9+dvzd+bsXhmyvPQK3kOE3cQTePcJ/IBEy/GDi/Y+FbNv7/7N1zJ6FbB/d1t5nfux+xuDKT9si6J9MRKCf
Si+Fs6925+/CX/t7H731g37LOz/o6/7J+0EfS/tBH/zNP3017me+YfvZv8Lmv/b+JT7yeM//nod7/nseBmnfswVpv+kj4HHiZluF
3/7gs330wWf7jvTfvehUuPN355Phzt+dT4c7f3c+Ie783fmUuGffJx7Y98kH9v3AA/t+8IF9P/TAvh95YF/+wL4ycQr+ZhM/92z6
0Qc2/dgDm378gU3vj5Fv3q6a03XzV50j//Bj/1zPgwu+1Ae//p/tnAefevPOiA8+/Ik/HPVXPO/b/9XpD9/2/n2/7vHR8T3JQtof
/aGrQtoHf+8bnpzGfwq+wrMz4qPvf30fv/V/4Sf+l29S3sNm0ikD9D98x7MM0Pn5ezczmet9/v7Pj4hnYcf3PfvF25m35zk8e/tP
3Lg559/6L7jrcHzT/3PI9n702Xr+7z91kzp4luU5rfPvu5Pf2Wx5kPlNHl5/PGHPzyTs+dmEPT+X+B6/kF7J51Lanb+7KqdttvzZ
xHf5cwk7xvTv+Oqc/ru/sab/7jc++8Cmv/DApv+3vecPjuo4791JSKdfICEfEkIISTkkgZCEJIQkgmVFK4QsBAKDIhgckIgkC5AD
GBTsuEllx9jYZQC7obZr104zaUNrT4tnmtTjdppM2v7h2AU8Q13GdSe0Ses6dpukY3ccpjbd3bdv3+7bb/feSXeyhE8zB/e+3Xvv
+/Z9+33f7n4/xvVthYcMM/6Ivm3nUWAiD00Ai5gHjlvWh7WxLiFn0rkizawT5rs7Da+ksn0CR/a7k8M55nMhwAGfznfCPmldYMPp
U0pEC9G9J99NcCdl2AtxbEABtyIFt2IvhO8hcAjfQ+AQvofAMSR2XEfuDL9cKcIn2ssNaV8uei2i3z0FznnRwTrWf3W61J/sjMod
tmbAMtXDEq608Hfmqy4dgC1VUAv520ON9czXxb9Eg7+/DQRnt5IKGhv0UkSxXDw93qhQesR6Duy5Y31NtGduq4vW40h9tB6PN0br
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
gAIA
