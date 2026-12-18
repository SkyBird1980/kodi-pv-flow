# System-Prompt: Änderungen an den PV-Flow-Kodi-Addons

> Diese Datei enthält die verbindlichen Regeln für Änderungen an den beiden
> Kodi-Addons in diesem Repo. Vor der ersten Änderung einer neuen Session
> vollständig lesen — danach die Pitfall-Liste abarbeiten. Das HA-Card-Pendant
> (pv-flow-card) hat eine eigene PROMPT.md; die Card ist die Referenz für
> Feature-Parität.

## Was sind die beiden Addons?

- **script.pvflow** — Vollbild-Overlay (Skin 1080p/720p): PV-Flussdiagramm
  (Netz, WR, Haushalt, Speicher, Wärmepumpe, EV-Ladung, …) mit Pfeilen und
  Werten in W/kWh.
- **screensaver.pvflow** — dasselbe Design als Bildschirmschoner, liest
  dieselben HA-Entitäten.

Beide Addons holen Daten von einer Home-Assistant-Instanz (Long-Lived-Token in
den Settings) und müssen sich identisch verhalten — **Feature-Parität ist das
Versprechen aus dem README**.

## Repo-Struktur

```
PROMPT.md             diese Datei (verbindliche Regeln + Pitfalls)
script.pvflow/        Overlay-Addon (addon.py, pvcommon.py, Settings, Skin-XMLs)
screensaver.pvflow/   Screensaver-Addon (entrypoint.py, pvcommon.py, …)
repository.kodipvflow/ Kodi-Repository-Add-on (Update-Kanal fuer beide Addons)
dist/                 gebaute Zips (seit 2.0.0 im Repo versioniert):
                      Addon-Zips unter dist/<id>/<id>-<ver>.zip (+ icon.png
                      fuer die Repo-Listenansicht), Repo-Add-on-Zip flach
build_zip_script.ps1  baut dist/script.pvflow/script.pvflow-<ver>.zip,
                      Version aus pvcommon.py
build_zip.ps1         baut dist/screensaver.pvflow/screensaver.pvflow-<ver>.zip
                      (analog)
build_repo.ps1        baut repository.kodipvflow-ZIP + generiert addons.xml
                      (+ addons.xml.sha256, pflegt das dist-Layout)
verify_zip*.ps1       Zip-Prüfung (Struktur, CRC)
```

Jedes Addon ist **selbstständig**: `scene.py`, `chart.py` und `pvcommon.py` werden
pro Addon-Verzeichnis **kopiert** (nicht add-on-übergreifend importiert), damit
jedes unabhängig installierbar bleibt. Extension Points unterscheiden sich:
script.pvflow = `xbmc.python.pluginsource` (executable, mit Plugin-Start und
Rückkehr-Helper); screensaver.pvflow = `xbmc.ui.screensaver`
(`library="entrypoint.py"`, kein Start-Attribut).

Pro Addon: `changelog.txt` (deutsch, neueste Version zuerst),
`test_scene_entry.py` (Testsuite, als Subprozess ausführen),
`resources/settings.xml`, `resources/skins/DefaultSkin/<1080p|720p>/*.xml`.

## Verbindliche Regeln

1. **Feature-Parität**: jede funktionale Änderung geht in **beide** Addons
   (Settings, Skin-XMLs in beiden Auflösungen, pvcommon, Tests). Einseitige
   Änderungen brechen das README-Versprechen still mit.
2. **Versionierung — bei jeder Änderung bumpen, 4 Stellen pro Addon:**
   `pvcommon.py` (`VERSION`), `addon.xml` (`version`), `changelog.txt`
   (Eintrag mit Datum), README (Versionstabelle). Der Zip-Name wird automatisch
   aus `pvcommon.py` abgeleitet — Zips niemals von Hand benennen.
   Doc-only-Änderungen (Doku, README, PROMPT.md) sind ausgenommen: commit + push
   genügt, kein Bump, kein Release — analog zur Card.
3. **Settings-Typen**: Kodi kennt nur die Typen aus `CGUISettingType`
   (`text`, `bool`, `select`, `number`, `slider`, …). **`float` gibt es nicht**
   — es bricht die Installation mit "Could not find matching conversion
   function for float" ab. Für Dezimateingaben `text` + Parsing verwenden.
4. **Label-Semantik**: leeres `lbl_*` = Standardtext (sprachabhängig); `AUS` =
   Funktion/Label aus; jeder andere Text = Überschreibung.
