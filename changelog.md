# Changelog — PV Energiefluss (Kodi)

Kuratierter Digest, neueste Version zuerst. Die maschinenlesbaren
Vollchangelogs liegen in den Addons (`script.pvflow/changelog.txt`,
`screensaver.pvflow/changelog.txt`).

**Addons in diesem Repo:**

| Addon | ID | Typ |
|---|---|---|
| PV Energiefluss | `script.pvflow` | Programm-Addon (Start aus dem Addon-Menü) |
| PV Energiefluss Bildschirmschoner II | `screensaver.pvflow` | Bildschirmschoner |
| PV Energiefluss Repo | `repository.kodipvflow` | Repository-Add-on (Update-Kanal) |

`script.pvflow` und `screensaver.pvflow` sind featuregleich und laufen in
einer gemeinsamen Versionsreihe. Einzige Ausnahme: die Zwischenschritte
v2.1.0–v2.1.5 liefen nur der Bildschirmschoner — script.pvflow sprang von
v2.0.13 direkt auf v2.1.6 (Angleichung an den Screensaver-Stand).

## v2.2.11 (20.12.2026) — beide Addons

- **[FIX]** Fußzeile „PV gesamt" zählt jetzt auch das Balkonkraftwerk:
  `sensor.opendtu_dc_power` fehlte in der Abfrage-Liste (ENTITIES_BASE) und
  wurde nie geladen — der BKW-Anteil zählte im Tageswert immer 0.
  Parität zur HA-Card.

## v2.2.10 (19.12.2026) — beide Addons

- **[CHANGE]** News-Sektion der addon.xml nachgezogen (Changelog-Digest
  2.2.0–2.2.9); Kodi zeigt sie im Addon-Browser. Ab jetzt wird sie bei jedem
  Release mitgeführt. Kein Verhaltenswechsel.

## v2.2.9 (19.12.2026) — beide Addons

- **[NEW]** Titel-Zeile „Balkonkraftwerk"/„Balcony PV" als Überschrift der
  BKW-Box — Parität zur HA-Card (Settings-Feld `lbl_front_title`).
- **[CHANGE]** Settings-Kategorie „Front PV" → „Balkonkraftwerk";
  Settings-Bereich „Zusätzliche Entitäten" (`ent_extra`) entfernt.

## v2.2.8 (19.12.2026) — beide Addons

- **[CHANGE]** Fußzeile-Labels an die HA-Card angeglichen:
  „Haupt-WR heute"/„Main WR today" und „Balkonkraftwerk heute"/
  „Balcony PV today" (I18N-Keys `footerWr`/`footerBkw`; die Settings-IDs
  `lbl_footer_kostal`/`lbl_footer_odtu` bleiben aus Kompatibilitätsgründen
  erhalten).

## v2.2.7 (19.12.2026) — beide Addons

- **[CHANGE]** PV-3/PV-4-kWp-Defaults geleert: die optionalen Boxen sind
  Platzhalter-Features und bekommen keinen erfundenen Anzeigewert
  (analog zur HA-Card v20261219k). Eigenen Wert per `lbl_pv3_kwp`/
  `lbl_pv4_kwp` setzen.

## v2.2.6 (19.12.2026) — beide Addons

- **[CHANGE]** Box-Titel an die HA-Card angeglichen: „Kostal WR" →
  „Haupt WR" (de) bzw. „Main WR" (en).
- **[FIX]** Kommentar zu den `lbl_*`-Settings berichtigt: leer =
  Default-Text der eingestellten Sprache, nur „AUS" blendet das Label aus.

## v2.2.5 (19.12.2026) — beide Addons

- **[FIX]** Sonnen-Abbildung: Azimut-Faltung über 300° entfernt — der
  Sommer-Sonnenuntergang (Azimut ~305–315°) wurde fälschlich auf den linken
  Rand geklemmt. Ost = 90° bis West = 270° bildet jetzt die volle Breite ab;
  analog zur HA-Card (v20261219g). Betrifft Sonnenposition und
  Sonnenlauf-Bogen.

## v2.2.4 (19.12.2026) — beide Addons

- **[CHANGE]** Versions-Anpassung an screensaver.pvflow (Versions-
  parallelität). script.pvflow: inhaltlich unverändert;
  screensaver.pvflow: Vorschau-Screenshots aus dem Addon-Zip entfernt
  (Zip ~47 % kleiner, die Bilder liegen weiterhin unter
  `docs/screenshots/` im Repository).

## v2.2.3 (18.12.2026) — beide Addons

- **[LAYOUT]** Hauptwechselrichter und Speicher inklusive Pfeilanordnung
  mittig unter PV 2 angeordnet.
- **[LAYOUT]** Pfeil PV 2 zeigt gerade nach unten; Pfeil PV 4 läuft von
  unten links nach oben rechts; Überschuss-Pfeil in der Text-Farbe von
  „Laden – Überschuss" (neue Pfeil-Texturen).
