# -*- coding: utf-8 -*-
# Baut das Repository-Add-on repository.kodipvflow (.NET
# System.IO.Compression, nie Compress-Archive -> Backslash-Eintraege).
# Schritt 1: repository.kodipvflow/addons.xml im Kodi-Format generieren
#            (id/name/version/provider-name als Attribute + Metadata-
#            Extension mit summary/description/assets; <zip>/<info>-Kinder
#            ignoriert Kodi) plus addons.xml.sha256 als Checksumme fuer die
#            <dir>-Definition in addon.xml (Pflicht fuer den Update-Kanal).
# Schritt 1b: dist-Layout sicherstellen: Kodi laedt Addon-Zips als
#             <datadir>/<id>/<id>-<ver>.zip, Icons als <datadir>/<id>/icon.png.
# Schritt 2: dist/repository.kodipvflow-<ver>.zip bauen
#            (Prefix repository.kodipvflow/, Vorwaerts-Slashes).
# Bei jedem Addon-Release ausfuehren, damit addons.xml current bleibt.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

$root = $PSScriptRoot
$repoBase = 'https://raw.githubusercontent.com/SkyBird1980/kodi-pv-flow/refs/heads/main'
$addonIds = @('script.pvflow', 'screensaver.pvflow')

function Get-PvVer([string]$dir) {
    (Select-String -Path (Join-Path $dir 'pvcommon.py') -Pattern "VERSION = '([^']+)'").Matches[0].Groups[1].Value
}

# --- 1) addons.xml generieren ---
$sb = New-Object System.Text.StringBuilder
[void]$sb.AppendLine('<?xml version="1.0" encoding="UTF-8"?>')
[void]$sb.AppendLine('<addons>')
foreach ($id in $addonIds) {
    $dir = Join-Path $root $id
    $ver = Get-PvVer $dir
    $x = [xml](Get-Content -Path (Join-Path $dir 'addon.xml') -Raw -Encoding UTF8)
    $a = $x.addon
    if ($a.GetAttribute('id') -ne $id) { throw ("addon.xml id '" + $a.GetAttribute('id') + "' != '" + $id + "'") }
    $xmlVer = $a.GetAttribute('version')
    if ($xmlVer -ne $ver) { throw ("Versions-Mismatch " + $id + ": pvcommon.py=" + $ver + ", addon.xml=" + $xmlVer) }
    $meta = @($a.extension) | Where-Object { $_.point -eq 'xbmc.addon.metadata' } | Select-Object -First 1
    # Kodi erwartet id/name/version/provider-name als Attribute; summary/
    # description/assets stehen in der Metadata-Extension (Repo-Listenansicht).
    [void]$sb.AppendLine('  <addon id="' + $id + '" name="' + [System.Security.SecurityElement]::Escape($a.GetAttribute('name')) + '" version="' + $ver + '" provider-name="' + [System.Security.SecurityElement]::Escape($a.GetAttribute('provider-name')) + '">')
    [void]$sb.AppendLine('    <extension point="xbmc.addon.metadata">')
    foreach ($s in @($meta.summary | Where-Object { $_ })) {
        $lg = $s.GetAttribute('lang')
        if ($lg) { [void]$sb.AppendLine('      <summary lang="' + $lg + '">' + [System.Security.SecurityElement]::Escape($s.InnerText) + '</summary>') }
        else { [void]$sb.AppendLine('      <summary>' + [System.Security.SecurityElement]::Escape($s.InnerText) + '</summary>') }
    }
    foreach ($d in @($meta.description | Where-Object { $_ })) {
        $lg = $d.GetAttribute('lang')
        if ($lg) { [void]$sb.AppendLine('      <description lang="' + $lg + '">' + [System.Security.SecurityElement]::Escape($d.InnerText) + '</description>') }
        else { [void]$sb.AppendLine('      <description>' + [System.Security.SecurityElement]::Escape($d.InnerText) + '</description>') }
    }
    [void]$sb.AppendLine('      <assets>')
    [void]$sb.AppendLine('        <icon>icon.png</icon>')
    [void]$sb.AppendLine('      </assets>')
    [void]$sb.AppendLine('    </extension>')
    [void]$sb.AppendLine('  </addon>')
}
[void]$sb.AppendLine('</addons>')
$adb = Join-Path $root 'repository.kodipvflow\addons.xml'
[System.IO.File]::WriteAllText($adb, $sb.ToString(), (New-Object System.Text.UTF8Encoding($false)))
Write-Host ('addons.xml geschrieben (' + (Get-Item $adb).Length + ' Bytes)')

