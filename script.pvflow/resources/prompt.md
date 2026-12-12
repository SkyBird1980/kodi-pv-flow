# Prompt: Kodi-Addon „PV Energiefluss" neu erstellen

> Dieser Prompt beschreibt vollständig, wie das Addon `script.pvflow`
> (Zielstand: v2.1.6) neu erstellt werden kann — z. B. von einem KI-Agenten
> wie OpenClaw/"Zwicky". Quelle: https://github.com/SkyBird1980/kodi-pv-flow
>
> Verwandt: Der Bildschirmschoner `screensaver.pvflow` (eigenes Verzeichnis,
> eigener Prompt in `screensaver.pvflow/resources/prompt.md`) teilt sich
> Designkonzept UND Animationsszene (Tag-/Nacht-Himmel, Sonne, Wolken,
> Sterne, Fluss-Pfeile, Batterie-Puls) — ab v2.1.0 ist `script.pvflow`
> featuregleich zum Screensaver-Stand, bleibt aber ein eigenständiges
> Programm-Addon mit Plugin-Start und Rueckkehr-Helper.

---

## Prompt (kopier- und einsetzbar)

Erstelle ein **Kodi-Programm-Addon** (Vollbild-Fenster) mit dem Namen
**„PV Energiefluss"** (Addon-ID `script.pvflow`, Python 3, Kodi 21+,
`xbmc.python` 3.0.0, Plattform `all`, Extension Point
`xbmc.python.pluginsource` mit `<provides>executable</provides>`).

**Zweck:** Das Addon zeigt den PV-Energiefluss aus **Home Assistant** als
Vollbild-Diagramm — featuregleich zur HA-Card `pv-flow-card`: PV 1–4
(optionale DC-Strings, je mit kWp-Unterschrift), OpenDTU Front PV, Kostal WR,
Haus (Verbrauch), Netz (KSEM) und Speicher (Batterie) mit gestrichelten,
fliessenden Richtungspfeilen. Die Szene ist **animiert**: Sonne mit
rotierendem Strahlenkranz an der aktuellen Position, Wolken-Drift am Tag,
Sterne-Funkeln in der Nacht, Batterie-Puls beim Laden/Entladen — alles im
0.1-s-Takt. Gestartet wird es wie ein normales Programm aus dem
Addon-Menü, geschlossen per Close-Button unten rechts (Control-ID 390,
oder Escape/Back).

**Autonomer Betrieb (Pflicht):** Das Addon holt seine Daten **allein** per
REST-API aus Home Assistant (`GET /api/states/<entity_id>`, Header exakt
`Authorization: Bearer <token>`); Adresse, Long-Lived-Token und
Abfrageintervall (Standard 10 s) kommen aus den Addon-Einstellungen.
**Keine** Abhängigkeit von anderen Addons, kein Hintergrund-Service, keine
State-Datei.

**Architektur:**
- `addon.xml` — Addon-Metadaten; unter `<assets>` ein `<icon>` eintragen;
  `<news>` pro Version (aktuelle Version zuerst).
- `addon.py` — Einstieg: `xbmcgui.WindowXMLDialog`-Unterklasse
  (`PVFlowDialog`), lädt `main.xml` aus
  `resources/skins/DefaultSkin/<auflösung>/`, pollt im Timer die
  HA-Entitäten in einem Worker-Thread (1-s-Daten-Takt), treibt die
  Animation im 0.1-s-Takt über `scene.py`, aktualisiert
  Boxen/Pfeile/Labels, rendert Tag-/Nacht-Himmel. Schließen per
  Close-Button (Control-ID **390**; NICHT 330 — das ist im
  Screensaver-Skin der erste Stern), Escape/Back und
  Controller-Back.
- `scene.py` — reine Animations-Logik ohne Kodi (Strahlen-Flipbook,
  Sterne-Flipbook mit Card-Phase, Dash-Pfeile, Batterie-Puls,
  Wolken-Drift/Wrap); testbar mit `test_scene.py`.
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
- `resources/media/` — Texturen (Boxen, Pfeile als Dash-Flipbooks
  `arrow_d_*_p0..p3`/`arrow_u_*_p0..p3` und statische Fallbacks,
  Himmel, Sonne/Mond/Sterne, Wolken, Batterie-Füllstufen in 5-%-
  Schritten).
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
- Tests für die Animations-/Erkennungs-Funktionen mit echten Funktionen
  (`test_scene.py` reine Logik; `test_scene_entry.py` xbmc-gemockt —
  `PVFlowDialog` NICHT instantiervor, Szene-Logik über neue Instanz mit
  gesetzten Attributen fahren), nie Logik nachbauen.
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
animiertes Energiefluss-Diagramm (Tag-/Nacht-Szene, Sonne, Wolken,
Sterne, fliessende Pfeile, Batterie-Puls) zeigt — featuregleich zur HA-
Card pv-flow-card. Einstellungen für URL/Token/Intervall und alle
Boxen/Entitäten (PV 1–4); Skin-XML in 1080p+720p parallel; ASCII-freie
addon.xml/Python-Dateien; Beenden mit sauberer Rückkehr per
ReplaceWindow-Helper (argv ab Index 0 scannen!); Tests für Logik-
Funktionen; ZIP-Bau mit Verifikation; GitHub-Release pro Version.