- **[FIX]** Pfeil-Animation lief rückwärts: Das Dash-Flipbook läuft jetzt
  zeitinvertiert — der Fluss animiert in Pfeilrichtung (zur Spitze).

## v2.2.2 (18.12.2026)

- **[FIX]** script.pvflow: Addon-Start wird nicht mehr von einer alten
  Marker-Datei kapern — der Helper-Modus wird jetzt nur aus der Plugin-URL
  erkannt (ein frischer Marker < 60 s nach dem letzten Beenden schickte
  normale Starts fälschlich in die Helper-Schiene statt das Fenster zu
  öffnen; ReplaceWindow aus dem laufenden Skript scheiterte daran an Kodis
  „active modal dialogs"-Prüfung).
- screensaver.pvflow: Versions-Sync (keine funktionalen Änderungen).

## v2.2.1 (18.12.2026)

- **[FIX]** Log-Spam „Non-Existent Control 339/422/466/467" beendet:
  gültige Control-IDs werden einmal pro Start aus den mitgelieferten
  Skin-XMLs eingesammelt und als Vorfilter benutzt (Kodi schreibt die
  Meldung für unbekannte IDs selbst ins Log — aus Python nicht
  unterdrückbar).
- **[FIX]** script.pvflow: `special://temp/` wird über
  `xbmcvfs.translatePath` aufgelöst (`xbmc.translatePath` wirft in Kodi 22).

## v2.2.0 (18.12.2026) — beide Addons

- **[NEW]** Sprache umstellbar (Deutsch/English): alle Anzeigetexte —
  Box-Titel, Status-Labels (Lädt/Entlädt/Hält, Bezug/Einspeisung),
  Pfeil-Labels, Fußzeile, Fenstertitel, Fehlermeldungen — und das
  Zahlenformat folgen der Sprache. Parität zur HA-Card.
- **[CHANGE]** Alle Beschriftungs-Defaults sind jetzt leer: leer =
  Default-Text der gewählten Sprache, Text = eigene Überschreibung,
  „AUS" = Label aus. Bereits gespeicherte Werte in Bestandsinstallationen
  bleiben erhalten.
- **[CHANGE]** Statische Texte im Skin-XML werden zur Laufzeit aus der
  Sprach-Tabelle gesetzt.
- **[CHANGE]** Speicher-Beschriftung aufgeteilt in zwei Felder: Name
  (`lbl_batt_name`; leer = Sprach-Default, „AUS" = Zeile aus) und
  Gesamtkapazität (`batt_capacity_kwh`, 0 = nicht gesetzt — die Kapazität
  wird nur angezeigt, wenn sie gesetzt ist). Der aktuelle kWh-Stand kommt
  aus der Entität `ent_batt_kwh`, sonst aus SoC × Kapazität. Parität zur
  HA-Card.
- **[FIX]** Fehlende Skin-Controls werden still übersprungen; das
  Kapazitäts-Feld nutzt den gültigen Typ „text".

## v2.1.10 (12.12.2026) — beide Addons

- **[FIX]** Stern 339 (lag mitten in der Mondfläche und schimmerte durch
  den transparenten Halo) aus dem Skin entfernt; die ID bleibt als Lücke
  reserviert.

## v2.1.9 (12.12.2026) — beide Addons

- **[FIX]** Mond an seiner alten Position: wieder auf Bildmitte wie im
  Original-Banner (vorher ~40 px zu tief).
- **[CHANGE]** Nacht-Banner und Mond-Grafik neu aus der HA-Card recreirt:
  reiner Himmel-Verlauf ohne Mond/Sterne (die übernimmt), linker Halbmond
  mit Gesicht.

## v2.1.8 (12.12.2026) — beide Addons

- **[FIX]** Echter Mond als eigener Control, der VOR der
  Sternen-Animation gezeichnet wird: die Sterne bleiben sichtbar, der Mond
  liegt darüber.
- **[CHANGE]** PV-2- und PV-3-Boxen positionstausch (wie die HA-Card); die
  betroffenen Pfeile wandern mit.

## v2.1.7 (12.12.2026) — beide Addons

- **[FIX]** Mond steht vor der Sternen-Animation gezeichnet (Z-Ordnung =
  Dokumentreihenfolge; bisher lagen die Sterne über dem Mond).
- **[FIX]** script.pvflow: Close-Button links neben die Uhr verschoben (die
  Uhr wurde dafür verkürzt).

## v2.1.0–v2.1.5 (12.12.2026) — nur screensaver.pvflow

script.pvflow übersprang diese Schritte (Sprung v2.0.13 → v2.1.6):

- **v2.1.5:** kWp-Unterschriften für PV 3/PV 4 ergänzt
  (`lbl_pv3_kwp`/`lbl_pv4_kwp`).
- **v2.1.4:** Pfeilfarben/-positionen an die HA-Card angeglichen — alle
  vier PV-DC-Pfeile einheitlich amber und auf den WR gerichtet.
- **v2.1.3:** PV-Box-Positionen an die HA-Card angepasst (keine
  Überlappungen); Settings-Auswertung robust gegen leere/unbekannte Werte
  gemacht.
- **v2.1.2:** Debug-Schalter „alle Pfeile/Boxen zeigen" blendet jetzt auch
  deaktivierte Boxen ein, nicht nur die Pfeile.
- **v2.1.1:** Haupt-Strings umbenannt „PV Ost/PV West" → „PV 1/PV 2" (wie
  die HA-Card); überlappende Alt-Controls entfernt.
- **v2.1.0:** Optionale PV-Boxen PV 3/PV 4 (featuregleich zur HA-Card):
  eigenes DC-Entitäten-Feld, Titel-Beschriftung, gestrichelter DC-Pfeil.
  Standardmäßig ausgeblendet. „PV gesamt" zählt sie jetzt mit.

## v2.0.x (11.–12.12.2026) — Neuaufbau beider Addons

**script.pvflow v2.0.0–v2.0.13:**

- **v2.0.0:** Kompletter Neuaufbau auf Basis des Screensaver-Stands
  (screensaver.pvflow 1.7.8) — die v1.x-Reihe (Overlay + Service mit
  State-Datei) wird nicht weitergeführt. Autonomer Datenabruf direkt aus
  Home Assistant per REST-API (kein Hintergrund-Service mehr nötig);
  konfigurierbare Boxen; Sonne mit Gesicht + Sonnenlauf-Bahn; Vollbild-
  Dialog mit Close-Button; Debug-Modus.
- **v2.0.1–v2.0.13:** Reihe von Fixes rund um den Rückkehr-Pfad nach dem
  Beenden (Rücksprung zum Ursprungsfenster statt MyPrograms, Endlosschleifen-
  Fix über einen RunPlugin-Helper, MyPrograms-Aufblitzen auf ~0,3 s
  verkürzt), Close-Button heißt „Beenden", neue Sonne (Kawaii-Gesicht,
  doppelt so groß, transparent).

**screensaver.pvflow v2.0.0 — „Bildschirmschoner II":**

- Weiterentwicklung der 1.7.x-Reihe (gleiche Addon-ID, ersetzt sie beim
  Update). Animierte Szene, featuregleich zur HA-Card: Sonne mit
  rotierendem Strahlenkranz, Wolken-Drift am Tag, Sterne-Funkeln in der
  Nacht, gestrichelte fließende Leistungspfeile (Dash-Flipbook) und
  Batterie-Puls beim Laden/Entladen. Animations-Engine im 10-Hz-Takt —
  die Animationen laufen auch ohne HA-Daten weiter und werden bei
  Daten-Updates nicht zurückgesetzt.

## repository.kodipvflow (Repository-Add-on / Update-Kanal)

- **v1.1.0 (18.12.2026):** `<dir>`-Schema (info/checksum/datadir) behebt
  den Kodi-21+-Fehler „uses old schema definition"; Katalogeinträge betten
  das volle Manifest ein (inkl. Typ-Extension — ohne sie bleibt die
  Addon-Browser-Liste leer); dist-Layout auf `<datadir>/<id>/<id>-<ver>.zip`
  umgestellt.
- **v1.0.0 (18.12.2026):** Erstversion des Update-Kanals „PV Energiefluss
  Repo" (`build_repo.ps1` generiert addons.xml + sha256 + Repo-Zip).

## Ältere History — screensaver.pvflow 1.x (altes Addon)

Zusammengefasst; der vollständige Verlauf steht in
`screensaver.pvflow/changelog.txt`:

- **v1.0.0:** Erstes Release — PV-Energiefluss (PV Ost/West, Front PV,
  Kostal, Haus, Speicher, Netz) als Kodi-Bildschirmschoner; Datenquelle:
  State-Datei des Add-ons script.pvflow.
- **v1.1–v1.3:** Tag-/Nacht-Banner; autonomer Modus mit eigenen
  HA-Einstellungen (Adresse/Token/Intervall) — beide Addons konnten
  unabhängig installiert bleiben; zuverlässige Uhr; Beenden per
  Tastendruck/Mausbewegung.
- **v1.4:** Sonne positioniert sich nach tatsächlichem Sonnenstand
  (Azimut/Elevation aus `sun.sun`); Sonnenlauf-Bahn (gestrichelte Linie)
  täglich aus `zone.home` neu berechnet — die Sonne liegt exakt auf der
  Bahn; freundliches Sonnengesicht; Versionsanzeige.
- **v1.5–v1.6:** Boxen einzeln abschaltbar; Entitäten pro Box
  konfigurierbar; Beschriftungen pro Box (leer = Default, „AUS" = aus);
  Front PV bis zu 4 Kanäle; Netz-Details (L1/L2/L3-Spannung, Hz) wieder
  sichtbar.
- **v1.7:** Debug-Modus „alle Pfeile einblenden"; Batterie- und
  Lade-/Entladepfeile positioniert; Netz-Vorzeichen-Korrektur + umkehrbare
  Konvention für Zähler; neue Sonne (Kawaii-Gesicht).