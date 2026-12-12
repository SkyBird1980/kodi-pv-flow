# Verifikation des script.pvflow-ZIPs (v2.1.10) AUS dem ZIP-Inhalt.
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zipPath = Join-Path $PSScriptRoot 'dist\script.pvflow-2.1.10.zip'
$zip = [System.IO.Compression.ZipFile]::OpenRead($zipPath)
$entries = @($zip.Entries | ForEach-Object { $_.FullName })
Write-Output ("Eintraege: " + $entries.Count)
Write-Output ("pycache-Eintraege: " + (@($entries | Where-Object { $_ -match '__pycache__|\.pyc' }).Count))
Write-Output ("Backslash-Eintraege: " + (@($entries | Where-Object { $_ -match '\\' }).Count))
Write-Output ("Top-Prefix ok: " + (@($entries | Where-Object { -not $_.StartsWith('script.pvflow/') }).Count -eq 0))

function Read-Entry($name) {
    $e = $zip.Entries | Where-Object { $_.FullName -eq $name }
    if (-not $e) { return $null }
    $sr = New-Object System.IO.StreamReader($e.Open())
    $t = $sr.ReadToEnd(); $sr.Close(); return $t
}

$xmlText = Read-Entry 'script.pvflow/addon.xml'
[xml]$doc = $xmlText
Write-Output ("addon.xml ID: " + $doc.addon.id)
Write-Output ("addon.xml version: " + $doc.addon.version)
Write-Output ("addon.xml pluginsource: " + ($doc.addon.extension | Where-Object { $_.point -eq 'xbmc.python.pluginsource' } | ForEach-Object { $_.library }))
$bytes = [System.Text.Encoding]::UTF8.GetBytes($xmlText)
Write-Output ("addon.xml non-ascii bytes: " + (@($bytes | Where-Object { $_ -gt 127 }).Count))

$pv = Read-Entry 'script.pvflow/pvcommon.py'
Write-Output ("pvcommon VERSION 2.1.10: " + $pv.Contains("VERSION = '2.1.10'"))
Write-Output ("pvcommon ADDON_ID script.pvflow: " + $pv.Contains('script.pvflow'))

$ep = Read-Entry 'script.pvflow/addon.py'
# v2.1.6: Skript-Addon-Teile muessen erhalten sein
Write-Output ("addon.py PVFlowDialog-Klasse: " + $ep.Contains('class PVFlowDialog'))
Write-Output ("addon.py main.xml-Fenster: " + $ep.Contains("PVFlowDialog('main.xml'"))
Write-Output ("addon.py Close-ID 390: " + $ep.Contains('CID_CLOSE_BUTTON = 390'))
Write-Output ("addon.py CID_MOON=350: " + $ep.Contains('CID_MOON = 350'))
Write-Output ("addon.py Return-Helper argv-Scan: " + $ep.Contains('_return_target_from_argv'))
Write-Output ("addon.py Marker-Datei special://temp: " + $ep.Contains('special://temp/'))
Write-Output ("addon.py ReplaceWindow: " + $ep.Contains('ReplaceWindow('))
# v2.1.6: Animations-Szene (Screensaver-Paritaet)
Write-Output ("addon.py import scene: " + $ep.Contains('import scene'))
Write-Output ("addon.py ANIM_TICK: " + $ep.Contains('ANIM_TICK'))
Write-Output ("addon.py debug_show_all: " + $ep.Contains('debug_show_all'))
# Alle vier PV-Pfeile amber (Card-Paritaet); v2.1.8: PV3 = ld_amber
Write-Output ("addon.py PV1=rd_amber: " + $ep.Contains("CID_ARROW_PV_OST: ('rd_amber'"))
Write-Output ("addon.py PV2=ld_amber: " + $ep.Contains("CID_ARROW_PV_WEST: ('ld_amber'"))
Write-Output ("addon.py PV3=ld_amber: " + $ep.Contains("CID_ARROW_PV3: ('ld_amber'"))
Write-Output ("addon.py PV4=u_amber: " + $ep.Contains("CID_ARROW_PV4: ('u_amber'"))
# Screensaver-Rueckstaende duerfen NICHT drin sein
Write-Output ("addon.py KEIN PVFlowScreensaver: " + (-not $ep.Contains('PVFlowScreensaver')))
Write-Output ("addon.py KEIN screensaver.xml: " + (-not $ep.Contains('screensaver.xml')))
Write-Output ("addon.py KEIN [pvflow-ss]: " + (-not $ep.Contains('[pvflow-ss]')))

$st = Read-Entry 'script.pvflow/resources/settings.xml'
Write-Output ("settings category PV 1: " + $st.Contains('<category label="PV 1">'))
Write-Output ("settings KEIN PV Ost: " + (-not $st.Contains('<category label="PV Ost">')))
Write-Output ("settings show_pv3: " + $st.Contains('show_pv3'))
Write-Output ("settings show_pv4: " + $st.Contains('show_pv4'))
Write-Output ("settings lbl_pv3_kwp: " + $st.Contains('lbl_pv3_kwp'))
Write-Output ("settings lbl_pv4_kwp: " + $st.Contains('lbl_pv4_kwp'))

