# -*- coding: utf-8 -*-
# Baut das Repository-Add-on repository.kodipvflow (.NET
# System.IO.Compression, nie Compress-Archive -> Backslash-Eintraege).
# Schritt 1: repository.kodipvflow/addons.xml aus den Addon-Versionen
#            generieren (raw-URLs auf die dist-Zips im oeffentlichen Repo).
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
    $sum = @($meta.summary) | Where-Object { $_.lang -eq 'de' } | Select-Object -First 1
    if ($sum) { $summ = $sum.InnerText } else { $summ = $a.GetAttribute('name') }
    [void]$sb.AppendLine('  <addon version="' + $ver + '">')
    [void]$sb.AppendLine('    <name>' + [System.Security.SecurityElement]::Escape($a.GetAttribute('name')) + '</name>')
    [void]$sb.AppendLine('    <provider>' + [System.Security.SecurityElement]::Escape($a.GetAttribute('provider-name')) + '</provider>')
    [void]$sb.AppendLine('    <zip>' + $repoBase + '/dist/' + $id + '-' + $ver + '.zip' + '</zip>')
    [void]$sb.AppendLine('    <info>' + $repoBase + '/' + $id + '/addon.xml' + '</info>')
    [void]$sb.AppendLine('    <description>' + [System.Security.SecurityElement]::Escape($summ) + '</description>')
    [void]$sb.AppendLine('  </addon>')
}
[void]$sb.AppendLine('</addons>')
$adb = Join-Path $root 'repository.kodipvflow\addons.xml'
[System.IO.File]::WriteAllText($adb, $sb.ToString(), (New-Object System.Text.UTF8Encoding($false)))
Write-Host ('addons.xml geschrieben (' + (Get-Item $adb).Length + ' Bytes)')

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