5. **Batteriemodell** (Direktive Stefan, 17./18.12.): Speicher-Label
   (`lbl_batt_name`) und Speicherkapazität (`batt_capacity_kwh`) sind
   eigenständige Optionen; die Entität für die aktuelle Speicherenergie (kWh)
   (`ent_batt_kwh`) ist **optional — leer = SoC × Kapazität**. Keine
   Default-Werte ins Kapazitätsfeld schreiben: "Der Benutzer soll keine
   Fehlbenennung durchführen können, indem er nicht die Speicherkapazität
   einträgt."
6. **Sprache**: das Setting `language` (Deutsch/English) übersetzt alle
   Anzeigetexte und schaltet das Zahlenformat um — 1:1 nach dem `PVC_I18N`
   der HA-Card (`lang_of`, `tr`, `fmt_dec`, `format_watt`, `format_kwh`).
   Vorrang: manuelles Label > Sprach-Default.
7. **Rückkehr-Helper nur aus der URL**: der Helper erkennt seinen Modus
   ausschließlich über `return-<id>` in `sys.argv` (Plugin-URL). Die
   Marker-Datei ist **keine** Start-Quelle — ein Normal-Start weniger als
   60 s nach dem letzten Beenden wurde früher in die Helper-Schiene gekapert
   (Feldbeleg 14:16: 8× 'active modal dialogs', Addon öffnete nicht). Der
   Helper räumt den Marker beim Start weg.
8. **Control-Zugriff mit Vorfilter**: `getControl(<unbekannte id>)` schreibt
   `Non-Existent Control <id>` **aus C++** ins Log — in Python nicht
   unterdrückbar (weder try/except noch isVisible()-Probe). `_ctrl()`
   filtert deshalb gegen `_scan_skin_cids()` (Vereinigung aller `id="\d+"`
   aus den mitgelieferten Skin-XMLs, Muster `*/*.xml` — der Screensaver
   shippt `screensaver.xml`, nicht `main.xml`). Fehlende IDs (339, 422, 466,
   467) werden respektiert — **keine blinden Skin-Änderungen** zu deren
   "Fix".