foreach ($res in @('1080p', '720p')) {
    $x = Read-Entry ("script.pvflow/resources/skins/DefaultSkin/" + $res + "/main.xml")
    [xml]$xd = $x
    Write-Output ($res + ": XML gueltig=" + ($null -ne $xd.window) + " dialog=" + ($xd.window.type -eq 'dialog'))
    # Ost/West-Controls (jetzt PV1/PV2) muessen da sein
    $hasOst = $x.Contains('id="400"') -and $x.Contains('id="401"') -and $x.Contains('id="402"') -and $x.Contains('id="490"')
    $hasWest = $x.Contains('id="410"') -and $x.Contains('id="411"') -and $x.Contains('id="412"') -and $x.Contains('id="491"')
    # Duplikat-Controls muessen ENTFERNT sein
    $noDup1 = -not ($x.Contains('id="406"') -or $x.Contains('id="407"') -or $x.Contains('id="408"') -or $x.Contains('id="409"'))
    $noDup2 = -not ($x.Contains('id="416"') -or $x.Contains('id="417"') -or $x.Contains('id="418"') -or $x.Contains('id="419"'))
    $noDupArrows = -not ($x.Contains('id="513"') -or $x.Contains('id="514"'))
    # PV3/PV4 muessen da sein
    $hasPv3 = $x.Contains('id="435"') -and $x.Contains('id="436"') -and $x.Contains('id="437"') -and $x.Contains('id="438"')
    $hasPv4 = $x.Contains('id="475"') -and $x.Contains('id="476"') -and $x.Contains('id="477"') -and $x.Contains('id="478"')
    $hasPv34Arrows = $x.Contains('id="515"') -and $x.Contains('id="516"')
    # Altreste muessen weg sein
    $noOld = -not ($x.Contains('id="403"') -or $x.Contains('id="404"') -or $x.Contains('id="405"') -or $x.Contains('id="480"'))
    # v2.1.4: statische Pfeil-Texturen zeigen auf existierende _p0-Frames.
    $amberStatic = $x.Contains('arrow_rd_amber_p0.png') -and $x.Contains('arrow_ld_amber_p0.png') -and $x.Contains('arrow_u_amber_p0.png')
    $noDeadTex = -not ($x.Contains('>arrow_d_amber.png<') -or $x.Contains('>arrow_u_amber.png<'))
    # v2.1.8: Mond-Control 350 (moon.png) muss NACH den Sternen (347) stehen
    $i347 = $x.IndexOf('id="347"')
    $i350 = $x.IndexOf('id="350"')
    $mondVorSterne = ($i350 -gt 0) -and ($i347 -gt 0) -and ($i350 -gt $i347)
    $hatMondTex = $x.Contains('moon.png')
    # v2.1.8: Nacht-Banner (301) muss VOR den Sternen (330) stehen
    $i301 = $x.IndexOf('id="301"')
    $i330 = $x.IndexOf('id="330"')
    $bannerHinterSterne = ($i301 -gt 0) -and ($i330 -gt 0) -and ($i301 -lt $i330)
    # v2.1.8: PV2/PV3-Boxen getauscht. PV2 (491) bei L=29.556, PV3 (435) bei L=47.778.
    $m491 = [regex]::Match($x, 'id="491">\s*<left>([\d.]+)%')
    $m435 = [regex]::Match($x, 'id="435">\s*<left>([\d.]+)%')
    $pvSwapOk = ($m491.Success -and [double]$m491.Groups[1].Value -eq 29.556) -and
                ($m435.Success -and [double]$m435.Groups[1].Value -eq 47.778)
    # v2.1.8: Pfeil 501 bei L=35.4, Pfeil 515 bei L=46.0
    $m501 = [regex]::Match($x, 'id="501">\s*<left>([\d.]+)%')
    $m515 = [regex]::Match($x, 'id="515">\s*<left>([\d.]+)%')
    $pfeil501Ok = ($m501.Success -and [double]$m501.Groups[1].Value -eq 35.4)
    $pfeil515Ok = ($m515.Success -and [double]$m515.Groups[1].Value -eq 46.0)
    # v2.1.8: Pfeil 515 nutzt ld_amber (nicht d_amber)
    $m515tex = [regex]::Match($x, 'id="515">.*?<texture>arrow_(\w+?)_p0\.png', 'Singleline')
    $pfeil515TexOk = ($m515tex.Success -and $m515tex.Groups[1].Value -eq 'ld_amber')
    # v2.1.6: Close-Button ID 390 (Beenden).
    $hasClose390 = $x.Contains('id="390"') -and $x.Contains('Beenden')
    $btn330Weg = -not [regex]::IsMatch($x, 'type="button"[^>]*id="330"') -and -not [regex]::IsMatch($x, 'id="330"[^>]*type="button"')
    $stern330Da = $x.Contains('star_3.png')
    # v2.1.7: Close-Button bei L=80% (nicht mehr 88.5%, Kollision Uhr).
    $m390 = [regex]::Match($x, 'id="390">\s*<left>([\d.]+)%</left>')
    $button390Ok = ($m390.Success) -and ([double]$m390.Groups[1].Value -eq 80.0)
    # v2.1.9: Mond-Control 350 an alter Position (Banner-Mitte 959,66).
    $m350 = [regex]::Match($x, 'id="350">\s*<left>([\d.]+)%</left><top>([\d.]+)%</top><width>([\d.]+)%</width><height>([\d.]+)%')
    $mondPosOk = $m350.Success -and
                 [double]$m350.Groups[1].Value -eq 46.823 -and
                 [double]$m350.Groups[2].Value -eq 0.556 -and
                 [double]$m350.Groups[3].Value -eq 6.25 -and
                 [double]$m350.Groups[4].Value -eq 11.111
    # v2.1.10: Stern 339 (lag im Mond) muss ENTFERNT sein.
    $kein339 = -not ($x.Contains('id="339"'))
    Write-Output ($res + ": Ost=" + $hasOst + " West=" + $hasWest + " keinDup1=" + $noDup1 + " keinDup2=" + $noDup2 + " keinDupPfeil=" + $noDupArrows + " pv3=" + $hasPv3 + " pv4=" + $hasPv4 + " pv34Pfeile=" + $hasPv34Arrows + " keineAltreste=" + $noOld + " amberStatic=" + $amberStatic + " keineDeadTex=" + $noDeadTex + " mondVorSterne=" + $mondVorSterne + " mondTex=" + $hatMondTex + " bannerHinterSterne=" + $bannerHinterSterne + " pvSwap=" + $pvSwapOk + " pfeil501=" + $pfeil501Ok + " pfeil515=" + $pfeil515Ok + " pfeil515Tex=" + $pfeil515TexOk + " close390=" + $hasClose390 + " button330Weg=" + $btn330Weg + " stern330Da=" + $stern330Da + " button390bei80=" + $button390Ok + " mondPos=" + $mondPosOk + " kein339=" + $kein339)
}

