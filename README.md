# Kodi PV Flow

Zwei Kodi-Addons, die den PV-Energiefluss aus **Home Assistant** anzeigen — als Overlay und als Bildschirmschoner.

> **Hinweis:** Dieses Projekt wurde komplett mit KI-Unterstützung erstellt und gepflegt (OpenClaw-Agent "Zwicky", Modell unterstützt von Stefan).

| Addon | Version | Typ |
|---|---|---|
| `script.pvflow` — PV Energiefluss | 2.0.12 | Vollbild-Addon (autonom, per REST) — Neuaufbau auf Basis des Screensaver-Stands |
| `screensaver.pvflow` — PV Energiefluss Bildschirmschoner | 1.7.8 | Bildschirmschoner (gepflegt) |

Installierbare ZIPs pro Version liegen in
[`dist/`](dist/) — z. B. `script.pvflow-2.0.12.zip`.

Beide Addons können **parallel installiert** bleiben — sie haben eigene
Einstellungen und holen ihre Daten unabhängig voneinander per REST aus
Home Assistant.

> **ℹ️ Hinweis zu `script.pvflow` ab 2.0.0:** Das Addon wurde komplett
> neu auf Basis des Bildschirmschoner-Stands geschrieben: es läuft
> jetzt voll autonom (eigener REST-Abruf, kein Hintergrund-Service,
> keine State-Datei) und wird wie ein normales Programm-Addon aus dem
> Addon-Menü gestartet. Geschlossen wird es per Close-Button unten
> rechts (oder Escape/Back). Die alte v1.x-Reihe (Overlay + Service)
> wird nicht weitergeführt.

## Screenshots

![PV Energiefluss Bildschirmschoner](docs/screenshots/screensaver-1.7.3.png)

*PV Energiefluss Bildschirmschoner (v1.7.3): PV Ost/West, Kostal WR, Front PV, Haus, Netz und Speicher mit Live-Pfeilen und Sonnenbahn.*

## Installation

1. Passende ZIP-Datei aus dem Ordner [`dist/`](dist/) herunterladen
   (z. B. `script.pvflow-2.0.12.zip` oder eine Screensaver-ZIP).
2. Kodi starten → **Einstellungen** (Zahnrad) → **System** → **Add-ons**.
3. **Unbekannte Quellen** aktivieren (das Addon ist nicht im offiziellen
   Kodi-Repository).
4. **Add-on-Installieren** (linke Seite) → über das Datei-Öffnen-Icon
   (von ZIP-Datei installieren) die heruntergeladene ZIP auswählen.
5. Nach der Installation: **Add-ons → Meine Add-ons → Programme**
   (bzw. Kodi-Settings → Add-ons) → *PV Energiefluss* bzw. *PV Energiefluss
   Bildschirmschoner* → **Konfiguration** → HA-Adresse und Token eintragen
   (siehe [Konfiguration](#konfiguration)).
6. `script.pvflow` startet aus **Add-ons → Programme → PV
   Energiefluss**; der Close-Button sitzt unten rechts im Fenster.
   Nach dem Schließen springt das Addon sauber zurück (auch wenn es
   aus den „Programmen" gestartet wurde — kein Hängenbleiben im
   Addon-Listing).
7. Beim Screensaver-Addon: **Kodi-Einstellungen → Interface →
   Bildschirmschoner → Zeit bis Aktivierung**, damit der Bildschirmschoner
   überhaupt startet.

Ein Update funktioniert genauso: neue ZIP installieren, Kodi neu starten.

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

### Addon `script.pvflow` (ab 2.0.0) und Screensaver (ab 1.6.x)

Beide haben dieselben Einstellungen:

- **Boxen** einzeln an/aus (PV Ost, PV West, Kostal, Front PV, Haus, Netz,
  Speicher) — ausblenden blendet Grafik, Beschriftungen und Pfeile aus
- **Entitäten pro Box** (eigenes Feld je Wert; leeres Feld = Kanal/Box aus,
  `AUS` in Beschriftungsfeldern blendet den Text aus)
- **Autarkie-Entität** (`ent_autarky`, Standard
  `sensor.wechselrichter_autarky_day`)
- **Fusszeile**: Kostal- und OpenDTU-Tagesertrag anpassbar
  (`lbl_footer_kostal` / `lbl_footer_odtu`; der OpenDTU-Teil folgt dem
  Front-PV-Box-Schalter)
- **Sonnenbahn**-Bogen an/aus (`show_sun_chart`)
- **Extra-Entitäten** kommagetrennt (`ent_extra`) für eigene Ergänzungen

## Erwartete HA-Entitäten

Das screensaver.pvflow kennt vorkonfigurierte Defaults (alle über die
Einstellungen änderbar, keine Code-Änderung mehr nötig):

- `sun.sun` (Sonnenstand → Position der Sonne + Sonnenbahn im Screensaver)
- `sensor.wechselrichter_*` (PV DC1/DC2, AC, Batterie, SOC, Autarkie, Tageserträge)
- `sensor.opendtu_*` / `sensor.front_ch*` (OpenDTU / Front-Booster Kanäle)
- `sensor.ksem_*` (KSEM Energiezähler), `sensor.hausenergie_geglattet`
- `sensor.keller_wye_connect_*` (Netzeinspeisung Tageszähler)

Fehlende Entitäten werden als „—" angezeigt und bremsen nichts aus.

## Struktur

```
script.pvflow/        # Vollbild-Addon (ab 2.0.0: Neuaufbau vom Screensaver)
  addon.py            # Fenster + REST-Polling + Close-Button + Return-Helper
  chart.py            # Sonnenbahn-Berechnung (PNG-Generator)
  pvcommon.py         # gemeinsame Helfer (Format, Pfade)
  resources/
    prompt.md         # Rebuild-Prompt (z. B. für KI-Agenten)
    settings.xml      # HA-URL, Token, Intervall, Boxen/Entitaeten/Labels
    skins/            # main.xml (1080p/720p) + media/

screensaver.pvflow/   # Bildschirmschoner-Addon
  entrypoint.py       # screensaver.xml-Fenster + REST-Polling
  chart.py            # Sonnenbahn-Berechnung (PNG-Generator)
  pvcommon.py         # Format-Logik (testbar ohne Kodi)
  resources/
    prompt.md         # Rebuild-Prompt (z. B. für KI-Agenten)
    settings.xml
    skins/            # screensaver.xml (1080p/720p) + media/
    screenshots/      # Vorschaubild (wird im Addon-Info-Bild angezeigt)

docs/
  screenshots/        # Screenshots fuer GitHub (README)

dist/                 # installierbare ZIPs (pro Version)
```

## Entwicklung / Tests

Die positions- und format-Logik ist in reine Funktionen ausgelagert und ohne Kodi testbar:

```
python test_screensaver_refactor.py   # bzw. test_pvcommon.py
```

## Lizenz

MIT (siehe LICENSE.txt in jedem Addon).