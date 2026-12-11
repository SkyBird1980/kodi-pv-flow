# Prompt: Kodi-Addon „PV Energiefluss" neu erstellen

> Dieser Prompt beschreibt vollständig, wie das Addon `script.pvflow`
> (Zielstand: v2.0.12) neu erstellt werden kann — z. B. von einem KI-Agenten
> wie OpenClaw/"Zwicky". Quelle: https://github.com/SkyBird1980/kodi-pv-flow
>
> Verwandt: Der Bildschirmschoner `screensaver.pvflow` (eigenes Verzeichnis,
> eigener Prompt in `screensaver.pvflow/resources/prompt.md`) teilt sich das
> Designkonzept (Tag-/Nacht-Himmel, Sonnenbahn, Fluss-Pfeile, Batterie-
> Animation), ist aber ein eigenständiges Addon.

---

## Prompt (kopier- und einsetzbar)

Erstelle ein **Kodi-Programm-Addon** (Vollbild-Fenster) mit dem Namen
**„PV Energiefluss"** (Addon-ID `script.pvflow`, Python 3, Kodi 21+,
`xbmc.python` 3.0.0, Plattform `all`, Extension Point
`xbmc.python.pluginsource` mit `<provides>executable</provides>`).

**Zweck:** Das Addon zeigt den PV-Energiefluss aus **Home Assistant** als
Vollbild-Diagramm: PV Ost, PV West, OpenDTU Front PV, Kostal WR, Haus
(Verbrauch), Netz (KSEM) und Speicher (Batterie) mit Richtungs-Pfeilen
zwischen den Boxen. Das Design passt sich dem Sonnenstand an: Tagsüber
hellblauer Himmel mit Sonne an der aktuellen Position, nachts dunkelblauer
Himmel mit Sternen, Mond und Sonnenbahn-Bogen. Gestartet wird es wie ein
normales Programm aus dem Addon-Menü, geschlossen per Close-Button unten
rechts (oder Escape/Back).

**Autonomer Betrieb (Pflicht):** Das Addon holt seine Daten **allein** per
REST-API aus Home Assistant (`GET /api/states/<entity_id>`, Header exakt
`Authorization: Bearer <token>`); Adresse, Long-Lived-Token und
Abfrageintervall (Standard 10 s) kommen aus den Addon-Einstellungen.
**Keine** Abhängigkeit von anderen Addons, kein Hintergrund-Service, keine
State-Datei.

**Architektur:**
- `addon.xml` — Addon-Metadaten; unter `<assets>` ein `<icon>` eintragen;
  `<news>` pro Version (aktuelle Version zuerst).
- `addon.py` — Einstieg: `xbmcgui.WindowXMLDialog`-Unterklasse, lädt
  `main.xml` aus `resources/skins/DefaultSkin/<auflösung>/`, pollt im Timer
  die HA-Entitäten in einem Worker-Thread, aktualisiert Boxen/Pfeile/Labels,
  rendert Tag-/Nacht-Himmel, Fluss-Pfeile, Batterie-Füllung. Schließen per
  Close-Button (feste Control-ID, z. B. 330), Escape/Back und
  Fenster-Handle-Überwachung.
- `chart.py` — reine Berechnung der Sonnenbahn/Sonnenposition (testbar
  ohne Kodi).
- `pvcommon.py` — `VERSION`-Konstante (muss **immer** synchron zu
  `addon.xml` sein), Formatierungs- und Entitäten-Helfer als reine
  Funktionen (ohne Kodi-Import testbar).
- `resources/settings.xml` — Einstellungen: HA-URL, HA-Token (hidden),
  Intervall; pro Box an/aus + Beschriftungsfelder (`AUS` blendet Text
  aus); Entitäten pro Wert einzeln konfigurierbar; Sonnenbahn an/aus;
  Debug-Option, die alle Pfeile/Labels einblendet.
- `resources/skins/DefaultSkin/1080p/main.xml` und `.../720p/main.xml` —
  **immer parallel in beiden Auflösungen** pflegen; Controls per `id`
  adressieren; Positionen in Prozent.
- `resources/media/` — Texturen (Boxen, Pfeile, Himmel, Sonne/Mond/Sterne,
  Batterie-Füllstufen in 5-%-Schritten).