9. **Pfade und Temp-Dateien**: `xbmcvfs.translatePath` verwenden
   (`xbmc.translatePath` gibt es in Kodi 22 nicht mehr → 'Marker-Pad nicht
   ermittelbar'). Temp-Dateien nur in `special://temp/`. **Niemals direkt in
   Addon-Datenverzeichnisse schreiben** — die NAS-Rückschreibcache hat nach
   Kopien veraltete Dateien hinterlassen und Installationsfehler verursacht.
10. **Encoding**: UTF-8 mit CRLF (Code, XMLs, Doku); `pvcommon.py` reines
    ASCII. Kein BOM in Python-Dateien.
11. **Git-Identität** (repo-lokal setzen): `SkyBird1980
    <4501443+SkyBird1980@users.noreply.github.com>`.
12. **Outbound-Gates**: Commit, Push, Tag, Release **erst nach explizitem OK
    von Stefan**. Lokale Arbeit (Edits, Tests, Zips, Release-Notes-Entwurf)
    läuft ohne Rückfrage. Die Installation auf seinen Geräten ist **seine**
    Aufgabe — das Kopieren der Zips nach `Z:` (mit Hash-Abgleich) ist ok.
13. **Versionen nie aus dem Gedächtnis**: vor jedem Release
    `gh release list -R SkyBird1980/kodi-pv-flow -L 3` + `git log
    --oneline -5`; der Clone kann hinten liegen → pullen.
14. **Kein Branding ohne Erlaubnis**: der 'Made with Hermes'-Footer (🦞) oder
   ähnliches nie in Git-Inhalte ohne explizites OK. Der bestehende
    KI-Hinweis (Changelog-Kopf) bleibt, wie er ist.
15. **Repository-Add-on** (`repository.kodipvflow/`) ist der Update-Kanal
    fuer beide Addons. `addons.xml` und `addons.xml.sha256` werden NUR per
    `build_repo.ps1` generiert (nie von Hand pflegen) und bei jedem Addon-
    Release mitcommittet, damit Kodi Updates erkennt. Feste Vorgaben:
    `<dir>`-Definition im Extension-Point (info/checksum/datadir, ohne
    min/maxversion), Katalog-Eintraege in addons.xml betten das VOLLE
    Manifest ein (requires + ALLE Extensions inkl. Typ-Extension — ohne
    sie listet der Browser leer, siehe Pitfalls), Addon-Zips unter
    `dist/<id>/<id>-<ver>.zip`, Icons fuer die Repository-Listenansicht
    unter `dist/<id>/icon.png`. Das Repository-Add-on selbst bekommt nur
    bei Strukturänderungen einen eigenen Version-Bump.

## Pitfalls (aus Hard-Erfahrung)

- **Marker-Kaper** (v2.2.1 → v2.2.2): eine überlebende Marker-Datei
  schickte den nächsten Normal-Start in die Helper-Schiene. Log-Signatur:
  `return-helper: Marker erkannt` direkt nach normalem `argv` (Modus `'1'`),
  dann 8× `Activate of window '10000' refused because there are active modal
  dialogs`. Regel 7 ist der Fix — keinen Marker-Fallback wieder einführen.
- **Non-Existent-Control-Spam** (v2.2.0 → v2.2.1): die Meldung kommt aus der
  C++-Python-Bindung von Kodi (Format `Non-Existent Control %d`, in
  `kodi.exe` nachweisbar). Ein `isVisible()`-Probeaufruf hilft **nicht**.
  Nur der statische ID-Vorfilter (Regel 8) stellt ab.
- **Settings-Typ `float`** (Installationsfehler v2.2.0): Abbruch mit
  `Unable to load ... addon.xml`. Siehe Regel 3.
- **NAS-Rückschreibcache** (Installationsfehler 12:43): Source == `dist/`
  beweist nichts über die installierte Datei. Nach jeder Kopie den SHA256
  des Ziels erneut lesen.
- **Patch-Anker**: niemals wörtlich aus komprimierten/verloren gegangenen
  Zusammenfassungen übernehmen (maskierte `***`, gekürzte Tool-Ausgaben) —
  vorher die exakten Bytes aus der Datei dumpen; Alles-oder-nichts-Schreiben.
- **Testläufe**: Kernel-Warnung 'Edited on disk after this kernel imported
  it' → beide Suiten als Subprozesse mit frischen Importen laufen lassen.
- **`GetDirectory(plugin://...)`-Fehler** um Addon-Starts herum: harmlos,
  kein Handlungsbedarf.
- **Negativer CDN-Cache auf Raw-URLs** (18.12.): Eine Sonde auf eine noch nicht
  committete `raw.githubusercontent.com/.../main/...`-URL **vor** dem Push erzeugt
  einen negativen Fastly-Cache-Eintrag, der genau diese URL stundenlang mit 404
  belegt (`X-Cache: HIT`), obwohl die Datei nach dem Push per SHA- und
  `refs/heads`-URL eindeutig live ist (200). Fixes: alle generierten Raw-URLs in
  `refs/heads/main`-Form schreiben und keine Pre-Push-Sondes auf noch nicht
  existierende Pfade machen.
- **Repository-Add-on altes Schema** (18.12.): Kodi 21+ verlangt die `<dir>`-
  Definition im Repository-Extension-Point (`<dir>` umschließt `<info>`,
  `<checksum>`, `<datadir>`) — altes Schema (`<info>` direkt unter extension)
  fliegt raus mit "uses old schema definition ... use <dir> definitions" plus
  "does not have any directory matching <xbmc.addon-Version>". Drei versteckte
  Pflichten dazu (verifiziert gegen xbmc-Master: Repository.cpp,
  AddonInfoBuilder.cpp, RepositoryUpdater.cpp): (1) `<checksum>` ist Pflicht —
  ohne ihn ueberspringt `FetchIfChanged` das Verzeichnis und das Repository
  liefert KEINE Addons. Datei-Inhalt = sha256 der AUSGELIEFERTEN addons.xml-
  Bytes: Git normalisiert CRLF→LF und GitHub Raw liefert LF-Blobs, also über
  die LF-Bytes hashen, nicht über die CRLF-Worktree-Bytes. `verify`-Attribut
  weglassen: ohne es ist der Digest nur ein Change-Detection-Token; mit
  `verify="sha256"` vergleicht Kodi jeden Abruf 1:1 gegen die geladenen Bytes
  — jede Abweichung (z. B. Zeilenende-Drift) kostet dann den gesamten Index
  ("index has wrong digest"); (2) addons.xml-Eintraege
  brauchen `id`/`name`/`version`/`provider-name` als ATTRIBUTE —
  `<name>`/`<zip>`/`<info>`-Kindelemente werden ignoriert und ein Eintrag
  ohne `id` abgelehnt; (2b) **Katalog-Eintraege muessen das volle Manifest
  inkl. Typ-Extension einbetten** (`xbmc.python.pluginsource` /
  `xbmc.ui.screensaver` + `<requires>`): ohne Typ-Extension setzt Kodi
  `Type()==UNKNOWN`, und der Addon-Browser listet das Addon nie
  (GenerateTypeListing laeuft nur ueber bekannte Typen) → leere
  Repository-Liste, obwohl DB/Checksumme/Datadir einwandfrei sind
  (Bug 18.12., behoben in build_repo.ps1); (3) Zips werden als `<datadir>/<id>/<id>-<version>.zip`
  aufgelöst — flaches dist-Layout bedeutet Install-404; Icons der
  Repository-Listenansicht kommen aus `<datadir>/<id>/icon.png` (deshalb je
  Eintrag `<assets><icon>icon.png</icon></assets>`).

## Arbeitsweise

- Datei vollständig lesen, Verständnis bestätigen, dann **kleine, gezielte
  Änderungen** (kein Komplett-Rewrite ohne Grund).
- Nach jeder Codeänderung: `py_compile` über alle berührten Python-Dateien +
  **beide** Testsuiten (`python test_scene_entry.py`, als Subprozess) — erst
  grün, dann bauen.
- Build: `powershell -NoProfile -ExecutionPolicy Bypass -File build_zip_script.ps1`
  und `build_zip.ps1` — .NET `System.IO.Compression` (**nie**
  `Compress-Archive`). Ausgeschlossen: `__pycache__`, `*.pyc`, `*.pyo` und
  die Einmal-Skripte (`remove_old_controls.py`, `remove_dup_controls.py`,
  `fix_pv_positions.py`, `fix_arrow_tex.py`).
- Zip-Verifikation: `zipfile.testzip()` + Inhalts-Asserts (Versionsstring in
  `addon.xml`/`pvcommon.py`, Vorhandensein des Fix-Codes) + SHA256; dann Kopie
  nach `Z:` und Hash-gegenlesung am Ziel.
- Doku auf Deutsch; Blöcke/Funktionen referenzieren, **niemals
  Zeilennummern** (sie driften).

## Release-Workflow

1. `build_repo.ps1` ausfuehren: generiert `repository.kodipvflow/addons.xml`
   + `addons.xml.sha256` und pflegt das dist-Layout (bei jedem Addon-Release
   mitcommitten; das Repository-Add-on-Zip selbst nur bei Strukturänderung
   neu bauen).
2. Commit (Identität nach Regel 11) → Push `main`.
3. Pro Addon ein Tag: `script-v<ver>` und `screensaver-v<ver>` (annotated),
   Tags pushen. **Vor dem Tag prüfen**, dass der Release-Commit den
   Version-Bump tatsächlich enthält — der Tag muss auf dem finalen Code
   zeigen.
4. `gh release create` **außerhalb des Clones** aufrufen (gh im Repo-
   Verzeichnis kann fehlschlagen — Git-Binär-Konflikt; wer im Clone
   bleiben will: explizites `--repo`/`-R` angeben, das umgeht den Fehler):
   `gh release create script-v<ver> --repo SkyBird1980/kodi-pv-flow --title "script.pvflow v<ver>" --notes-file <notes> dist/script.pvflow/script.pvflow-<ver>.zip`
   — analog für den Screensaver. Ein Release pro Addon.
5. Release-Notes: kumulativ seit dem letzten Release, wenn mehrere
   Fix-Runden einen Commit teilen; deutsch. Changelog-Einträge ebenso
   (neueste Version zuerst).

**Repository-Add-on-Release** (eigene Schiene, nur bei Strukturänderungen
des Repo-Add-ons — kein changelog.txt, kein Versions-Bump je Addon-Release):
Tag `repository-v<ver>` (annotated) auf dem Struktur-Commit, dann
`gh release create repository-v<ver> --repo SkyBird1980/kodi-pv-flow
--title "repository.kodipvflow v<ver>" --notes-file <notes>
dist/repository.kodipvflow-<ver>.zip`. Erster Release: `repository-v1.1.0`
(18.12.2026, `<dir>`-Schema-Fix).

## Abgleich mit der HA-Card

Im Zweifel über Verhalten, Texte oder Schwellwerte: in `pv-flow-card`
schauen (die Card ist die Referenz; ihre PROMPT.md gilt für Card-Änderungen).
I18N-Katalog (`PVC_I18N`), Batteriemodell und Pfeil-Logik sind bewusst
parity-gehalten.
