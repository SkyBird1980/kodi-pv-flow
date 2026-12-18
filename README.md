# Kodi PV Flow

Zwei Kodi-Addons, die den PV-Energiefluss aus **Home Assistant** anzeigen — als Overlay und als Bildschirmschoner.

> **Hinweis:** Dieses Projekt wurde komplett mit KI-Unterstützung erstellt und gepflegt (OpenClaw-Agent "Zwicky", Modell unterstützt von Stefan).

| Addon | Version | Typ |
|---|---|---|
| `script.pvflow` - PV Energiefluss | 2.2.3 | Vollbild-Addon (autonom, per REST) - ab v2.1.0 featuregleich zum Screensaver-Stand (animiert, PV 1-4), bleibt Programm-Addon mit Plugin-Start; ab 2.2.2 ist der Rueckkehr-Helper nur aus der Plugin-URL erkennbar (Marker kein Start-Kaparer) |
| `screensaver.pvflow` - PV Energiefluss Bildschirmschoner II | 2.2.3 | Bildschirmschoner (animiert, featuregleich zur HA-Card) - **Beta**, Nachfolger des alten `screensaver.pvflow` (1.7.x), gleiche Addon-ID |
| `repository.kodipvflow` - PV Energiefluss Repo | 1.1.0 | Repository-Add-on (Update-Kanal fuer beide Addons; `addons.xml` + Checksumme werden von `build_repo.ps1` generiert) |

Installierbare ZIPs pro Version liegen in
[`dist/`](dist/) — Addon-Zips unter `dist/<Addon-ID>/`, z. B.
`dist/screensaver.pvflow/screensaver.pvflow-2.2.3.zip`.

> **ℹ️ Beta-Hinweis zum Bildschirmschoner:** Die 2.x-Reihe ist die
> Weiterentwicklung des alten Bildschirmschoners (1.7.x-Reihe) und
> fuehrt **dieselbe Addon-ID `screensaver.pvflow`**. Ein Update
> ersetzt daher die 1.7.x-Version (einstellungen bleiben erhalten).
> Pflege und Releases erfolgen in diesem Repository
> (`kodi-pv-flow`); das frühere Zweit-Repo `kodi-pv-flow2` ist
> eingefroren.

Beide Addons können **parallel installiert** bleiben — sie haben eigene
Einstellungen und holen ihre Daten unabhängig voneinander per REST aus
Home Assistant.

> **ℹ️ Hinweis zu `script.pvflow` ab 2.0.0:** Das Addon wurde komplett
> neu auf Basis des Bildschirmschoner-Stands geschrieben: es läuft
> jetzt voll autonom (eigener REST-Abruf, kein Hintergrund-Service,
> keine State-Datei) und wird wie ein normales Programm-Addon aus dem
> Addon-Menü gestartet. Ab v2.1.0 ist es zudem **featuregleich zum
> Screensaver-Stand**: animierte Szene (Sonne, Wolken, Sterne,
> fliessende Pfeile, Batterie-Puls) und PV 1–4 statt PV Ost/West.
> Geschlossen wird es per Close-Button unten rechts (Control-ID 390,
> oder Escape/Back). Die alte v1.x-Reihe (Overlay + Service) wird
> nicht weitergeführt.

## Screenshots

![PV Energiefluss Bildschirmschoner II](docs/screenshots/screensaver-2.2.3.png)

*PV Energiefluss Bildschirmschoner II (v2.2.3): PV 1–4 mit kWp-Unterschriften, Kostal WR, Front PV, Haus, Netz und Speicher mit animierten Leistungspfeilen und Sonnenbahn.*

![Animation (Demo)](docs/screenshots/screensaver-2.2.3-demo.gif)

*Live-Demo der animierten Szene (v2.2.3): fliessende Leistungspfeile, Sonnenbahn, Batterie-Puls beim Laden/Entladen.*

## Installation

Gemeinsame Vorbereitung: Kodi starten → **Einstellungen** (Zahnrad) →
**System** → **Add-ons** → **Unbekannte Quellen** aktivieren (die Addons
sind nicht im offiziellen Kodi-Repository).

### Variante A: Über das Repository (empfohlen — Kodi erkennt Updates)

1. Repository-Add-on installieren:
   [`dist/repository.kodipvflow-1.1.0.zip`](dist/) herunterladen und über
   das Datei-Öffnen-Icon (**von ZIP-Datei installieren**) einbinden.
   (Wer noch 1.0.0 installiert hat: die neue ZIP einfach darüber
   installieren — Kodi aktualisiert das Repository-Add-on.)
2. Danach **Add-on-Installieren → Aus Repository installieren →
   PV Energiefluss Repo** → *PV Energiefluss* bzw. *PV Energiefluss
   Bildschirmschoner II* installieren.