- `resources/prompt.md` — diese Datei (Rebuild-Anleitung).

**Rückkehr nach dem Beenden (Kodi-22-Fallstricken, Feldbelegt):**
Wenn das Addon aus einem Programm-Listing (z. B. „Programme") gestartet
wird, bleibt nach dem Schließen ein kaputtes Listing-Fenster im Stack
(`GetDirectory` für die Plugin-URL schlägt fehl). Ein reines
`ActivateWindow(<Home>)` aus dem laufenden Skript wird von Kodi still-
schweigend abgelehnt. Bewährte Lösung:
1. Beim Beenden das aktuelle Fenster merken (`getCurrentWindowId()`);
   war es ein Plugin-Listing, ein Helper-Plugin per
   `RunPlugin(plugin://script.pvflow/return-<ziel>)` starten.
2. Der Helper erkennt sich an `sys.argv` — **ab Index 0 scannen** (Kodi 22
   legt die Plugin-URL auf `argv[0]`, nicht `argv[1]`!), Pattern
   `return-(\d+)$`, plus Marker-Datei in `special://temp/` als Fallback
   (Addon-Verzeichnis ist nicht zwingend beschreibbar).
3. Der Helper wartet per Polling auf den Fenster-Wechsel (nicht blind
   schlafen) und wechselt dann mit **`ReplaceWindow(10000)`** (ersetzt das
   kaputte Fenster, Zurückspringen unmöglich), verifiziert mit
   `getCurrentWindowId()` und mehreren Versuchen.

**Datenquelle (Beispiel-Entitäten, in Einstellungen änderbar):**
`sensor.wechselrichter_*` (PV DC1/DC2, AC, Batterie, Autarkie,
Tageserträge), `sensor.opendtu_*` (Front-Booster), `sensor.ksem_*` (Netz),
`sensor.hausenergie_geglattet`, `sun.sun` (Sonnenstand). Fehlende
Entitäten zeigen „—" und bremsen nichts aus.

**Harte Regeln:**
- `addon.xml` und Python-Quellen: **ASCII ohne Umlaute** (ae/ue/oe/ss
  transkribieren). Skin-XMLs, changelog.txt, README: UTF-8 mit Umlauten
  erlaubt. Nie BOM-schreibende Tools (PowerShell `Set-Content -Encoding
  UTF8`) für Python/XML verwenden — BOM erzeugt `U+FEFF`-Syntaxfehler.
- Skin-Änderungen immer 1080p **und** 720p, danach XML-Validierung.
- Tests für die Erkennungs-/Logik-Funktionen mit echten Funktionen (per
  `ast` aus der Quelle extrahieren, xbmc stubben), nie Logik nachbauen.
- ZIP immer aus dem Quellbaum bauen (`System.IO.Compression.ZipFile`,
  keine `__pycache__`/`*.pyc`, Top-Level-Ordner `script.pvflow/` mit
  Forward-Slashes) und den Inhalt **aus dem fertigen ZIP** verifizieren
  (Version, Assets, XML-Validität, keine unerwünschten Dateien).
- `VERSION` in `pvcommon.py` und `addon.xml` IMMER synchron ändern;
  Changelog-Eintrag und `<news>` pro Version pflegen.

**Auslieferung:** Jede Version als ZIP in `dist/` committen, GitHub-Release
mit Tag `vX.Y.Z` und ZIP-Anhang veröffentlichen.

---

## Kurzversion (nur das Wesentliche)

Baue ein autonomes Kodi-Programm-Addon (Python, pluginsource/executable),
das PV-/Batterie-/Netz-Daten per REST aus Home Assistant holt und als
Energiefluss-Diagramm mit Tag-/Nacht-Design, Sonnenbahn und Fluss-Pfeilen
zeigt. Einstellungen für URL/Token/Intervall und alle Boxen/Entitäten;
Skin-XML in 1080p+720p parallel; ASCII-freie addon.xml/Python-Dateien;
Beenden mit sauberer Rückkehr per ReplaceWindow-Helper (argv ab Index 0
scannen!); Tests für Logik-Funktionen; ZIP-Bau mit Verifikation;
GitHub-Release pro Version.