# Checksumme fuer die <dir>-Definition: Ohne <checksum> in addon.xml
# ueberspringt Kodi das Verzeichnis (Repository.cpp FetchIfChanged) und
# liefert KEINE Addons. verify-Attribut bewusst nicht gesetzt -> der
# Digest ist nur ein Change-Detection-Token. Hash-Quelle: die LF-
# normalisierten Bytes (was Git committet und GitHub Raw ausliefert),
# nicht die CRLF-Worktree-Bytes - bei kuenftigem verify="sha256"
# vergleicht Kodi die geladenen Bytes 1:1 ("index has wrong digest").
$adbLf = [System.IO.File]::ReadAllText($adb) -replace "`r`n", "`n"
$sha = [System.Security.Cryptography.SHA256]::Create()
$shaHex = -join ($sha.ComputeHash([System.Text.Encoding]::UTF8.GetBytes($adbLf)) | ForEach-Object { $_.ToString('x2') })
$sha.Dispose()
$shaFile = Join-Path $root 'repository.kodipvflow\addons.xml.sha256'
[System.IO.File]::WriteAllText($shaFile, $shaHex + "`n", (New-Object System.Text.UTF8Encoding($false)))
Write-Host ('addons.xml.sha256: ' + $shaHex)

# --- 1b) dist-Layout fuer den Update-Kanal ---
# Kodi laedt Addon-Zips als <datadir>/<id>/<id>-<ver>.zip und Repo-Listen-
# Icons als <datadir>/<id>/icon.png (AddonInfoBuilder.cpp). Fehlende Zips
# waeren Install-404s.
foreach ($id in $addonIds) {
    $dir = Join-Path $root $id
    $ver = Get-PvVer $dir
    $idst = Join-Path $root ('dist\' + $id)
    $zdst = Join-Path $idst ($id + '-' + $ver + '.zip')
    if (-not (Test-Path $zdst)) { throw ('Fehlend: ' + $zdst + ' -- zuerst build_zip fuer ' + $id + ' ausfuehren') }
    New-Item -ItemType Directory -Path $idst -Force | Out-Null
    Copy-Item -Path (Join-Path $dir 'icon.png') -Destination (Join-Path $idst 'icon.png') -Force
}
Write-Host 'dist-Layout ok (Zips + Icons pro Addon)'

# --- 2) Repository-Add-on-Zip bauen ---
$src = Join-Path $root 'repository.kodipvflow'
$rx = [xml](Get-Content -Path (Join-Path $src 'addon.xml') -Raw -Encoding UTF8)
$repVer = $rx.addon.GetAttribute('version')
$dst = Join-Path $root ('dist\repository.kodipvflow-' + $repVer + '.zip')
if (Test-Path $dst) { Remove-Item $dst -Force }
New-Item -ItemType Directory -Path (Split-Path $dst) -Force | Out-Null
$files = Get-ChildItem -Path $src -Recurse -File | Where-Object {
    $_.FullName -notmatch '__pycache__' -and $_.Extension -notin @('.pyc', '.pyo')
}
$zip = [System.IO.Compression.ZipFile]::Open($dst, [System.IO.Compression.ZipArchiveMode]::Create)
try {
    foreach ($f in $files) {
        $rel = $f.FullName.Substring($src.Length + 1) -replace '\\', '/'
        [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile(
            $zip, $f.FullName, 'repository.kodipvflow/' + $rel,
            [System.IO.Compression.CompressionLevel]::Optimal) | Out-Null
    }
} finally {
    $zip.Dispose()
}
Write-Host ('ZIP: ' + (Get-Item $dst).Length + ' Bytes  (' + $files.Count + ' Dateien, v' + $repVer + ')')
