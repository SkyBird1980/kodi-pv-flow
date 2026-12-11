# Prompt: Kodi-Addon „PV Energiefluss Bildschirmschoner" neu erstellen

> Dieser Prompt beschreibt vollständig, wie das Addon `screensaver.pvflow`
> (Zielstand: v1.7.6) neu erstellt werden kann — z. B. von einem KI-Agenten
> wie OpenClaw/"Zwicky". Quelle: https://github.com/SkyBird1980/kodi-pv-flow

---

## Prompt (kopier- und einsetzbar)

Erstelle ein **Kodi-Bildschirmschoner-Addon** mit dem Namen **„PV Energiefluss
Bildschirmschoner"** (Addon-ID `screensaver.pvflow`, Python 3, Kodi 21+,
`xbmc.python` 3.0.0, Plattform `all`).

**Zweck:** Der Bildschirmschoner zeigt den PV-Energiefluss aus **Home
Assistant** als Diagramm: PV Ost, PV West, OpenDTU Front PV, Kostal WR
(DC/AC), Haus (Verbrauch), Netz (KSEM) und Speicher (HVS/Batterie) mit
Richtungs-Pfeilen zwischen den Boxen. Das Design passt sich dem Sonnenstand
an: Tagsüber hellblauer Himmel mit Sonne an der aktuellen Position, nachts
dunkelblauer Himmel mit Sternen, Mond und Sonnenbahn-Bogen.

**Autonomer Betrieb (Pflicht):** Das Addon holt seine Daten **allein** per
REST-API aus Home Assistant (`GET /api/states/<entity_id>`), Adresse,
Long-Lived-Token und Abfrageintervall (Standard 10 s) kommen aus den
Addon-Einstellungen. **Keine** Abhängigkeit von anderen Addons.

**Architektur:**
- `addon.xml` — Addon-Metadaten, `<extension point="xbmc.ui.screensaver">`
  mit `<screensaver>entrypoint.py</screensaver>`; unter `<assets>` ein
  `<icon>`, `<fanart>` (Hintergrundbild) und ein oder mehrere
  `<screenshot>`-Assets (in der Addon-Info auswählbar) eintragen.
- `entrypoint.py` — Einstieg: `xbmcgui.WindowXMLDialog`-Unterklasse,
  lädt `screensaver.xml` aus `resources/skins/DefaultSkin/<auflösung>/`,
  pollt im Timer die HA-Entitäten, aktualisiert Boxen/Pfeile/Labels,
  rendert Tag-/Nacht-Himmel, blinkende Fluss-Pfeile, animierte
  Batterie-Füllung. Jeder Tastendruck beendet den Schoner sofort
  (eigener Key-Handler). Nach `doModal()` aufräumen: Fenster schließen,
  nicht zum Programm-Listing zurückfallen.
- `chart.py` — reine Berechnung der Sonnenbahn/Sonnenposition (testbar
  ohne Kodi).
- `pvcommon.py` — `VERSION`-Konstante, Formatierungs- und
  Entitäten-Helfer als reine Funktionen (ohne Kodi-Import testbar).
- `resources/settings.xml` — Einstellungen: HA-URL, HA-Token, Intervall;
  pro Box an/aus + Beschriftungsfelder (`AUS` blendet Text aus);
  Entitäten pro Wert einzeln konfigurierbar; Sonnenbahn an/aus;
  Debug-Option, die alle Pfeile/Labels einblendet.
- `resources/skins/DefaultSkin/1080p/screensaver.xml` und
  `.../720p/screensaver.xml` — **immer parallel in beiden Auflösungen**
  pflegen; Controls per `id` adressieren; Positionen in Prozent,
  Label-/Box-Geometrie rechnerisch ableiten (Mitte = left + width/2),
  niemals schätzen.
- `resources/media/` — Texturen (Boxen, Pfeile, Himmel, Sonne/Mond/Sterne).
- `resources/screenshots/` — Vorschaubilder (Tag + Nacht) als Assets.

**Datenquelle (Beispiel-Entitäten, in Einstellungen änderbar):**
`sensor.wechselrichter_*` (PV DC1/DC2, AC, Batterie SOC/Power, Autarkie,
Tageserträge), `sensor.opendtu_*` bzw. `sensor.front_ch*` (Front-Booster),
`sensor.ksem_*` (Netz), `sensor.hausenergie_geglattet`, `sun.sun`
(Sonnenstand). Fehlende Entitäten zeigen „—" und bremsen nichts aus.

**Harte Regeln:**
- `addon.xml` und Python-Quellen: **ASCII ohne Umlaute** (ae/ue/oe/ss
  transkribieren). Skin-XMLs, changelog.txt, README: UTF-8 mit Umlauten
  erlaubt. Nie BOM-using-Tools (PowerShell `Set-Content -Encoding UTF8`)
  für Python/XML schreiben — BOM erzeugt Syntaxfehler.
- Skin-Änderungen immer 1080p **und** 720p, danach XML-Validierung.
- Authorization-Header exakt `Bearer <token>`.
- Tests für die reinen Logik-Funktionen (Format/Position) mitführen;
  ZIP immer aus dem Quellbaum bauen (ZIP_DEFLATED, keine `__pycache__`/
  `*.pyc`, Top-Level-Ordner `screensaver.pvflow/` mit Forward-Slashes)
  und den Inhalt **aus dem fertigen ZIP** verifizieren (Version, Assets,
  XML-Validität, keine unerwünschten Dateien).

**Auslieferung:** Jede Version als ZIP in `dist/` committen, GitHub-Release
mit Tag `vX.Y.Z` und ZIP-Anhang veröffentlichen.

---

## Kurzversion (nur das Wesentliche)

Baue ein autonomes Kodi-Bildschirmschoner-Addon (Python, xbmc.ui.screensaver),
das PV-/Batterie-/Netz-Daten per REST aus Home Assistant holt und als
Energiefluss-Diagramm mit Tag-/Nacht-Design, Sonnenbahn und Fluss-Pfeilen
zeigt. Einstellungen für URL/Token/Intervall und alle Boxen/Entitäten;
Skin-XML in 1080p+720p parallel; ASCII-freie addon.xml/Python-Dateien;
Tests für Logik-Funktionen; ZIP-Bau mit Verifikation; GitHub-Release pro
Version.