3. Konfiguration wie in Variante B: HA-Adresse und Token eintragen
   (siehe [Konfiguration](#konfiguration)).

Kodi prüft das Repository, sobald der Addon-Browser geöffnet wird: Neue
Versionen erscheinen dann als **Update verfügbar** und werden mit einem
Klick installiert. Stille Hintergrund-Updates gibt es in Kodi nicht —
das ist aus Sicherheitsgründen so vorgesehen.

### Variante B: Manuell per ZIP

1. Passende ZIP-Datei aus dem Ordner [`dist/`](dist/) herunterladen
   (z. B. `dist/screensaver.pvflow/screensaver.pvflow-2.2.3.zip` oder
   `dist/script.pvflow/script.pvflow-2.2.3.zip`).
2. **Add-on-Installieren** (linke Seite) → über das Datei-Öffnen-Icon
   (von ZIP-Datei installieren) die heruntergeladene ZIP auswählen.
3. Nach der Installation: **Add-ons → Meine Add-ons → Programme**
   (bzw. Kodi-Settings → Add-ons) → *PV Energiefluss* bzw. *PV Energiefluss
   Bildschirmschoner II* → **Konfiguration** → HA-Adresse und Token eintragen
   (siehe [Konfiguration](#konfiguration)).
4. `script.pvflow` startet aus **Add-ons → Programme → PV
   Energiefluss**; der Close-Button sitzt unten rechts im Fenster.
   Nach dem Schließen springt das Addon sauber zurück (auch wenn es
   aus den „Programmen“ gestartet wurde — kein Hängenbleiben im
   Addon-Listing).
5. Beim Screensaver-Addon: **Kodi-Einstellungen → Interface →
   Bildschirmschoner → Zeit bis Aktivierung**, damit der Bildschirmschoner
   überhaupt startet.

Ein manuelles Update funktioniert genauso: neue ZIP installieren, Kodi neu
starten. Über Variante A erkennt Kodi neue Versionen selbst und installiert
sie mit einem Klick.

## Home Assistant: Long-Lived Access Token erstellen

Das Addon fragt die Home-Assistant-REST-API ab und dafür wird ein
**Long-Lived Access Token** benötigt (kein Passwort, kein OAuth-Flow):

1. In Home Assistant unten rechts auf dein **Profil** klicken
   (Avatar/Name) — oder **Profil** in der Seitenleiste öffnen.
2. Nach unten scrollen zum Abschnitt **Long Living Access Tokens**
   (Langlebige Zugriffstokens).
3. **„Token erstellen"** klicken.
4. einen **Namen** vergeben, z. B. `Kodi PV Flow`.
5. Den angezeigten Token **sofort kopieren** — er wird nur einmal angezeigt.
6. In Kodi bei beiden Addon-Einstellungen unter **HA-Token (Long-Lived)**
   einfügen.

Der Token läuft frühestens nach 5 Jahren ab (oder wenn er im Profil manuell
 widerrufen wird) und hat dieselben Rechte wie dein HA-Benutzerkonto.
Ein Widerruf ist jederzeit im Profil unter denselben Tokens möglich.

## Konfiguration

Beide Addons haben eigene Einstellungen (Kodi → Addons → Einstellungen):

- **HA-Adresse** — Basis-URL deines Home Assistant, z. B. `http://192.168.1.50:8123`
- **Long-Lived Access Token** — wird zur Laufzeit aus den Einstellungen gelesen, niemals im Quellcode gespeichert
- **Abfrageintervall** — Standard 10 s
- **Sprache** (`language`, Deutsch/English, Kategorie „Addon") —
  übersetzt alle Anzeigetexte (Box-Titel, Status-Labels, Pfeil-Labels,
  Fußzeile, Fenstertitel, Fehlermeldungen) und stellt das Zahlenformat
  um (Komma vs. Punkt als Dezimal-/Tausendertrennzeichen). Entspricht
  dem HA-Card-Setting `language`. Die Beschriftungen im
  Einstellungsdialog selbst bleiben Deutsch.

### Addon `script.pvflow` (ab 2.0.0) und Screensaver II `screensaver.pvflow`

Beide haben dieselben Basiseinstellungen:

- **Boxen** einzeln an/aus (PV 1–4, Kostal, Front PV, Haus, Netz,
  Speicher) — ausblenden blendet Grafik, Beschriftungen und Pfeile aus
- **Entitäten pro Box** (eigenes Feld je Wert; leeres Feld = Kanal/Box aus,
  `AUS` in Beschriftungsfeldern blendet den Text aus)
- **kWp-Unterschriften** je PV-Box (`lbl_pv1_kwp` … `lbl_pv4_kwp`;
  leer = Default der gewählten Sprache, z. B. `6,15 kWp` bzw.
  `6.15 kWp`; `AUS` blendet aus)
- **Speicher-Beschriftung** — Name und Gesamtkapazität sind getrennte
  Felder: `lbl_batt_name` (leer = Default der gewählten Sprache, z. B.
  `Speicher`/`Battery`; `AUS` blendet die Zeile aus) und
  `batt_capacity_kwh` (Zahl; 0 = nicht gesetzt). Die Kapazität wird
  nur angezeigt, wenn sie gesetzt ist — eine Fehlbenennung mit
  falscher Kapazität ist damit nicht mehr möglich. Der aktuelle
  kWh-Stand kommt aus der Entität `ent_batt_kwh` (Default leer —
  wie auf der Card: Entität eingeben ODER leer lassen; leer =
  SoC × Kapazität). Entspricht der HA-Card (`battery_label` +
  `battery_capacity_kwh`).
- **Autarkie-Entität** (`ent_autarky`, Standard
  `sensor.wechselrichter_autarky_day`)
- **Fusszeile**: Kostal- und OpenDTU-Tagesertrag anpassbar
  (`lbl_footer_kostal` / `lbl_footer_odtu`; der OpenDTU-Teil folgt dem
  Front-PV-Box-Schalter)
- **Sonnenbahn**-Bogen an/aus (`show_sun_chart`)
- **Extra-Entitäten** kommagetrennt (`ent_extra`) für eigene Ergänzungen
- **Debug-Modus** (`debug_show_all`): blendet alle Boxen, Pfeile und
  Labels ein — für Layout-Prüfung

## Erwartete HA-Entitäten

Das Screensaver-Addon kennt vorkonfigurierte Defaults (alle über die
Einstellungen änderbar, keine Code-Änderung mehr nötig):

- `sun.sun` (Sonnenstand → Position der Sonne + Sonnenbahn im Screensaver)
- `sensor.wechselrichter_*` (PV DC1/DC2, AC, Batterie, SOC, Autarkie, Tageserträge)
- `sensor.opendtu_*` / `sensor.front_ch*` (OpenDTU / Front-Booster Kanäle)
- `sensor.ksem_*` (KSEM Energiezähler), `sensor.hausenergie_geglattet`
- `sensor.keller_wye_connect_*` (Netzeinspeisung Tageszähler)

Fehlende Entitäten werden als „—" angezeigt und bremsen nichts aus.

## Struktur

```
PROMPT.md             # Verbindliche Regeln + Pitfalls (zentrale Pflege-Doku,
                      # ersetzt die frueheren Addon-Prompts in resources/)
script.pvflow/        # Vollbild-Addon (ab 2.1.0: featuregleich zum
                      # Screensaver-Stand; bleibt Programm-Addon)
  addon.py            # Fenster + REST-Polling + 0.1-s-Animation +
                      # Close-Button + Return-Helper
  scene.py            # Animations-Logik (Strahlen, Sterne, Dash-Pfeile,
                      # Batterie-Puls, Wolken — rein testbar)
  chart.py            # Sonnenbahn-Berechnung (PNG-Generator)
  pvcommon.py         # gemeinsame Helfer (Format, Pfade)
  test_scene.py       # Tests fuer scene.py (ohne Kodi)
  test_scene_entry.py # Tests fuer addon.py (xbmc-Stubs, inkl.
                      # Close-Button-Logik)
  resources/
    settings.xml      # HA-URL, Token, Intervall, Boxen/Entitaeten/Labels
    skins/            # main.xml (1080p/720p) + media/

screensaver.pvflow/   # Bildschirmschoner-Addon (Beta, ID bleibt
                      # screensaver.pvflow; ersetzt die 1.7.x-Reihe)
  entrypoint.py       # screensaver.xml-Fenster + REST-Polling
  scene.py            # Animations-Logik (Frame-Bereiche, rein testbar)
  chart.py            # Sonnenbahn-Berechnung (PNG-Generator)
  pvcommon.py         # Format-Logik (testbar ohne Kodi)
  test_scene.py       # Tests fuer scene.py (ohne Kodi)
  test_scene_entry.py # Tests fuer entrypoint.py (xbmc-Stubs)
  resources/
    settings.xml
    skins/            # screensaver.xml (1080p/720p) + media/
    screenshots/      # Vorschaubild (wird im Addon-Info-Bild angezeigt)

repository.kodipvflow/ Kodi-Repository-Add-on (Update-Kanal fuer beide
                      Addons)
  addon.xml           # Repository-Definition (<dir>: info/checksum/datadir)
  addons.xml          # generiert von build_repo.ps1 (nie von Hand)
  addons.xml.sha256   # Checksumme fuer <dir> (generiert, nie von Hand)
  icon.png
docs/
  screenshots/        # Screenshots fuer GitHub (README)

dist/                 # installierbare ZIPs (pro Version): Addon-Zips
                      # unter dist/<Addon-ID>/ (+ icon.png fuer die
                      # Repository-Listenansicht), Repo-Zip flach
```

## Entwicklung / Tests

Die Positions- und Format-Logik ist in reine Funktionen ausgelagert und
ohne Kodi testbar:

```
cd screensaver.pvflow
python test_scene.py          # Animations-Logik (scene.py)
python test_scene_entry.py    # Entrypoint mit xbmc-Stubs

cd script.pvflow
python test_scene.py          # Animations-Logik (scene.py)
python test_scene_entry.py    # addon.py mit xbmc-Stubs (inkl.
                              # Close-Button-Logik, ID 390)
```

## Lizenz

MIT (siehe LICENSE.txt in jedem Addon).