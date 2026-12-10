@echo off
rem ============================================================================
rem  Battle for Bersia MP - Crusaders co-op missions installer
rem  Put this file in your KUF Heroes folder (next to Heroes.exe) and run it.
rem  It needs Kingdom Under Fire: The Crusaders installed on this PC: every
rem  Crusaders mission, voice and music file is taken from YOUR Crusaders
rem  install - none are included in this file.
rem  Run "BattleForBersiaMP_Crusaders_Install.bat uninstall" to remove the files again.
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
Write-Host '  Battle for Bersia MP - Crusaders co-op missions installer' -ForegroundColor Cyan
Write-Host ''
if (-not (Test-Path (Join-Path $heroes 'Data\Mission'))) {
    Write-Host '  This file must be in your KUF Heroes folder (the one with Heroes.exe and the Data folder).' -ForegroundColor Red
    return
}
if ($env:HMP_MODE -eq 'uninstall') {
    if (-not (Test-Path $listFile)) { Write-Host '  Nothing to remove (BattleForBersiaMP_Crusaders_files.txt not found).'; return }
    $n = 0
    foreach ($r in Get-Content $listFile) {
        if (-not $r) { continue }
        $q = $r.Split('|'); $p = Join-Path $heroes $q[0]
        if ($q.Count -gt 1) {   # a game file this installer replaced: put the original back, never delete it
            if (Test-Path -LiteralPath (Join-Path $heroes $q[1])) { Move-Item -LiteralPath (Join-Path $heroes $q[1]) -Destination $p -Force; Write-Host "  Restored the original $($q[0])"; $n++ }
            else { Write-Host "  No backup of $($q[0]) found - left as it is (Steam > Verify integrity of game files restores it)." -ForegroundColor Yellow }
        }
        elseif (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force; $n++ }
    }
    Remove-Item $listFile -Force
    Write-Host "  Removed $n Crusaders files." -ForegroundColor Green
    return
}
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
$done = New-Object System.Collections.Generic.List[string]; $n = 0
foreach ($e in $man) {
    $dst = Join-Path $heroes $e.out
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dst) | Out-Null
    $rec = $e.out; if ($e.bak) { $rec = $e.out + '|' + $e.bak }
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
Set-Content -LiteralPath $listFile -Value $done
Write-Host ''
Write-Host "  Done - $($done.Count) Crusaders files are installed." -ForegroundColor Green
Write-Host '  Gerald, Lucretia, Regnier and Kendal missions are now in the Co-op mission list, with Crusaders music.'
Write-Host "  Gerald's troop orders (select / move / attack) use his Crusaders voice."
Write-Host '  Every player in a Crusaders co-op game needs to run this installer.'
#PAYLOAD
H4sIAAAAAAAC/+zdW8xt7XUX9u0k5EAISXAdmySY1LhW2uBkng8oCkk+k5jgENyQAyXlYx6xwYkhdrJNKwStCu1Fb8gFQupFVfWy
veEGRXCBelepqCoXRYheVepNJS5KpVZA1dLfWHvvNde71nrWfN9MCJXcgD/vb+7XzzvHM5/DGP/xH//xub/2gVd//N//2Bd/5csf
+30f+9Tw5eEXfuFnv/j5afmFX/gDf/jH/SPPs+z7v/Kl8WO/92Nf+uXJz1w+mT//y/HkD/94/O3n/73lY78vz6rCnz83eD7Pc960
5VB1XTP2y7BMc1b2bd7mzZiPReWPTT92U1NVeTl2QzH1TbkOU1sMRZe1s0G/+GeNM33xz/75+PO/oFH/wu/dNff1jbmv75vb5kWb
Ve8MLttyXfKhapemyNahX7qxqee1aospH7xsOc/j2FddPi1NPZbV3GZ11xZ55gX7Zh3uG3x41B2D85vvm6e/b9ucP2/d5UM/Vl3d
1mWT1b25n/p5ndZmHvpqmvqur0ofJet8hm71l2veZNPcLTOLxva+tYdHfYa1r2+sTXzeuuu74vx5h7Gc86pry7ZqvUuf11nRjXk7
9+2cdVU95FN8iHz0dtbgPFRFPWdZ1c91M9R5cd/gw6PuGVzcfN4i+XnLsjxb25RT1bZj1zRjm69rVXVzW1d1ntdz22Z9M7V1n1fD
VNZNm2VlO7XDUNddl/VD3Q1Vwtqjoz7D2tc31iY+b+NkOC/nrszyeSjyJvcJBp+jHMussRLzMp+atZzmdSmnoaraeSqyJa/Lbi3y
ZRizYl7ndb1v7+FR9+ytb75unfy6Vd+dz+a2Gop+npuu7ZelKtaiWdu+LH2NYmrXZpz7oivaoWybxnvm+VLYi2Xna+TlOjWJs/no
qM+w9vWNtYmvW1R122TvDM4trG6YuyHv67yru2Xwb8Wyzq6EeWmmrp0ax2k25UXR58uad31ZL9nasGTsp8RyPjzqnsHNzedt0mdz
0b+zdhrrycFmpqdmWOe+8h18k3xthj4bi9wXKQenZVU1XeekrbppXbK57b2wl1vuW3t41GdY+/rG2sTnrZqsy86ftxiyYnXpuY3n
up/Wuq7Hqi7GrBmWuejXvqrmqlgqX6Rv5nxx2o5N1ffl1JVDn0/3DT486o7Bxc3VW6Sv3rJp3lnbOChLXk81+QDjlGfL3Ndtm/fT
0lqFfZkPU722a7f2xVznfW9/WZ9x3tWOof6+tYdHfYa1r2+sTXzenPeWnw9nzkzXrlPN3SvWvOcALV34Nvk8LmU91wtvr2rHtRhy
H6wsqrwt/M+LqW6qrOm7xO49Ouojgz+dZVee8+WTO8dVvnnO6zjXlVu/yKa2W9a6KHmvYztVJbenKfyzKOduzkYOQ+E/TT+sTVll
Y9/X1Zolvu/hUZ9h7usbc1Pft6z9+vN9VOfZ3AxFOw5ru5TLNLV9n62rf6/rIRudIsvUZWuVF95ozNelzpxDbV2sY5ePXeL2PTzq
jsXFzQd+sH/j5jubW+ZLV3Fk1zFbbKBl4AQOQ5XZR8U85uWytOPSTq6MamqKvi6GoYmoZyq8e5+IFA6P+gxzX9+Ym/rAPPmsPh9Z
Ha92XoVsc9a0nIKhq6ZhrYRPnXcaq2zuy4WHEDuxafK1c/j3hVigz8uszfKEe3V01B2L65sPXD/4wHV33sF9UTUCVXdAN2WOkmpq
ebV5JVKZypXj1y0NZ5BjWGfj2PZzkVW+XTu6Sxy1iQ98eNRnmPv6xtzUB27cDtU5OlrWsmgyW6vPe+dJ7wTxcaahqfJ8LbNiWeqO
M1+IVAuuvgA9K5ulE9fZc1WRiPYPj7pjcXvzgdsHN3Ddn3cw13XIqqmOHba09VTwbEuugF1VVkttIbZt2U+u1HpoptHx6Z7Jxm6p
mz539iRupKOjPsPc1zfmPnSgzy7WVExFO/H22taN6O16+y5vY+K7viiWouEHC9dX/nA22F5L6wrtLLxsKvI6Ef4eHnXH4v7mA/cP
dnBbnHew2Hsql6we6rUpxjzr4zgLH6/i+/HufaDVluMads2SlTMnIms4vlXOLeQo3zf38KjPMPf1jbnJHVx21faB3RH9MtXZxL8d
B6HcMLT2VLPwg2ozP8aq8+9luXKTapdp0XTZGP5gXRZDnYj4j4762OJr+OryyZ0PXFwE/Mu0ZuGo1+1UuDIEaKKWfq7KUXhTrDVs
raiWtRua3PnSrrEFha1lOS0wiSxxIx0d9Rnmvr4xN+lkFY6K8weu4k5Y+DxDNjUL7Kgdlq6ufJ3ZaoTG1P1a9VNZuinHsWvbaany
JYeyCVabPhEVHh51x+IbJ+tRkNS32/ddR0Dwuq5ZXVXuDJ7OzBGqyvAXqmLk5YX332TDmo1ZC16bF8FP5nAR+kyJC+nwqM+w9vWN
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
a+j0FPH3WCmbHvrTdsmSDdXbdslde9GVrA79POz7Wsp2cp6Nkd7nj62BeeqyCQe0o5lPJspmKHW/4JaOXNXhbWy6WZCYjp97/72T
9a+3+fi597cn9+YDJV+KcOsFoNJbaKBxEAJ4lGqS+UbGIGan2htvRp9ngZrdWQacVWost1bIspGDDiSrmRNzouTz7ZyU5XaT6+sQ
HHzEYyOpkO1PEwAbhJotloG6Fyk6Ux1dAYIG4lqLjgKkLYAJzTYn76y4mZc//6Wf/eLnp+VtFvPn3v8jn/m33/9xUptfmK9m6dM/
8/57vzg/magniX2RfL+pbdO101ZNG6ZQC0aqJ/jvB5qgU7fRjkR5W81jEDxrcaFfh5YP/UzvXm6iD7nR1Cw171ZOE+WI52MD13oI
/AwPhiirVl9rE/+EM6zKaJ0SWYQ0CqXk/3g7dag3h+cr79m+YZm8myZ9GHB5xuHPPGeK3v/iL3/+T33+l4YvnKblL/y7n/nmV69e
/a9f++rVP/d/H/jar33vE/79Q/7z3qf94y/5z2e+Jv7t/ff+W//1O+KP3+4f3/XuD/Gfz/zW00+8a3n89AfiD5/5ttMPPA2Rn/7Y
6Vf+Jx949eo/fPcr/+m/9d5v89+/Fv/uub/+z/xr9u5ff8d7f9e//u8fOP/t3/66N3/73n9Vvnr1b8Qfvu23vHr1328/8D99/atX
v+drzv/6f33jk3+NwU9v05iRb7zz/Ge/5eZ5vPh7X/hWL3Pn+X/67fef/9cfvP/8737o/vN/9OGb56f3+Y7vvP+ezXcn3v+j95//
6vfcf/7XPnbz/HfFH379469effDJPP9vH38yz+cR/v4n7o/8f37v/eff8X0Jiz755Hl8x9Ob/PwPvHr19XeefyV/8nyzqLw//t+s
7z//+23i/fvE+/9g4v1/KPFFfjjxRX408UU+lXj/H0u8/6cT7/8Tiff/ycT7/1Ti/T+beP+fTrz/z9z/jr/+c/e/4z/4Y/ef/5M/
fv/7fsefSLz/n0y8/5h4/znx/mti/j+XmP8//erVH7EbX3bGftvNGfvBf2ln7D+7e8ZenIpxqP6ep5/gfAL/a+/9tm94cgKfj4iP
fNPNBzo97775/vOf/5Ynz+OXvtnI33r/5//6t99//usfvP/8H3zo/vN/8uH7v/cj33n/effdiff/6P3nX/mexPt/LPH+H09shE8k
NsL33h/nI9+XmP9P3rfr6iDd5j9PvH+ZeP/6/jj/oL3//J/0ifn/wcT8/1Di/X848f4/ev/5X//U/ee//mOJ9/90Yv38ROL9HaS/
9SOe/86nG/9rvzZ+7gOvPvDm53/EP/7je7v/d77d9Oc/fCYcr3f/d3EK3Pzg6Q8xxme+9fY4eO9v/+VXr34gnv8VL/AfvfvN//dj
R+ubUo7W6V+/4b1/9HVP/vbJEfEN10fEldN1XslXJ8N2xX9L4or/1puZ/474w191MnzLvSvmg4md9byTYdtZ33l/nKuTYXv/jybe
/3vuP786Gbb3P3YynJ9fnQzb+38y8f7Pc7G29y8T718n3r9NvH+feP8fTLz/DyXe/4cT7/+jiff/VOL9fyzx/p9OvP9PJN7/JxMn
808lbpbPJt7/pxPv/zOJ9+di/dpn75xIr96eSK8en0jhOnz48g/X/sjtD3zkyZF15Zfc/PjTI+n/SR5J7/2h734XdXzNk6jjyan0
TfdOpXTslzqG4sdecgxtn+HbExfMB9+e528P1g/eHKz3TqXtvrw9lU4h4m/7zich4r/sU2kz5+OJ+/ITT8z8R594a+Y3vF0Of+nv
vHrvf3ZC/a57tnzfW1suf/hf/+TbH758+CM/cH+EL+T3ZyPOpn/nw7/Z7vglo3rPHf/nj2/ibzvfxO/9s298O9D/+PbmO/3Abz8v
+9MPfPS0Zr7+4lv89vN9fPqBj3/N5U++W/zbk3fLfntyXvC/5d2HeO8vsuV3P/mhd5ft9uS8oJ/+z05w0j/+8Jsre/vpd5fsxat9
982rffTm1b7n+sm7ZXvxZh+/ebNPXD+Jq/PXmt/sZXJZarC3TF5938Nl8pGHDtt3JI/G7dv8829880kvHv3ub7559Pu/5ebR+9/6
9lHqPLzcv//FB+9s6v/mQ28fPn2b3/nk+Lvzd88M2V56BG4hw2/gCLx7hH9vImT4vsT7HwvZtvf/zXXMnoRsH9zW3md+6D5icOWn
bRH0jyYi0E+ll8LZV7vzd+Gv/cMP3vpBX/fWD/qaf/F+0IfTftB7f/OPXY37ma/ffvY/YvNfefcSH3i853/Xwz3/XQ+DtO/agrTf
8BHwGLjZVuG3P/hsH3zw2T6U/rtnnQp3/u58Mtz5u/PpcOfvzifEnb87nxL37Pv4A/s+8cC+731g3/c9sO+TD+z7gQf25Q/sKxOn
4G8U+Lln0w8+sOmHHtj0ww9seneMfPN21Zyum7/sHPmnH/5Xeh5cFDW892v/5c558KlXb4147/0f+YMhQq4Y8/Z/dfrDt7173695
fHR8VzKR9oc+eZVIe+8ffv0bp/Ffgq/w5Iz44Ltf38dv/V/4iX/rVcp72Ew6IUB/70NPEKDz83duZhLrffr+T4+IJ2HHR5/84u3M
2/Mcnrz9x2/cnPNv/f+463B80/8rQHs/+GQ9/w+fuoEOnqA8p3X+0Tv4zmbLA+Q3eXj9VMKezybs+emEPT+T+B4/l17J51Tanb+7
SqdttvyJxHf5kwk7xvTv+Mqc/ru/vqb/7tc/98CmP/3Api+k/+4jX3yw4/9c+u9+/kt3NvLwK3eCmP/g9atX/8f3vzSE/M0kV3z9
4zvht29Iw9/6urc4wbuzf9sc79J825M7Cb4Ud+JNpvVb3zw//ZaPXnqI25hnNGHblB+6fvLOB7x4t++8ebfvvn5yxhDOT84YwvnJ
GUM4v2H4cT/6bb/JH/cJDX/v435j8uO+9999PI2e3snzvvdnfuDtz2ff8OTnAxl9+gN/5Jvun6lXS2I7LZ6X870NHe5Aqndvoedh
qC/N+W7v/9HE+z8PQHiHVp4OmjeP/sbHbzyXq5/4e5+4+YmX5oGvRsw/ufc7P/sDez/x5/K9n/ir5d5P/I161/Z27yf+cb/3E9/+
g/d9wDthxe//4VuH9UdvHv3FT908+s9/7ObR3/n0E0/33qv/RMI5/cnEovypvQ/72c/eH/GZTsW9T/Rz90e8YulsG+034Fb8v+1d
fXBVx3W/T1/oEySeHxJCCKE+SwIhhPQQkghWFF1ZyFiACVYEQwKCClWAPECwYjtuMtQxDnYZ4rhRE9euk2b6kdaZjjPTZDqZzrST
Tv9wnNJ0hno8rjulTduMY7fTdpxO22lCd/fu3Y97zu67933IEn7MyJbO7nv3nL2755zd/Z1zvreB60SpV923P893N2T4nTHKE9E0
zr20cMz2Uw9dYDpwk68M6aXTRA3TmSQW+eTC/MNCr4o+d9FfysnTh1XrqUbh6v3rgIL9eGd02Iz59ulOUJXMMg4SVVmae1W5cs9a
tR1fH3ba3Y8Q/2EQIcb2IMTNQ9i12DBCPDmCuamjCJHyWa8do6KtYmOEtortEdoqtBraKnQb2io2S2ir0G5oq9BxuLxTVnmPWuU9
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
STZlvmoCAA==
