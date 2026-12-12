# Verifikation des pvflow-ZIPs (v2.1.7) AUS dem ZIP-Inhalt.
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zipPath = Join-Path $PSScriptRoot 'dist\screensaver.pvflow-2.1.7.zip'
$zip = [System.IO.Compression.ZipFile]::OpenRead($zipPath)
$entries = @($zip.Entries | ForEach-Object { $_.FullName })
Write-Output ("Eintraege: " + $entries.Count)
Write-Output ("pycache-Eintraege: " + (@($entries | Where-Object { $_ -match '__pycache__|\.pyc' }).Count))
Write-Output ("Backslash-Eintraege: " + (@($entries | Where-Object { $_ -match '\\' }).Count))

function Read-Entry($name) {
    $e = $zip.Entries | Where-Object { $_.FullName -eq $name }
    if (-not $e) { return $null }
    $sr = New-Object System.IO.StreamReader($e.Open())
    $t = $sr.ReadToEnd(); $sr.Close(); return $t
}

$xmlText = Read-Entry 'screensaver.pvflow/addon.xml'
[xml]$doc = $xmlText
Write-Output ("addon.xml ID: " + $doc.addon.id)
Write-Output ("addon.xml version: " + $doc.addon.version)
$bytes = [System.Text.Encoding]::UTF8.GetBytes($xmlText)
Write-Output ("addon.xml non-ascii bytes: " + (@($bytes | Where-Object { $_ -gt 127 }).Count))

$pv = Read-Entry 'screensaver.pvflow/pvcommon.py'
Write-Output ("pvcommon VERSION 2.1.7: " + $pv.Contains("VERSION = '2.1.7'"))

$ep = Read-Entry 'screensaver.pvflow/entrypoint.py'
# v2.1.4: Alle vier PV-Pfeile muessen amber sein (Card-Paritaet).
Write-Output ("entrypoint PV1=rd_amber: " + $ep.Contains("CID_ARROW_PV_OST: ('rd_amber'"))
Write-Output ("entrypoint PV2=ld_amber: " + $ep.Contains("CID_ARROW_PV_WEST: ('ld_amber'"))
Write-Output ("entrypoint PV3=d_amber: " + $ep.Contains("CID_ARROW_PV3: ('d_amber'"))
Write-Output ("entrypoint PV4=u_amber: " + $ep.Contains("CID_ARROW_PV4: ('u_amber'"))
Write-Output ("entrypoint KEIN PV1=d_chg mehr: " + (-not $ep.Contains("CID_ARROW_PV_OST: ('d_chg'")))
Write-Output ("entrypoint KEIN PV2=d_exp mehr: " + (-not $ep.Contains("CID_ARROW_PV_WEST: ('d_exp'")))

$st = Read-Entry 'screensaver.pvflow/resources/settings.xml'
Write-Output ("settings category PV 1: " + $st.Contains('<category label="PV 1">'))
Write-Output ("settings KEIN PV Ost: " + (-not $st.Contains('<category label="PV Ost">')))
Write-Output ("settings show_pv3: " + $st.Contains('show_pv3'))
Write-Output ("settings show_pv4: " + $st.Contains('show_pv4'))
Write-Output ("settings lbl_pv3_kwp: " + $st.Contains('lbl_pv3_kwp'))
Write-Output ("settings lbl_pv4_kwp: " + $st.Contains('lbl_pv4_kwp'))

foreach ($res in @('1080p', '720p')) {
    $x = Read-Entry ("screensaver.pvflow/resources/skins/DefaultSkin/" + $res + "/screensaver.xml")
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
    $amberStatic = $x.Contains('arrow_rd_amber_p0.png') -and $x.Contains('arrow_ld_amber_p0.png') -and $x.Contains('arrow_d_amber_p0.png') -and $x.Contains('arrow_u_amber_p0.png')
    $noDeadTex = -not ($x.Contains('>arrow_d_amber.png<') -or $x.Contains('>arrow_u_amber.png<'))
    # v2.1.6: PV2->WR-Pfeil (501) muss unter der PV2-Box liegen (L=46.5%),
    # nicht mehr an der WR-Oberkante (L=33%).
    $m501 = [regex]::Match($x, 'id="501">\s*<left>([\d.]+)%</left><top>([\d.]+)%')
    $arrow501Ok = ($m501.Success) -and ([double]$m501.Groups[1].Value -eq 46.5) -and ([double]$m501.Groups[2].Value -eq 30.0)
    # v2.1.7: Nacht-Banner (301, enthaelt Mond) muss NACH den Sternen
    # (330-347) im Dokument stehen (Z-Ordnung = Dokumentreihenfolge).
    $i301 = $x.IndexOf('id="301"')
    $i347 = $x.IndexOf('id="347"')
    $mondVorSterne = ($i301 -gt 0) -and ($i347 -gt 0) -and ($i301 -gt $i347)
    Write-Output ($res + ": Ost=" + $hasOst + " West=" + $hasWest + " keinDup1=" + $noDup1 + " keinDup2=" + $noDup2 + " keinDupPfeil=" + $noDupArrows + " pv3=" + $hasPv3 + " pv4=" + $hasPv4 + " pv34Pfeile=" + $hasPv34Arrows + " keineAltreste=" + $noOld + " amberStatic=" + $amberStatic + " keineDeadTex=" + $noDeadTex + " pfeil501UNterPV2=" + $arrow501Ok + " mondVorSterne=" + $mondVorSterne)
}

Write-Output ("arrow_d_amber_p0 da: " + [bool]($entries -contains 'screensaver.pvflow/resources/skins/DefaultSkin/media/arrow_d_amber_p0.png'))
Write-Output ("arrow_u_amber_p3 da: " + [bool]($entries -contains 'screensaver.pvflow/resources/skins/DefaultSkin/media/arrow_u_amber_p3.png'))
$zip.Dispose()
