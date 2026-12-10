# Kodi PV Flow

Zwei Kodi-Addons, die den PV-Energiefluss aus **Home Assistant** anzeigen — als Overlay und als Bildschirmschoner.

> **Hinweis:** Dieses Projekt wurde komplett mit KI-Unterstützung erstellt und gepflegt (OpenClaw-Agent "Zwicky", Modell unterstützt von Stefan).

## Addons

### script.pvflow — Overlay

Zeigt PV-Erzeugung, Speicher, Hausverbrauch und Netzleistung als Overlay über dem Kodi-Bildschirm (Hintergrund-Dienst, per Fernbedienung aufrufbar).

### screensaver.pvflow — Bildschirmschoner

Zeigt denselben Energiefluss (plus Sonnenstand, PV Ost/West, Batteriestand) waehrend des Kodi-Bildschirmschoners. Laeuft komplett eigenständig — beide Addons können parallel installiert bleiben.

## Konfiguration

Beide Addons haben eigene Einstellungen (Kodi → Addons → Einstellungen):

- **HA-Adresse** — Basis-URL deines Home Assistant, z. B. `http://192.168.1.50:8123`
- **Long-Lived Access Token** — wird zur Laufzeit aus den Einstellungen gelesen, niemals im Quellcode gespeichert
- **Abfrageintervall** — Standard 10 s

## Erwartete HA-Entitäten

Das screensaver.pvflow erwartet u. a. (alle optional, fehlende werden als „—" angezeigt):

- `sun.sun` (Sonnenstand → Position der Sonne im Screensaver)
- `sensor.wechselrichter_*` (PV DC1/DC2, AC, Batterie, SOC, Autarkie, Tageserträge)
- `sensor.opendtu_*` / `sensor.front_ch*` (OpenDTU / Front-Booster Kanäle)
- `sensor.ksem_*` (KSEM Energiezähler), `sensor.hausenergie_geglattet`
- `number.batterie_kapazitat_aktuell`

Passe die Entitäten in `entrypoint.py` (`ENTITIES`) bzw. `pvcommon.py` an deine Installation an.

## Struktur

```
script.pvflow/        # Overlay-Addon
  addon.py            # Einstiegs-/Service-Logik
  service.py          # Hintergrund-Service
  pvcommon.py         # gemeinsame Helfer (Format, Entitäten)
  resources/
    settings.xml      # HA-URL, Token, Intervall
    skins/            # Overlay-XML (1080p/720p)

screensaver.pvflow/   # Bildschirmschoner-Addon
  entrypoint.py       # screensaver.xml-Fenster + REST-Polling
  pvcommon.py         # Format-Logik (testbar ohne Kodi)
  resources/
    settings.xml
    skins/            # screensaver.xml (1080p/720p) + media/
```

## Entwicklung / Tests

Die positions- und format-Logik ist in reine Funktionen ausgelagert und ohne Kodi testbar:

```
python temp/test_screensaver_refactor.py   # bzw. test_pvcommon.py
```

## Lizenz

MIT (siehe LICENSE.txt in jedem Addon).
