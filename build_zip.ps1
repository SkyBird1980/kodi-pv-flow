# -*- coding: utf-8 -*-
# Baut das Addon-ZIP mit .NET System.IO.Compression (nie Compress-Archive:
# erzeugt Backslash-Einträge -> "Unable to load zip://.../addon.xml").
# Präfix im ZIP: screensaver.pvflow/ ; ohne __pycache__ ;vorwaerts-Slashes.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

$src = Join-Path $PSScriptRoot 'screensaver.pvflow'
$ver = (Select-String -Path (Join-Path $src 'pvcommon.py') -Pattern "VERSION = '([^']+)'").Matches[0].Groups[1].Value
$dst = Join-Path $PSScriptRoot ('dist\screensaver.pvflow\screensaver.pvflow-' + $ver + '.zip')
if (Test-Path $dst) { Remove-Item $dst -Force }
New-Item -ItemType Directory -Path (Split-Path $dst) -Force | Out-Null

$files = Get-ChildItem -Path $src -Recurse -File | Where-Object {
    $_.FullName -notmatch '__pycache__' -and
    $_.Extension -notin @('.pyc', '.pyo') -and
    $_.Name -notmatch '^(remove_old_controls|remove_dup_controls|fix_pv_positions|fix_arrow_tex)\.py$'
}

$zip = [System.IO.Compression.ZipFile]::Open($dst, [System.IO.Compression.ZipArchiveMode]::Create)
try {
    foreach ($f in $files) {
        $rel = $f.FullName.Substring($src.Length + 1) -replace '\\', '/'
        $entryName = 'screensaver.pvflow/' + $rel
        [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile(
            $zip, $f.FullName, $entryName,
            [System.IO.Compression.CompressionLevel]::Optimal) | Out-Null
    }
} finally {
    $zip.Dispose()
}
Write-Host ("ZIP: " + (Get-Item $dst).Length + " Bytes  (" + $files.Count + " Dateien, v" + $ver + ")")
