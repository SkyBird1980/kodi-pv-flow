# -*- coding: utf-8 -*-
# Baut das Repository-Add-on repository.kodipvflow (.NET
# System.IO.Compression, nie Compress-Archive -> Backslash-Eintraege).
# Schritt 1: repository.kodipvflow/addons.xml im Kodi-Format generieren
#            (Katalog-Eintraege betten das VOLLE Manifest ein: requires +
#            ALLE Extensions inkl. Typ-Extension - ohne Typ-Extension setzt
#            Kodi Type()==UNKNOWN und der Addon-Browser listet das Addon
#            NICHT (GenerateTypeListing in AddonsDirectory.cpp laeuft nur
#            ueber bekannte Typen) -> leere Repository-Liste) plus
#            addons.xml.sha256 als Checksumme fuer die <dir>-Definition in
#            addon.xml (Pflicht fuer den Update-Kanal).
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
    # Katalog-Eintrag = volles Manifest (requires + ALLE Extensions). Die
    # Typ-Extension (xbmc.python.pluginsource / xbmc.ui.screensaver) ist
    # Pflicht: Ohne sie listet Kodi das Addon im Browser nicht (Type()==
    # UNKNOWN wird von GenerateTypeListing uebersprungen). Die Metadata-
    # Extension (summary/description/news/assets) kommt automatisch aus der
    # echten addon.xml mit - gleiche Quelle wie im Install-Zip.
    [void]$sb.AppendLine('  <addon id="' + $id + '" name="' + [System.Security.SecurityElement]::Escape($a.GetAttribute('name')) + '" version="' + $ver + '" provider-name="' + [System.Security.SecurityElement]::Escape($a.GetAttribute('provider-name')) + '">')
    foreach ($child in @($a.ChildNodes)) {
        if ($child.NodeType -eq 'Element') {
            [void]$sb.AppendLine('    ' + $child.OuterXml)
        }
    }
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
    # Alle <assets>-Dateien (Screenshots etc.) mit in dist/<id>/: Kodi holt
    # sie fuer die Repo-Listenansicht aus <datadir>/<id>/ (Wiki: "all files
    # from the assets element").
    $ax = [xml](Get-Content -Path (Join-Path $dir 'addon.xml') -Raw -Encoding UTF8)
    $ameta = @($ax.addon.extension) | Where-Object { $_.point -eq 'xbmc.addon.metadata' } | Select-Object -First 1
    foreach ($asset in @($ameta.assets.ChildNodes)) {
        if ($asset.NodeType -eq 'Element' -and $asset.InnerText.Trim()) {
            $rel = $asset.InnerText.Trim() -replace '/', '\'
            $srcA = Join-Path $dir $rel
            if (Test-Path $srcA) {
                $dstA = Join-Path $idst $rel
                New-Item -ItemType Directory -Path (Split-Path $dstA) -Force | Out-Null
                Copy-Item -Path $srcA -Destination $dstA -Force
            } else {
                Write-Warning ('Asset fehlt, uebersprungen: ' + $srcA)
            }
        }
    }
}
Write-Host 'dist-Layout ok (Zips + Icons + Assets pro Addon)'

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
