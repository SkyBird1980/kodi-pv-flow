# Kodi-Addons: PV-Energiefluss aus Home Assistant — Overlay/Vollbild & Bildschirmschoner

Hallo zusammen,

ich möchte zwei Kodi-Addons vorstellen, die den **PV-Energiefluss aus Home Assistant** direkt in Kodi anzeigen — einmal als Vollbild-Fenster, das man bei Bedarf startet, und einmal als Bildschirmschoner, der dauerhaft läuft. Beide Addons holen ihre Daten **vollständig autonom per REST-API** aus Home Assistant — kein zweiter Addon-Dienst, keine State-Datei, keine Abhängigkeit.

> Hinweis: Beide Addons wurden komplett mit KI-Unterstützung erstellt und gepflegt (OpenClaw-Agent). Quelle und ZIPs: <https://github.com/SkyBird1980/kodi-pv-flow>

## Was die Addons zeigen

Dieselbe Ansicht, zwei Darstellungsarten:

- **PV Ost / PV West** — DC-Leistung der beiden Stringe (mit kWp-Beschriftung)
- **Front PV** — AC-Leistung des Front-Booster/Omnik-Booster (OpenDTU)
- **Kostal WR** — AC-Leistung des Wechselrichters
- **Haus** — aktueller Hausverbrauch
- **Netz** — Netzbezug/-einspeisung (KSEM)
- **Speicher** — Batterie mit Lade-/Entladepfeil und Füllstand
- **Sonnenbahn** — aktuelle Position der Sonne am Himmel; tagsüber heller Himmel mit Sonne, nachts dunkler Himmel mit Sternen und Mond
- Live-Pfeile zwischen allen Boxen zeigen die Fließrichtung, Aktualisierung im 10-Sekunden-Takt (einstellbar)

Fehlende Entitäten werden als „—" angezeigt und bremsen nichts aus — jeder Wert lässt sich in den Einstellungen auf seine eigene HA-Entität umstellen.

## Die beiden Addons

| Addon | ID | Was es tut |
|---|---|---|
| **PV Energiefluss** | `script.pvflow` | Vollbild-Fenster, wird aus dem Addon-Menü gestartet, mit Close-Button (unten rechts) oder Escape/Back beendet — springt danach sauber zurück |
| **PV Energiefluss Bildschirmschoner** | `screensaver.pvflow` | Läuft als klassischer Kodi-Bildschirmschoner, jede Taste beendet ihn sofort |

Beide können **parallel installiert** bleiben und haben getrennte Einstellungen.

## Installation

1. Passende ZIP aus dem Repo-Ordner [`dist/`](https://github.com/SkyBird1980/kodi-pv-flow/tree/main/dist) laden (z. B. `script.pvflow-2.0.12.zip` oder die neueste `screensaver.pvflow-*.zip`).
2. Kodi öffnen → **Einstellungen** (Zahnrad) → **System** → **Add-ons**.
3. **Unbekannte Quellen** aktivieren (die Addons sind nicht im offiziellen Repository).
4. **Add-on-Installieren** → über das Datei-Icon „Von ZIP-Datei installieren" die ZIP auswählen.
5. Einstellungen öffnen: **Add-ons → Meine Add-ons** → Addon → **Konfiguration** → HA-Adresse und Token eintragen (siehe unten).
6. Start:
   - `script.pvflow`: **Add-ons → Programme → PV Energiefluss**
   - `screensaver.pvflow`: unter **Einstellungen → Interface → Bildschirmschoner** als Bildschirmschoner aktivieren; „Zeit bis Aktivierung" prüfen, damit er überhaupt startet.

Updates funktionieren genauso: neue ZIP installieren, Kodi neu starten.

## Home Assistant: Long-Lived Access Token erstellen

Die Addons nutzen die HA-REST-API mit einem **Long-Lived Access Token** — kein Passwort, kein OAuth-Flow:

1. In Home Assistant unten links auf dein **Profil** klicken (Avatar/Name).
2. Nach unten scrollen zum Abschnitt **Long Living Access Tokens** (Langlebige Zugriffstokens).
3. **„Token erstellen"** klicken, einen Namen vergeben, z. B. `Kodi PV Flow`.
4. Den angezeigten Token **sofort kopieren** — er wird nur einmal angezeigt.
5. In Kodi in den Addon-Einstellungen unter **HA-Token (Long-Lived)** einfügen.

Der Token läuft frühestens nach 5 Jahren ab und kann jederzeit im Profil widerrufen werden. Er hat dieselben Rechte wie dein HA-Benutzer — wer den Token hat, kann dein HA lesen/schreiben, also sorgsam damit umgehen.

## Konfiguration (beide Addons)

- **HA-Adresse** — z. B. `http://192.168.1.50:8123`
- **HA-Token** — der Long-Lived-Token von oben
- **Abfrage-Intervall** — Standard 10 s
- **Boxen einzeln an/aus** (PV Ost/West, Kostal, Front PV, Haus, Netz, Speicher)
- **Entitäten pro Wert** frei zuordenbar (Standard: `sensor.wechselrichter_*`, `sensor.opendtu_*`, `sensor.ksem_*`, `sensor.hausenergie_geglattet`, `sun.sun`)
- Beschriftungen (Titel, kWp, Fusszeile) frei anpassbar; `AUS` blendet einen Text aus
- Sonnenbahn-Bogen an/aus, Debug-Modus blendet alle Pfeile ein (praktisch für Screenshots)

## Mitmachen / Feedback

- Repo + Issues: <https://github.com/SkyBird1980/kodi-pv-flow>
- Beide Addons sind MIT-lizenziert.

Viel Spaß und power to you! ⚡