Write-Output ("moon.png da: " + [bool]($entries -contains 'script.pvflow/resources/skins/DefaultSkin/media/moon.png'))
Write-Output ("arrow_d_amber_p0 da: " + [bool]($entries -contains 'script.pvflow/resources/skins/DefaultSkin/media/arrow_d_amber_p0.png'))
Write-Output ("arrow_ld_amber_p0 da: " + [bool]($entries -contains 'script.pvflow/resources/skins/DefaultSkin/media/arrow_ld_amber_p0.png'))
Write-Output ("scene.py da: " + [bool]($entries -contains 'script.pvflow/scene.py'))
Write-Output ("test_scene.py da: " + [bool]($entries -contains 'script.pvflow/test_scene.py'))
Write-Output ("test_scene_entry.py da: " + [bool]($entries -contains 'script.pvflow/test_scene_entry.py'))
Write-Output ("icon.png da: " + [bool]($entries -contains 'script.pvflow/icon.png'))
Write-Output ("LICENSE.txt da: " + [bool]($entries -contains 'script.pvflow/LICENSE.txt'))

# v2.1.9: Bild-Bytes aus dem ZIP pruefen (MD5-Vergleich ZIP gegen Repo).
function Entry-MD5($name) {
    $e = $zip.Entries | Where-Object { $_.FullName -eq $name }
    if (-not $e) { return $null }
    $ms = New-Object System.IO.MemoryStream
    $s = $e.Open(); $s.CopyTo($ms); $s.Close()
    return ([System.BitConverter]::ToString((New-Object Security.Cryptography.MD5CryptoServiceProvider).ComputeHash($ms.ToArray())) -replace '-', '')
}
$md5Banner = Entry-MD5 'script.pvflow/resources/skins/DefaultSkin/media/banner_night.png'
$md5Moon = Entry-MD5 'script.pvflow/resources/skins/DefaultSkin/media/moon.png'
$refBanner = (Get-FileHash 'script.pvflow\resources\skins\DefaultSkin\media\banner_night.png' -Algorithm MD5).Hash
$refMoon = (Get-FileHash 'script.pvflow\resources\skins\DefaultSkin\media\moon.png' -Algorithm MD5).Hash
Write-Output ("banner_night.png ZIP==Repo: " + ($md5Banner -eq $refBanner))
Write-Output ("moon.png ZIP==Repo: " + ($md5Moon -eq $refMoon))
$zip.Dispose()