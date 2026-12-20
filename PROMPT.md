# System-Prompt: `kodi-pv-flow` — Komplettspezifikation und Neuerstellungsvorlage

> Diese Datei ist die vollständige Spezifikation der beiden Kodi-Addons in
> diesem Repo — sie erlaubt den **Komplett-Neubau** beider Addons aus Text
> allein (die einzigen nicht aus Text reproduzierbaren Teile sind die
> generierten PNG-Assets; die erzeugt `gen_assets2.js` deterministisch
> aus sich selbst, siehe §6.10). Zusätzlich enthält sie die verbindlichen
> Änderungsregeln (§10) und die Pitfall-Liste (§11).
>
> **Code ist maßgeblich über die Spezifikation.** Wo diese Datei und der
> Code auseinandergelaufen sind, gewinnt der Code — die betroffene Stelle
> hier korrigieren, nicht den Code „reparieren", ohne Stefan zu fragen.
> Stand dieser Spezifikation: v2.2.11 (20.12.2026).
>
> Das HA-Card-Pendant (`pv-flow-card`, Repo `SkyBird1980/pv-flow-card`) hat
> eine eigene PROMPT.md; die **Card ist die Referenz für Feature-Parität**
> (Verhalten UND Defaults, nicht nur Feature-Vorhandensein).

## 1. Was die Addons sind

- **script.pvflow** — „PV Energiefluss": Vollbild-Fenster (Skin 1080p/720p)
  als Programm-Addon (`xbmc.python.pluginsource`, executable). PV-Flussdiagramm
  (PV 1-4, Haupt-WR, Balkonkraftwerk, Haus, Batterie, Netz) mit animierten
  Pfeilen und Werten in W/kWh. Start aus dem Addon-Menü, Close-Button unten
  rechts oder Escape/Back schließt; danach Rückkehr zum Startfenster über
  einen RunPlugin-Helper (§8).
- **screensaver.pvflow** — „PV Energiefluss Bildschirmschoner II": dasselbe
  Design als Bildschirmschoner (`xbmc.ui.screensaver`, `library="entrypoint.py"`).
  Jede Fernbedienungstaste beendet ihn (§9).
- **repository.kodipvflow** — „PV Energiefluss Repo" (v1.1.0): Repository-
  Add-on, der Update-Kanal für beide Addons (§13.4).

Beide Haupt-Addons holen die Daten **autonom** per REST von einer Home-
Assistant-Instanz (Long-Lived-Token in den Settings) — keine Abhängigkeit
von anderen Addons. Sie müssen sich **identisch verhalten: Feature-Parität
ist das README-Versprechen.**

## 2. Harte Rahmenbedingungen

1. **Keine externen Abhängigkeiten.** Nur `xbmc.python` 3.0.0 (Kodi-Binding)
   plus Python-Stdlib (`urllib.request`, `json`, `math`, `os`, `sys`, `time`,
   `re`, `glob`, `threading`, `struct`, `zlib`). Kein `requests`, kein Build,
   keine Kompilierung — Kodi lädt die `.py`-Dateien direkt.
2. **Zwei selbstständige Addon-Verzeichnisse.** `scene.py`, `chart.py` und
   `pvcommon.py` werden pro Addon-Verzeichnis **kopiert** (nicht addon-
   übergreifend importiert), damit jedes unabhängig installierbar bleibt.
   `pvcommon.py`/`scene.py`/`chart.py` sind in beiden Verzeichnissen
   IDENTISCH (pvcommon: einziger Unterschied ist das `ADDON_ID`-Literal —
   im script-Verzeichnis bewusst nicht als Klartext-Literal gefasst,
   Redactions-Filter). Feature-Änderungen müssen in beide Kopien.
3. **Animation nie zurücksetzen.** Ein globaler Animations-Zeitraum
   `anim_t` (Sekunden) läuft als Instanz-Zustand weiter — Daten-Updates und
   Re-Renders dürfen ihn NICHT zurücksetzen (Card-Lektion: zurückgesetzte
   Zähler waren der Bug, der alles statisch machte). Alle Frame-Auswahlen
   sind reine Funktionen von `(anim_t, Phase)` — nie Zufall (Card-Parität:
   deterministische Phasen aus Index).
4. **Flipbook-Texturen statt Vektor-Animation.** Kodi skinnt mit PNGs:
   Sonne-Strahlen (12 Drehframes), Sterne (4 Helligkeitsstufen), Pfeile
   (4 Dash-Phasen), Batterie-Puls (2 Frames), Wolken (3 Formen). Alle werden
   von `gen_assets2.js` deterministisch erzeugt (§6.10).
5. **Kein `float` in settings.xml.** Kodi kennt nur die Typen aus
   `CGUISettingType` (`text`, `bool`, `select`, `number`, `slider`, `enum`, …)
   — legacy v1. `float` existiert nicht: Kodi loggt
   `failed to parse old setting definition … of type "float"` und verwirft
   das Feld (bzw. bricht die Installation ab). Dezimalwerte gehen in
   `text`-Felder und werden im Code geparst (`parse_capacity_kwh`).
   Settings bleiben **legacy v1** (einfache Text-Labels, Deutsch) — Kodi
   übersetzt Addon-Settings nicht; Format-Migration nie als Nebeneffekt.
6. **Alle user-sichtbaren Texte über `I18N`** (`tr(key)`, `lang_of()`) —
   niemals Deutsch hartkodieren in Addon-/Entrypoint-Code oder Skin-XML.
   Statische XML-Labels sind leer und werden zur Laufzeit gesetzt
   (`_apply_static_texts()`); Zahlen laufen durch `fmt_dec`/`format_watt`/
   `format_kwh`, die Dezimal-/Tausender-Trennzeichen mit der Sprache schalten.
7. **Encoding:** UTF-8 mit CRLF (Code, XMLs, Doku); `pvcommon.py` und
   `changelog.txt` sind NICHT rein ASCII (bestehende Umlaute) — die
   ASCII-Regel gilt für NEUE Inhalte; Byte-Ersetzungen mit ASCII-Strings
   erhalten das UTF-8-Encoding unbeschädigt. Kein BOM in Python-Dateien.
8. **Zwei Rhythmen:** Animation 10 Hz (`ANIM_TICK = 0.1`), Daten-Render
   1 Hz (`TICK = 1.0`), HA-Fetch im Settings-Intervall (§7). Die Szene
   läuft AUCH ohne HA-Daten weiter (Zeit-Fallback), damit sie bei Ausfällen
   nicht einfriert.
9. **Versions-Parallelität:** beide Addons tragen immer DIESELBE Version
   (`pvcommon.VERSION`, `addon.xml`, `changelog.txt`, README-Tabelle).
10. **Git-Identität** (repo-lokal setzen): `SkyBird1980
    <4501443+SkyBird1980@users.noreply.github.com>`.

## 3. Repo-Struktur

```
PROMPT.md               diese Datei
README.md               Nutzer-Doku (Installation, Konfiguration, Versionstabelle)
script.pvflow/          Overlay-Addon
  addon.py              Fenster + Worker-Thread + Plugin-Start/Rückkehr-Helper
  pvcommon.py           reine Helfer + I18N + Pfade (kopiert aus screensaver)
  scene.py              Animations-Logik, rein (kopiert)
  chart.py              Sonnenbahn-Berechnung + PNG-Encoder (kopiert)
  addon.xml             Manifest (pluginsource, metadata, news)
  changelog.txt         deutsch, neueste zuerst
  resources/settings.xml
  resources/skins/DefaultSkin/1080p/main.xml   Layout (≡ 720p, s. §6.1)
  resources/skins/DefaultSkin/720p/main.xml
  resources/skins/DefaultSkin/media/*.png      Assets (s. §6.10)
  test_scene.py         reine Logik-Tests (Subprozess)
  test_scene_entry.py   Fenster-Tests mit Kodi-Mocks (Subprozess)
  gen_assets2.js        Asset-Generator (Node; nur im screensaver-Verzeichnis,
                        wird auf BEIDE media-Verzeichnisse angewandt)
screensaver.pvflow/     Bildschirmschoner-Addon (analog, entrypoint.py statt
                        addon.py; skin-XML heißt screensaver.xml)
repository.kodipvflow/  Repository-Add-on (addon.xml, addons.xml,
                        addons.xml.sha256, icon.png)
dist/                   gebaute Zips (im Repo versioniert):
                        Addon-Zips dist/<id>/<id>-<ver>.zip (+ icon.png und
                        <assets>-Dateien für die Repo-Listenansicht),
                        Repo-Add-on-Zip flach dist/repository.kodipvflow-<ver>.zip
build_zip_script.ps1    baut dist/script.pvflow/script.pvflow-<ver>.zip
build_zip.ps1           baut dist/screensaver.pvflow/screensaver.pvflow-<ver>.zip
build_repo.ps1          baut Repo-ZIP + generiert addons.xml (+ sha256)
verify_zip*.ps1         VERALTET (hardcodierte alte Pfade) — nicht als Beleg
                        für neue Builds zitieren; stattdessen zipfile-Spot-Check
```

Extension Points unterscheiden sich: script.pvflow = `xbmc.python.pluginsource`
(executable, mit Plugin-Start und Rückkehr-Helper); screensaver.pvflow =
`xbmc.ui.screensaver` (`library="entrypoint.py"`, kein Start-Attribut).

## 4. addon.xml / Manifest

Beide Manifeste gleich gebaut, unterscheiden sich nur in:

| Feld | script.pvflow | screensaver.pvflow |
|---|---|---|
| `id` | `script.pvflow` | `screensaver.pvflow` |
| `name` | PV Energiefluss | PV Energiefluss Bildschirmschoner II |
| Extension | `xbmc.python.pluginsource` `library="addon.py"`, `<provides>executable</provides>` | `xbmc.ui.screensaver` `library="entrypoint.py"` |
| summary/description | Vollbild-Addon-Texte | Bildschirmschoner-Texte (je de+en) |

Gemeinsam: `version="2.2.11"` (parallel zu pvcommon), `provider-name="Stefan / Zwicky"`,
`<requires><import addon="xbmc.python" version="3.0.0"/></requires>`,
`<disclaimer lang="de">` (nur privat, KI-Hinweis), `<platform>all</platform>`,
`<assets><icon>icon.png</icon></assets>`.

**`<news>`-Block (Kodi-Addon-Browser):** bei JEDER Änderung mitführen.
Genau EIN Block (Kodi erwartet ein Element — keine angehängten
History-Blöcke), kuratierter Changelog-Digest, neueste Version zuerst,
ASCII, ohne Einrückung; Format wie in `changelog.txt`
(`vX.Y.Z (TT.MM.JJJJ)` + `[NEW]/[CHANGE]/[FIX]/[LAYOUT]`-Bullets).

Die **OpenClaw**-Benennung (OpenClaw-Agent „Zwicky") wurde am
20.12.2026 aus allen aktuellen Inhalten entfernt (Stefan): addon.xml-
Beschreibungen (de/en) und README-Kopfzeile behalten den allgemeinen
KI-Erstellungshinweis, nur die OpenClaw-Klammer fiel raus. Die
allgemeinen KI-Erstellungshinweise **bleiben überall**: der Satz
„Vollstaendig KI-generiert (Code, Grafik, Doku)" in den Disclaimern,
der Beschreibungssatz, der README-Kopf und der historische
Changelog-Kopf in `changelog.txt`. Die OpenClaw-Benennung nicht
wieder einführen.

## 5. Datenmodell

### 5.1 Settings (vollständig — beide Addons identisch)

Legacy-v1-Format, Labels Deutsch (werden von Kodi nicht übersetzt).
Semantik `lbl_*`: **leer = Sprach-Default, `AUS` = aus, Text = Überschreibung.**

| Kategorie | id | Typ | Default | Bedeutung |
|---|---|---|---|---|
| Home Assistant | `ha_url` | text | leer | HA-Adresse (fehlendes `http://` wird ergänzt) |
| | `ha_token` | text (hidden) | leer | Long-Lived-Token |
| | `interval` | number | 10 | Abfrage-Intervall s (Untergrenze 2) |
| Addon | `language` | select `Deutsch\|English` | Deutsch | Sprache + Zahlenformat |
| | `show_sun_chart` | bool | true | Sonnenbahn-Bogen anzeigen |
| | `lbl_footer_kostal` | text | leer | Fußzeile Haupt-WR-Tag (AUS = Teil aus) |
| | `lbl_footer_odtu` | text | leer | Fußzeile BKW-Tag (AUS = Teil aus) |
| | `debug_show_all` | bool | false | Debug: alle Pfeile/Boxen ein (Screenshots) |
| | `ent_autarky` | text | leer | Autarkie-Entität (leer = `sensor.wechselrichter_autarky_day`) |
| PV 1 | `show_pv1` / `ent_pv1` / `lbl_pv1_title` / `lbl_pv1_kwp` | bool/text/text/text | true / `sensor.wechselrichter_dc1_power` / leer / leer | Haupt-String 1 |
| PV 2 | `show_pv2` / `ent_pv2` / `lbl_pv2_title` / `lbl_pv2_kwp` | … | true / `sensor.wechselrichter_dc2_power` / leer / leer | Haupt-String 2 |
| PV 3 (optional) | `show_pv3` / `ent_pv3` / `lbl_pv3_title` / `lbl_pv3_kwp` | … | **false** / **leer** / leer / leer | dritter String |
| PV 4 (optional) | `show_pv4` / `ent_pv4` / `lbl_pv4_title` / `lbl_pv4_kwp` | … | **false** / **leer** / leer / leer | vierter String |
| Haupt WR | `show_kostal` / `ent_kostal_ac` / `lbl_kostal_title` | … | true / `sensor.wechselrichter_ac_power` / leer | WR AC |
| Balkonkraftwerk | `show_front_pv` | bool | true | Box inkl. Pfeile |
| | `ent_front_ac` | text | `sensor.opendtu_ac_power` | AC gesamt |
| | `ent_front_ch1`…`ch4` + `lbl_front_ch1`…`ch4` | text | ch1 `sensor.front_ch1_power`, ch2 `sensor.front_ch2_power`, **ch3 leer**, ch4 `sensor.front_ch4_power` | Kanäle (leer Feld = Kanal aus; Label AUS = Kanal aus) |
| | `lbl_front_title` / `lbl_front_odtu` / `lbl_front_wp` | text | leer / leer / leer | Titel / Herstellerzeile / Wp-Zeile |
| Haus | `show_haus` / `ent_haus` / `lbl_haus_title` / `lbl_haus_verbr` | … | true / `sensor.hausenergie_geglattet` / leer / leer | Verbrauch |
| Netz | `show_netz` | bool | true | |
| | `ent_netz_w` | text | `sensor.ksem_ac_meter_watts` | Leistung |
| | `grid_invert` | bool | false | Vorzeichen umkehren (Zähler zählt Einspeisung positiv) |
| | `ent_netz_hz` / `ent_netz_v_l1` / `ent_netz_v_l2` / `ent_netz_v_l3` | text | `sensor.ksem_ac_meter_hz` / `…_phase_voltage_an` / `…_bn` / `…_cn` | Frequenz + L1-L3 |
| | `lbl_netz_title` | text | leer | |
| Speicher | `show_batt` | bool | true | |
| | `ent_batt_p` | text | `sensor.wechselrichter_battery_power` | Leistung (negativ = laden) |
| | `ent_batt_soc` | text | `sensor.wechselrichter_battery_soc` | Ladezustand % |
| | `ent_batt_kwh` | text | **leer** | aktueller Inhalt kWh — OPTIONAL (leer = SoC × Kapazität) |
| | `lbl_batt_name` | text | leer | Name (AUS = Zeile aus) |
| | `batt_capacity_kwh` | **text** | `0` | Gesamtkapazität kWh (0 = nicht gesetzt; Komma oder Punkt) |

**Zwei Default-Schichten:** settings.xml-`default` UND Code-Fallback-Dict
`BOX_DEFAULTS` (addon.py/entrypoint.py). Nur eine Schicht zu leeren ändert
nichts — die andere füllt weiter einen Wert. Felder mit „leer = aus"-Semantik
(`ent_pv3`, `ent_pv4`, `ent_batt_kwh`, `ent_front_ch3`, `ent_autarky`) haben
BEIDE Schichten leer. Bestandsinstallationen behalten gespeicherte Werte;
Changelog/README müssen sagen, dass der Nutzer das Feld selbst leeren muss.

### 5.2 Entitäten-Abfrage

`ENTITIES_BASE` (immer abgefragt, beide Addons):

```
sun.sun, zone.home,
sensor.wechselrichter_autarky_day,
sensor.wechselrichter_energy_pv1_day,
sensor.wechselrichter_energy_pv2_day,
sensor.opendtu_yield_day,
sensor.opendtu_dc_power,
sensor.keller_wye_connect_three_phase_abcn_meter_ksem_einspeisung_tag
```

Dazu pro Box die konfigurierte Entität (`entities_from()`: Settings-Feld
`ent_<key>`, sonst `BOX_DEFAULTS[<key>]`, leerer Default = nicht abfragen).
`fetch_states()` holt **alle** States in einem Request
(`GET <url>/api/states`, Header `Authorization: Bearer <token>` — Präfix zur
Laufzeit aus `chr()`-Folge zusammengesetzt) und filtert auf die Liste.
Timeout 15 s. Fehlendes URL-Schema wird zu `http://` ergänzt.

**BkW-Leistung in der Fußzeile (seit v2.2.11):** `_metrics` addiert zu
`pv_dc` auch `sensor.opendtu_dc_power` (BkW-Gesamt-DC = Summe der
Kanal-Entitäten; parity zur Card: `bkw_dc`). Die Entität stand bis v2.2.10
nicht in `ENTITIES_BASE` und wurde nie abgefragt (damit immer 0 — „PV
gesamt" zählte effective nur den Haupt-WR). Stefan hat am 20.12.2026
entschieden, dass die Fußzeile das Balkonkraftwerk einschließt; die
Entität ist jetzt in `ENTITIES_BASE`, Regressionstest in
`test_scene_entry.py`.

### 5.3 Labels

- `LABEL_KEYS` (16): `pv1_title`, `pv1_kwp`, `pv2_title`, `pv2_kwp`,
  `pv3_title`, `pv3_kwp`, `pv4_title`, `pv4_kwp`, `front_title`,
  `front_odtu`, `front_wp`, `kostal_title`, `haus_title`, `haus_verbr`,
  `netz_title`, `batt_name`.
- `label_from(addon, key)`: liest `lbl_<key>`; `AUS` → None (Label aus);
  leer → `I18N[lang][key]`; sonst der Text. `LABEL_DEFAULTS` = deutsche
  Referenz (Test-Assertion).
- `channel_label(addon, ch)`: `lbl_front_ch<ch>` == `AUS` oder leeres
  Entitäts-Feld → None (Kanal übersprungen); sonst Präfix `CH<ch>` bzw.
  Nutzer-Text, gefolgt von `%s` für den Watt-Wert.
- **Zahlen niemals ins freie Label-Feld einbacken** — Nutzer müssten sie bei
  jeder Überschreibung neu eintippen. Muster Speicher: Textfeld `lbl_batt_name`
  + Zahlfeld `batt_capacity_kwh`; die runtime-Zusammenstellung zeigt den
  Wert-Teil nur bei Setting > 0.
- Neue labelbare Texte = neuer Key in BEIDEN Sprachblöcken + `lbl_*`-Setting.

### 5.4 Schwellen und Zustandslogik (exakt)

Konstanten (addon.py/entrypoint.py):

| Konstante | Wert | Bedeutung |
|---|---|---|
| `ARROW_MIN_W` | 15.0 | PV-/WR-Pfeile erst sichtbar ab dieser Leistung (und Box an) |
| `BATT_FLOW_W` | 20.0 | `charging = batt_p < -20`, `discharging = batt_p > +20` (**negativ = laden**) |
| `GRID_FLOW_W` | 15.0 | `grid_importing = grid > +15`, `grid_exporting = grid < -15` (nach Invertierung; positiv = Bezug) |
| `SURPLUS_MIN_W` | 30.0 | Überschuss-Bedingung (unten) |
| `GRID_INVERT_DEFAULT` | `'false'` | Setting-Standard: positiv = Bezug |
| `FETCH_TIMEOUT` | 15 s | pro HA-Request |
| `FETCH_INTERVAL_DEFAULT` / `_MIN` | 10 / 2 | Intervall-Setting |
| `TICK` / `ANIM_TICK` | 1.0 / 0.1 s | Daten-Render / Animation |

Zustandslogik (`_metrics`):

- **Vorzeichen Netzwert:** `grid_invert == 'true'` → `grid = -grid`.
  Debug-Override per ENV `PVFLOW_GRID_INVERT` ('true'/'false').
- **Überschuss-Aufteilung** bei Netzeinspeisung (`ex = -grid`):
  `k_ex = ex * k_ac / max(1.0, k_ac + front)`, `f_ex = ex - k_ex`
  (Haupt-WR vs. Balkonkraftwerk anteilig an ihrer AC-Leistung).
- **Pfeil-Gates Extra:** Einspeise-Pfeile zusätzlich ab `k_ex > 5` /
  `f_ex > 5` W; Überschuss-Pfeil nur bei aktiven Boxen haus UND batt.
- **Überschuss-Definition:** `surplus = (front - haus > SURPLUS_MIN_W)
  AND charging AND k_ac < 0`.
- **Tag/Nacht:** `night = elevation <= 0` aus `sun.sun`-Attributen;
  Fallback ohne Attribute: `hour >= 21 or hour < 7`.
- **SoC** geclampt auf 0..100.
- **Speicher-kWh-Priorität:** `ent_batt_kwh`-Entität > `soc/100 × batt_cap` >
  `None` (→ Zeile zeigt nur den Namen). `parse_capacity_kwh`: Komma oder
  Punkt, ≤ 0 oder ungültig → 0.0 (= nicht gesetzt).
- **`od_online`** (Kanal-Zeile BKW): front-Entität ok ODER irgendeine
  Kanal-Entität ok; sonst Text `channelsOffline` („Kanaele offline (WR aus)").
- **PV aktuell (Fußzeile):** `pv_dc` = `dc_pv1..4` (konfigurierte
  Strings; leere Felder = nicht abgefragt = 0) +
  `sensor.opendtu_dc_power` (BkW-Gesamt-DC, hart verdrahtet; = Summe
  der Kanal-Entitäten, Parität zur Card `bkw_dc`). Seit v2.2.11 in
  `ENTITIES_BASE` (siehe 5.2).
- **Tagesenergie (Fußzeile):** `k_day` = `energy_pv1_day + energy_pv2_day`
  (hart verdrahtet), `f_day` = `opendtu_yield_day`, `exp_day` =
  `…ksem_einspeisung_tag / 1000`.
- **Autarkie:** `ent_autarky`-Setting, Default `sensor.wechselrichter_autarky_day`.

### 5.5 I18N-Katalog (vollständig, `pvcommon.I18N`)

| Key | de | en |
|---|---|---|
| `charging` | Lädt | Charging |
| `discharging` | Entlädt | Discharging |
| `idle` | Hält | Idle |
| `gridImport` | Bezug | Import |
| `gridExport` | Einspeisung | Export |
| `chargeSurplus` | Laden - Ueberschuss | Charge - Surplus |
| `channelsOffline` | Kanaele offline (WR aus) | Channels offline (inverter off) |
| `pv1_title` / `pv1_kwp` | PV 1 / 6,15 kWp | PV 1 / 6.15 kWp |
| `pv2_title` / `pv2_kwp` | PV 2 / 6,15 kWp | PV 2 / 6.15 kWp |
| `pv3_title` / `pv3_kwp` | PV 3 / **leer** | PV 3 / **leer** |
| `pv4_title` / `pv4_kwp` | PV 4 / **leer** | PV 4 / **leer** |
| `front_title` | Balkonkraftwerk | Balcony PV |
| `front_odtu` | OpenDTU (Hoymiles) | OpenDTU (Hoymiles) |
| `front_wp` | 3x 430 Wp | 3x 430 Wp |
| `kostal_title` | Haupt WR | Main WR |
| `haus_title` / `haus_verbr` | Haus / Verbrauch (geglättet) | House / Consumption (smoothed) |
| `netz_title` | Netz (KSEM) | Grid (KSEM) |
| `batt_name` | Speicher | Battery |
| `footerAutarky` | Autarkie heute | Self-sufficiency today |
| `footerPvTotal` | PV gesamt | PV total |
| `footerExportToday` | Einspeisung heute | Export today |
| `footerWr` | Haupt-WR heute | Main WR today |
| `footerBkw` | Balkonkraftwerk heute | Balcony PV today |
| `windowTitle` | PV Energiefluss | PV Energy Flow |
| `closeButton` | Beenden | Close |
| `errNoConfig` | HA-Adresse/Token nicht konfiguriert (Add-on-Einstellungen) | HA address/token not configured (add-on settings) |
| `errUnreachable` | HA nicht erreichbar: %s | HA unreachable: %s |
| `setupHint` | Bitte zuerst HA-Adresse und Long-Lived-Token in den Einstellungen eingeben. | Please enter the HA address and long-lived token in the add-on settings first. |
| `waitingData` | Warte auf Daten ... | Waiting for data ... |
| `loopError` | Screensaver-Fehler: %s | Screensaver error: %s |

Format-Helfer (alle mit Sprach-Parameter): `fmt_dec(value, digits, lang)`
(Dezimalpunkt je Sprache), `format_watt` (Tausenderseparator), `format_kwh`
(1 Nachkomma + „ kWh"), `format_kwh_bare`. **`lang` an JEDEM Aufrufort
mitgeben** — ein vergessenes Argument fällt still auf Deutsch zurück; der
en-Format-Test ist das Sicherheitsnetz.

### 5.6 Bezeichnungen (seit v2.2.9 auf beiden Systemen identisch)

WR-Box „Haupt WR" (de) / „Main WR" (en); Haus-Titel ohne Emoji;
BKW-Box-Titel „Balkonkraftwerk" / „Balcony PV" (Key `front_title`);
Fußzeile „Haupt-WR heute" / „Balkonkraftwerk heute"; Settings-Kategorien
„Haupt WR" und „Balkonkraftwerk"; `show_pv3` = „dritter String".

**Bewusst NICHT umbenennen** (Persistenz gespeicherter Nutzerwerte):
Settings-IDs (`lbl_footer_kostal`, `lbl_footer_odtu`, `show_front_pv`,
`ent_front_*`, `lbl_front_*`, `show_kostal`, `ent_kostal_ac`,
`lbl_kostal_title`), interne Variablen/Keys (`_boxes['front_pv']`/
`['kostal']`, `CID_*_FRONT`/`_KOSTAL`, `FRONT_CHANNELS`),
`<news>`-/Changelog-Historie, Wert „OpenDTU (Hoymiles)".

## 6. Szene und Rendering

### 6.1 Koordinatensystem

Designauflösung 1920×1080; ALLE Positionen in Prozent in der Skin-XML —
**1080p ≡ 720p (Dateien identisch), script ≡ screensaver** (Layout ist
auflösungsunabhängig). Skin-XML-Diff script↔screensaver: nur Fenstertyp
(`dialog` vs `window`), kein Close-Button 390 im Screensaver, kein
`<align>center</align>` (9 Zeilen). Beim Verschieben von Boxen MUSS die
abhängige Pfeil-/Label-Anordnung mit (s. §6.4); einzelne left-Werte gehören
auch fremden Controls — Ersetzungen an `<left>…</left><top>…</top>`-Paaren
verankern und Trefferanzahl pro Datei asserten.

### 6.2 Control-ID-Karte (vollständig)

| CID | Zweck |
|---|---|
| 300 / 301 | Banner Tag / Nacht (Vollbild, obere 13,889 %) |
| 310 | Fenstertitel (unten links; statischer Text, Runtime) |
| 311 | Uhrzeit `%H:%M` (unten rechts, immer aktuell) |
| 312 | Versionsanzeige `v<ver>` (oben rechts) |
| 313 | Sonne (`sun.png`, Position per `setPosition`) |
| 314 | Sonnenbahn-Chart (`sun_chart*.png`, Vollbild, statisch/täglich) |
| 320 | Fehlerzeile (Mitte) |
| 330..347 | 18 Sterne (Flipbook-Funkeln; **339 entfällt** — lag im Mond) |
| 350 | Mond (`moon.png`, vor den Sternen) |
| 360..362 | 3 Wolken (Drift per `setPosition`) |
| 365 | Sonnen-Strahlenkranz (Flipbook-Drehung, folgt der Sonne) |
| 370 | Batterie-Puls-Overlay (2 Frames) |
| 390 | Close-Button (NUR script.pvflow) |
| 400/401/402 | PV 1: Wert / Titel / kWp |
| 410/411/412 | PV 2: Wert / Titel / kWp |
| 420/421/422/423/424 | BKW: Wert AC / Kanalzeile / **Titel** / Hersteller / Wp |
| 430/431/432 | Haupt-WR: Wert AC / DC-Zeile / Titel |
| 435/436/437/438 | PV 3: Panel / Titel / Wert / kWp |
| 440/441/442 | Haus: Wert / Titel / Verbrauchszeile |
| 450 | Batterie-Outline |
| 451/452/453/454/455/456 | Speicher: SoC % / Leistung / „Lädt" / „Entlädt" / „Hält" / Info-Zeile (Name \| kWh / Kap) |
| 460/461/462/463/464/465 | Netz: Wert / Bezug / Einspeisung / Idle / L1-L3-Hz-Zeile / Titel |
| 470/471 | Fußzeile: Summary / Tageszeile |
| 475/476/477/478 | PV 4: Panel / Titel / Wert / kWp |
| 490..495 | Box-Panels: PV1, PV2, BKW, Haupt-WR, Haus, Netz |
| 500..509, 515, 516 | Pfeile (s. §6.4) |
| 510/511/512 | Pfeil-Labels: Einspeisung K / Einspeisung F / Überschuss |
| 600 + 4×stufe + mod | Batterie-Fill-Textur (21 Stufen × 3 Modi, §6.7) |

Phantom-IDs (nie defined, `_ctrl`-Vorfilter fängt sie): **339, 466, 467**.
**422 ist seit v2.2.9 ein ECHTER Control** (BKW-Titel) — keine Phantom-Liste
mitzählen. Phantom-Liste steht auch als Test-Assertion in
`test_scene_entry.py` — beim Verdrahten eines Phantom-Ids die Test-Liste
mitziehen.

### 6.3 Box-Geometrie (1080p ≡ 720p)

Alle Werte `left / top / width × height` in %:

| Box | Panel | Titel | Wert | Sub |
|---|---|---|---|---|
| PV 1 | 490: 10 / 18.561 / 15.556×11.364 | 401: 10 / 19.461 | 400: 10 / 21.561 (3.6 %) | 402: 10 / 25.761 |
| PV 2 | 491: 29.556 / 18.561 / 15.556×11.364 | 411: 29.556 / 19.461 | 410: 29.556 / 21.561 | 412: 29.556 / 25.761 |
| PV 3 | 435: 47.778 / 18.561 / 15.111×11.364 | 436: 47.778 / 19.461 | 437: 47.778 / 21.561 | 438: 47.778 / 25.761 |
| PV 4 | 475: 10.444 / 56.818 / 15.111×11.364 | 476: 10.444 / 57.718 | 477: 10.444 / 59.818 | 478: 10.444 / 64.018 |
| BKW | 492: 69.271 / 14.815 / 22.396×15.741 | 422: 69.271 / 15.556 | 420: 69.271 / 19.815 (4.074) | Kanal 421: 69.271 / 24.074; Hersteller 423: 69.271 / 17.593; Wp 424: 69.271 / 26.667 |
| Haupt-WR | 493: 27.959 / 36.111 / 18.75×14.815 | 432: 27.959 / 37.407 | 430: 27.959 / 40 (4.444) | DC 431: 27.959 / 44.815 |
| Haus | 494: 58.333 / 35.648 / 19.792×15.741 | 441: 58.333 / 37.037 | 440: 58.333 / 39.63 (4.63) | verbraucht 442: 58.333 / 44.63 |
| Speicher | Outline 450: 33.688 / 54.167 / 7.292×24.259 | — | 451: 29.522 / 58 (15.625×3.5); 452: 29.522 / 62.5; Zustände 453/454/455: 29.522 / 66.5 | Info 456: 25.355 / 80 (23.958×2.407) |
| Netz | 495: 66.667 / 57.407 / 25×19.444 | 465: 66.667 / 58.704 | 460: 66.667 / 61.296 (4.444) | Zustand 461/462/463: 66.667 / 65.926; Hz-Zeile 464: 66.667 / 69.259 |

Szene: Banner 300/301 (0/0, 100×13.889); Sonne 313 + Strahlen 365
(46 / 3, 8×8); Mond 350 (46.823 / 0.556, 6.25×11.111); Wolken 360
(6 / 1.5, 9×4.63), 361 (46 / 4.5, 12×6.173), 362 (78 / 7.5, 7×3.6);
Sterne 1.4×2.593 an festen Plätzen (Tabelle in der XML); Chart 314
(Vollbild); Uhr 311 (66.667 / 96.481, 31.25×2.778); Titel 310
(2.083 / 96.481, 31.25×2.778); Modus 312 (68 / 2, 30×5); Fehler 320
(13.542 / 46.759, 72.917×3.704); Close 390 (80 / 95.8, 9.5×3.4, nur script).
Fußzeile: 470 (5.208 / 88.333, 89.583×2.963), 471 (5.208 / 91.481, …).

WR/Speicher-Cluster mittig unter PV 2 (Center 37.334 %): Kostal-Box
`left=27.959%` W=18.75, Batterie `left=33.688%` W=7.292, Labels 451-456
`left=29.522%`/`25.355%`.

### 6.4 Pfeile (vollständige Liste mit Gates)

Alle Pfeile 3.333×5.926 % außer 502 (10.65×5.926). Gate immer: Box an
UND Schwellerfüllung. `ARROW_TEX` ordnet CID → (Textur-Basis,
Dash-Phasenversetzung); Textur `arrow_<basis>_p<0..3>.png`. Farbpschema wie
die Card: ALLE vier PV-DC-Flüsse sind **amber** (Richtung bleibt pro String:
rd = rechts-runter, ld = links-runter, d = runter, u = hoch, ru = rechts-hoch,
lu = links-hoch).

| CID | Pfeil | Textur | Offset | Gate (zusätzlich zur Box) |
|---|---|---|---|---|
| 500 | PV 1 → Haupt-WR | `rd_amber` | 0.00 | `dc_pv1 ≥ 15` |
| 501 | PV 2 → Haupt-WR | `d_amber` | 0.25 | `dc_pv2 ≥ 15` |
| 515 | PV 3 → Haupt-WR | `ld_amber` | 0.50 | `dc_pv3 ≥ 15` (Box pv3) |
| 516 | PV 4 → Haupt-WR | `ru_amber` | 0.75 | `dc_pv4 ≥ 15` (Box pv4) |
| 502 | Haupt-WR → Haus | `r_ac_long` | 0.50 | `k_ac ≥ 15` |
| 503 | BKW → Haus | `ld_ac` | 0.75 | `front ≥ 15` |
| 506 | Netz → Haus (Bezug) | `lu_imp` | 0.25 | `grid_importing` |
| 504 | Haupt-WR → Netz (Einspeisung) | `rd_exp` | 0.00 | `grid_exporting` UND Boxen netz+kostal UND `k_ex > 5` |
| 505 | BKW → Netz (Einspeisung) | `d_exp` | 0.50 | `grid_exporting` UND Boxen netz+front UND `f_ex > 5` |
| 507 | Überschuss (→ Speicher) | `ld_sur` | 0.00 | Boxen haus+batt UND `surplus` (§5.4) |
| 508 | Netz → Speicher (laden) | `d_chg` | 0.75 | `charging` |
| 509 | Speicher → Netz (entladen) | `u_dis` | 0.50 | `discharging` |

Positionen: 500 (25.715 / 30), 501 (35.667 / 30), 502 (47.25 / 40.556),
503 (73.073 / 30.093), 504 (54.062 / 50.926), 505 (79.323 / 41.019),
506 (71.51 / 51.389), 507 (55.104 / 30.833), 508 (37.335 / 49.537),
509 (34.001 / 49.537), 515 (45.65 / 30), 516 (25.6 / 51.2).
Pfeil-Labels (statisch, folgen dem Pfeil-Gate): 510 (57.708 / 52.407,
Einspeisung K, Text `gridExport`), 511 (82.917 / 42.778, Einspeisung F),
512 (44.76 / 46, Überschuss, Text `chargeSurplus` — Farbe FF24BFBB =
[36,191,187], daher Textur-Basis `ld_sur`).

`debug_show_all`-Setting: ALLE Pfeile + Labels ein, unabhängig von Werten/
Schwellen/Box-Schaltern (Screenshots/Demo) — in `_render_arrows` und
`_render` (Box-Schleife) beachtet.

Neue Pfeil-Basis = Eintrag in `COLORS` + `USED` in `gen_assets2.js`,
`node gen_assets2.js` im Screensaver-Addon (deterministisch, nur neue
Dateien), neue PNGs zu BEIDEN Addon-media-Verzeichnissen kopieren,
`ARROW_TEX`-Eintrag (cid → Basis) in addon.py/entrypoint.py + Init-Textur im
Skin-XML (`arrow_<basis>_p0.png`) umstellen — Runtime setzt sonst die alte
Basis. (`u_amber` wird von `USED` erzeugt, ist aber keinem CID zugeordnet —
historisch.)

### 6.5 Sonne: Abbildung und Physik

**Eine Abbildung für Sonne UND Bogen.** `sun_position(elev, azim)` (Addon)
und `chart.sun_xy(elev, azim)` (Bahn) nutzen dieselbe Koordinatenquelle:

- x: `deg = azim − 90` (Ost = 0), `screen_x = clamp(deg/180, 0, 1)` —
  **KEINE >300°-Faltung** (das alte Folding klemmte den Sommer-Sonnen-
  untergang Az ~305-315° fälschlich links; Fix v2.2.5 / Card v20261219g).
  Azimut < 90 klemmt links, > 270 rechts (gewollt). Regressionstests in
  beiden `test_scene_entry.py` (Az 90 → 0, Az 180 → 0.5, Az 270 → 1,
  Az 305 → 1, Az 225 → 0.75; Bogen: Az 305 → Breite).
- y: `frac = clamp(elev/90, 0, 1)`, `screen_y = SUN_Y_HORIZON − frac ×
  (SUN_Y_HORIZON − SUN_Y_ZENIT)` mit `SUN_Y_HORIZON = 0.10`,
  `SUN_Y_ZENIT = 0.015`. **Kodi nutzt hier eine LINEARE y-Skala** (hoher
  Bildschirm) — bewusst unterschiedlich zur Card (sqrt, flacher
  Himmelstreifen). Nie Formeln erfinden — die Sonne muss auf dem Bogen liegen.
- Größe: `SUN_SIZE_MIN = 0.15` (Zenit) … `SUN_SIZE_MAX = 0.22` (Horizont),
  geclampt 0.01..0.3.

`_render_sun`: Sonne + Strahlenkranz (365) teilen Position; bei Nacht /
fehlenden Attributen / `elev ≤ 0` beide versteckt. `setPosition` erwartet
PIXEL (nicht 0..1-Werte — historischer Bug: Sonne blieb auf XML-Position);
Position wird auf Fenstergöße gerechnet und auf die Control-Fläche begrenzt.

**Bahn-Physik** (`chart.py`, Port der Card-Logik `pvcElevAzim`/`pvcSunPath`):
Deklination `23.44 × sin(2π(284+N)/365)`, Stundenwinkel `15°×(hour−12)`,
`elev_azim(lat, lon, day, hour)` → (Elevation, Azimut HA-Konvention
0=Nord/90=Ost/180=Süd/270=West); Längengrad-Korrektur der wahren Ortszeit
bewusst weggelassen (Bahn soll zur angezeigten Uhrzeit passen).
`todays_path`: 5-Minuten-Schritte, nur `elev > 0`. Breite/Länge aus den
`zone.home`-Attributen.

`_update_sun_chart` (einmal täglich, sobald `zone.home` da): Bahn als
**timestamp-benannte** PNG (`sun_chart_<epoch>.png`) nach media schreiben —
Kodi cached Texturen NACH DATEINAMEN, eine überschriebene `sun_chart.png`
würde nie neu geladen. Erfolg → `_tex_cache`-Eintrag leeren + `_tex()` auf
neuen Namen. Chart-Sichtbarkeit: `show_sun_chart`-Setting AND nicht Nacht.
Fehlt `zone.home` oder schlage ich fehl: Render darf nicht sterben
(try/except + LOGWARNING).

### 6.6 Animationen (`scene.py`, 10-Hz-Takt in `_render_scene`)

| Element | Regel |
|---|---|
| Konstanten | `ANIM_FPS 10`, `SUN_RAY_FRAMES 12` / `SUN_RAY_PERIOD 24 s`, `STAR_FRAMES 4`, `STAR_BASE 0.55` / `STAR_AMP 0.40`, `DASH_FRAMES 4` / `DASH_PERIOD 1.2 s`, `BATT_PULSE_PERIOD 1.6 s`, `CLOUD_SPEED 0.012` Breiten/s, `CLOUD_WRAP_PAD 0.25` |
| Sterne | Phase `(i×0.47) % 3.2`, Dauer `2.6 + (i%4)×0.5` s; Opazität `0.55 + 0.40×sin(2π(anim_t+phase)/dur)` → Frame `clamp(int(op×4), 0, 3)` (Card-Formel 1:1) |
| Wolken | `x = (x0 + anim_t×0.012) % span`, `span = 1 + 2×0.25`; Start `(i+0.5)/count`; `pos_x = frac×screen_w − 0.25×screen_w` (Wrap außerhalb); nur bei Tag; Y bleibt |
| Sonnen-Strahlen | Frame `(anim_t/24 % 1) × 12 % 12`; nur wenn Sonne sichtbar (`rays.isVisible()`) |
| Pfeile | `dash_frame(anim_t, offset)` — **zeitinvertiert**: `(4−1 − int(frac×4)) % 4`, damit der Fluss zur SPITZE läuft (Generator schiebt das Muster zum Schwanz; Niemals nur die Generator-Seite „reparieren" ohne Code-Seite umzudrehen — beide Änderungen hebt sich auf). Nur für sichtbare Pfeile. |
| Batterie-Puls | `frac = (anim_t/1.6) % 1` → Frame 0 (< 0.5) / 1; nur bei aktiver batt-Box UND (charging OR discharging) |
| Tag/Nacht-Wechsel | Banner + Sterne/Mond/Wolken umschalten; beim Wechsel Sterne-Frame-Cache leeren |

Jeder GUI-Schreibruf geht nur bei echter Änderung gegen einen
Zustands-Cache (`_star_frames`, `_cloud_x`, `_dash_frames`, `_ray_frame`,
`_pulse_frame`, `_tex_cache`) — das bewährte Worker-Thread-Muster.

### 6.7 Batterie-Fill (Flipbook-Matrix)

CID `600 + 4×stufe + mod` (stufe 0..20 = 0..100 % in 5-%-Schritten,
mod 0=chg / 1=dis / 2=idle); Textur `batt_fill_<mode>_<000..100>.png`.
Pro Render nur die aktive Zelle sichtbar (Wechsel über `_batt_sel`-Cache).
SoC-Zeile `451` (`<n> %`), Leistungs-Zeile `452` (`+`/`−` Vorzeichen nach
Ladegericht), Zustands-Labels 453/454/455 (statische Texte aus I18N),
Info-Zeile `456`: `Name | <kwh> kWh / <cap> kWh` — Kapazitäts-Teil nur bei
Setting > 0, kwh-Wert-Teil nur wenn konfiguriert (Entität ODER Kapazität),
`lbl_batt_name` = AUS → ganze Zeile aus.

### 6.8 Fußzeile

- Zeile 470 (Summary): `Autarkie heute <n> %   |   PV gesamt <W> W   |
  Einspeisung heute <kWh> kWh` (Textbausteine aus I18N; `PV gesamt` =
  `pv_dc` — Haupt-WR-Strings + BKW-Gesamt-DC, siehe 5.4).
- Zeile 471 (Tageszeile): `Haupt-WR heute <kWh> kWh` IMMER (solange
  `lbl_footer_kostal` ≠ AUS); `Balkonkraftwerk heute <kWh> kWh` nur wenn
  BKW-Box aktiv UND `lbl_footer_odtu` ≠ AUS; beide Texte anpassbar
  (leer = I18N-Default); beide AUS → ganze Zeile versteckt.

### 6.9 Statische Texte (`_apply_static_texts`)

Die im Skin-XML leeren Labels werden zur Laufzeit (onInit + bei
Sprachwechsel) gesetzt: 453/454/455 (`charging`/`discharging`/`idle`),
461/462 (`gridImport`/`gridExport`), 463 bleibt leer (Idle-Strich „-" aus
XML), 510/511 (`gridExport`), 512 (`chargeSurplus`), 310 (`windowTitle`),
390 (`closeButton`, nur script). Dynamische Texte (Box-Titel, Fußzeile,
Werte) setzt der Render-Pfad selbst.

### 6.10 Assets (`gen_assets2.js`, Node)

Deterministischer PNG-Generator (reines JS, eigene `Img`-Klasse, kein
Bildde-pipeline): Himmel Tag/Nacht-Verläufe, 4 Stern-Stufen,
3 Wolkenformen, Mond, Sonne + 12 Strahlenframes, Batterie-Outline +
Fill-Matrix (21×3) + Pulse, Panels, Banner, Pfeile.

- `COLORS`: amber [245,158,11], ac [251,191,36], chg [52,211,153],
  dis [167,139,250], imp [239,68,68], exp [34,197,94], sur [36,191,187].
- `USED` (Pfeil-Basen): `d_chg, d_exp, ld_ac, ld_amber, lu_imp, rd_amber,
  rd_exp, u_dis, d_amber, u_amber, ru_amber, ld_sur` — je 4 Dash-Phasen
  (`DASH 8, GAP 6`, Leinwand 64 px); `r_ac_long` separat
  (`makeDashArrowLong`, DASH 16 / GAP 12, 256×64).
- Laufort: `node gen_assets2.js` im screensaver.pvflow-Verzeichnis;
  Ergebnisse zu BEIDEN `resources/skins/DefaultSkin/media/` kopieren.
- `sun_chart.png` ist NICHT statisch im Repo, sondern wird zur Laufzeit
  berechnet (§6.5).

## 7. Render-Loop, Thread, Control-Helfer

### 7.1 `_loop` (Worker-Thread, daemon)

Zwei Rhythmen in einer Schleife (`_stop.wait(ANIM_TICK)`):

1. **Fetch** im Settings-Intervall (`_fetch_interval`, min 2 s):
   `_fetch_own()` → `(states, None)` oder `(None, fehler_text)`. Erfolg →
   Fehlerzeile aus, Sonnenbahn-Check (`_update_sun_chart`, frühestens
   täglich). Fehler bei `states is None` → `_err()`; bei bekannten Staaten
   bleiben letzte Werte sichtbar.
2. **Daten-Render** (`_render`, 1-s-Takt, nie öfter): Box-Schalter live aus
   Settings (incl. `debug_show_all` → alle an), Sprache live nachziehen
   (Wechsel → `_apply_static_texts`), dann `_metrics` → `_render_sun` →
   `_render_sun_chart` → `_render_panels` → `_render_battery` →
   `_render_grid` → `_render_arrows` → `_render_footer`. Sonne/Chart in
   eigenen try/except (dürfen Haupt-Render nicht killen). Ohne Daten:
   `_err('Warte auf Daten ...')`.
3. **Animation IMMER** (unabhängig von Daten): `_anim_t += ANIM_TICK`,
   `_render_scene()` — mit Zeit-Fallback für Tag/Nacht, wenn `_m is None`.
4. **Uhrzeit IMMER** (`CID_CLOCK`, `%H:%M`) — unabhängig von HA-Daten,
   Fehlerzuständen oder Render-Pfaden.

Loop-Aus: `_stop`-Event ODER `_monitor.abortRequested()` (xbmc.Monitor).
Jede Iteration in try/except (`loopError`-Text) — der Loop darf nicht
sterben.

### 7.2 `onInit` (jeder Schritt fehlertolerant)

1. `ClearTextureCache` (Kodi cached Texturen nach PFAD; nach Addon-Update
   mit neuer Datei gleichem Pfad sonst die alte — „Sohne ohne Gesicht").
2. Alle `INITIALLY_HIDDEN`-Controls verstecken (Banner Nacht, Fehler, Modus,
   Sonne, Chart, Mond, Sterne, Wolken, Strahlen, Puls, alle Box-Labels
   401-402/411-412/422-424/432/441-442, Zustands-Labels 453-455/461-464,
   Panels 490-495, Pfeile+Labels 500-512, PV3/PV4-Controls, alle 63
   Fill-Texturen).
3. Sprache lesen + `_apply_static_texts()`.
4. Versionsanzeige `v<ver>` (312).
5. `xbmc.Monitor()` für Shutdown-Beobachtung.
6. Fokus auf Close-Button (390) — Escape/Back/Enter/X lösen ihn aus.
7. Worker-Thread starten.

### 7.3 Control-Helfer (das Cache-Muster)

- `_ctrl(cid)`: Vorfilter gegen `_known_cids` (aus `_scan_skin_cids()`:
  Vereinigung aller `id="\d+"` aus den mitgelieferten Skin-XMLs, Muster
  `*.xml`, `*/*.xml`, `*/*/*.xml`; Scan-Fehler → leere Menge → kein
  Vorfilter) DANN `getControl()` + `isVisible()`-Probe als 2. Absicherung.
  **Warum der Vorfilter:** `getControl()` mit unbekannter ID lässt Kodi aus
  C++ `Non-Existent Control <id>` loggen — nicht aus Python unterdrückbar,
  nicht mal die isVisible()-Existenz-Probe unterdrückt ihn. Tests bauen die
  Dialog-Instanz per `__new__` ohne `__init__`, `_ctrl()` liest das Set
  deshalb über `getattr(self, '_known_cids', None)`.
- `_lbl(cid, text)`: setLabel nur bei echter Änderung.
- `_vis(cid, show)`: setVisible nur bei echtem Wechsel.
- `_tex(cid, name)`: setImage nur bei Pfad-Wechsel (`_tex_cache`).
- `_show_label(cid, text, box_on)`: Text None → verstecken; sonst Text +
  Sichtbarkeit = box_on.
- `_err(text)` / `_show_mode(text)`: Fehlerzeile / Modus-Zeile.

### 7.4 Fenster-Leben (script.pvflow)

Close-Button (390) ODER Klick auf 146 (virtuelles Fenster „Programm
Addons", Kodi sendet beim Schliessen oft einen Klick darauf) ODER
Escape/Back/Previous-Menu (keyCodes 10/92/275) ODER onControllerBack →
`_exit()` → `close()`. `onUnload` → `shutdown()` (Stop-Event + Thread-Join
1 s). Zusätzliches `dlg.shutdown()` in `main()` nach `doModal()` — falls
Kodi das Fenster ohne onUnload schließt, sonst wartet CPythonInvoker bis
zum Kill („script didn't stop in 5s").

## 8. script.pvflow: Plugin-Start und Rückkehr-Helper

`main()`-Ablauf:

1. `argv` loggen; **Helper-Modus** erkennen: `_return_target_from_argv()`
   sucht `return-(\d+)$` in JEDEM Element von `sys.argv` (ab Index 0 —
   Kodi 22 legt die Plugin-URL bei Skript-Starten auf `argv[0]`).
   Treffer → Helper-Instanz: Marker löschen, `_run_return(target)`,
   **return ohne Dialog** (nie das Hauptfenster öffnen — Endlosschleife).
   Loses `return-\d*` ohne Ziffern → Fallback-Ziel 10000.
2. Normal-Start: `ha_url`/`ha_token` aus Settings; fehlen → `openSettings()`
   erneut fragen, weiterhin leer → Dialog `setupHint`, return.
3. `prev_window` merken: `getCurrentWindowId()`, Fenster 146 (virtuelles
   Plugin-Startfenster, Sackgasse) bis 10×0.2 s überspringen; nur IDs aus
   `PREVIOUS_WINDOWS = (10000, 10001, 10041, 10049)` übernehmen, sonst 0.
4. `PVFlowDialog('main.xml', addon_path(), 'DefaultSkin').doModal()`,
   danach `shutdown()` + `del dlg`.
5. Rückkehr: Ziel = `prev_window` oder 10000; Ziel 10001 (MyPrograms mit
   kapitem Plugin-Listing) → auf 10000 umleiten. Marker-Datei
   (`.pvflow_return_target`, Inhalt `<epoch> <target>`) nach
   `special://temp/` schreiben (nur Ablage — **nie Start-Quelle**, s. Rule 7),
   dann `RunPlugin(plugin://script.pvflow/return-<target>)`.
   Warum Helper: `ActivateWindow`/`ReplaceWindow` aus einem laufenden
   Plugin-Skript wird abgelehnt, solange der Busy-Dialog aktiv ist
   („Activate of window 'X' refused because there are active modal
   dialogs").
6. `_run_return(target)`: bis 3 s auf Fenster-Wechsel pollen (Hauptfenster
   muss weg sein), dann bis 8 Versuche `ReplaceWindow(<target>)` mit
   0.5-s-Pause + `getCurrentWindowId()`-Verifikation (ReplaceWindow ersetzt
   das kaputte MyPrograms-Fenster statt sich darüber zu stapeln).

`_special_temp()`: erst `xbmcvfs.translatePath`, Fallback `xbmc.translatePath`
(zeigt in Kodi 22), leeres Ergebnis = Fehler → None. Marker nur in
`special://temp/` (guaranteed beschreibbar; Addon-Datenverzeichnis schlug
fehl).

**Log-Signatur für einen abgefangenen Normal-Start:** argv-Modus `1`
(URL ohne `return-`) + `return-helper gestartet` + fehlende
`addon start v…`/`prev_window`-Zeilen.

## 9. screensaver.pvflow: Unterschiede zu script.pvflow

- `entrypoint.py` statt `addon.py`; Klasse `PVFlowScreensaver`,
  Skin-XML `screensaver.xml` (`<window type="window">`, kein Close-Button
  390, kein `<align>center</align>` — sonst identisches Layout).
- **Exit-Monitor:** innere Klasse `ExitMonitor` mit
  `onScreensaverDeactivated()` → Exit-Callback → `_exit()`; im `xbmc.Monitor`
  registriert. JEDE Fernbedienungstaste beendet den Screensaver. Kein
  `onClick`/`onKeyDown`/`onControllerBack`, kein Close-Button-Fokus.
- `main()` minimal: Log + `PVFlowScreensaver('screensaver.xml', …).doModal()`
  + `shutdown()` + `del dlg`. Kein Rückkehr-Helper, kein Marker, kein
  prev_window — Kodi kehrt vom Screensaver von selbst zurück.
- Alles andere (Settings, Entitäten, Metriken, Render, Szene) ist
 zeilenweise parallel zu addon.py — Änderungen IMMER in beiden.

## 10. Verbindliche Regeln für Änderungen

1. **Feature-Parität:** jede funktionale Änderung in BEIDE Addons
   (Settings, Skin-XMLs in BEIDEN Auflösungen, pvcommon/scene/chart-Kopien,
   Tests). Einseitige Änderungen brechen das README-Versprechen still.
   **Parität heißt Verhalten + Defaults, nicht nur Feature-Vorhandensein:**
   zitiert Stefan ein Verhalten der Card als Referenz, dann Card-Rechenzeile
   UND Editor-Defaults gegen das Addon diffen. Prüfdreiklang:
   Berechnungs-Priorität, Leer-Zustands-Rendering, Default-Werte.
2. **Versionierung — bei jeder funktionalen Änderung bumpen, 4 Stellen pro
   Addon:** `pvcommon.py` (`VERSION` — daraus leiten die Build-Skripte den
   Zip-Namen ab, Zips NIEMALS von Hand benennen), `addon.xml` (`version`),
   `changelog.txt` (Eintrag mit Datum, vor dem neuesten einfügen, Stil des
   neuesten Eintrags matchen), README (Versionstabelle). Dazu der
   `<news>`-Block in BEIDEN `addon.xml` (genau EIN Block, kuratierter
   Digest, ASCII, neueste zuerst). Doc-only-Änderungen (Doku, README,
   PROMPT.md): commit + push genügt, kein Bump, kein Release.
3. **Settings-Typen:** nur `CGUISettingType`-Typen; **kein `float`**
   (Dezimate → `text` + Code-Parsing). Legacy v1 beibehalten.
4. **Label-Semantik:** leer = Sprach-Default, `AUS` = aus, Text =
   Überschreibung. Neue labelbare Texte: Key in BEIDE Sprachblöcke +
   `lbl_*`-Setting. Zahlen nicht ins Label-Feld einbacken (Name-Feld +
   Zahlfeld trennen).
5. **Batteriemodell:** `lbl_batt_name` + `batt_capacity_kwh` eigenständig;
   `ent_batt_kwh` OPTIONAL — leer = SoC × Kapazität; **keine Default-Werte
   ins Kapazitätsfeld** (Stefan-Direktive: „Der Benutzer soll keine
   Fehlbenennung durchführen können, indem er nicht die Speicherkapazität
   einträgt.").
6. **Optionale Boxen bekommen KEINE erfundenen Anzeigewerte als Defaults**
   (Stefan, 19.12.): PV-3/4-kWp-Subs und `batt_kwh`/`front_ch3` sind leer —
   Platzhalter-Features, in vielen Anlagen existieren diese Strings/Entitäten
   gar nicht. Der '4,60 kWp'-Default wurde am 19.12. eingeführt und sofort
   wieder zurückgenommen — nie wieder einführen.
7. **Sprache:** Setting `language` (Deutsch/English) übersetzt ALLE
   Anzeigetexte und schaltet das Zahlenformat um — 1:1 nach `PVC_I18N` der
   Card. Vorrang: manuelles Label > Sprach-Default. `lang`-Argument bei
   Format-Helfern MITgeben (sonst still deutsches Komma im englischen Modus;
   en-Format-Test als Netz).
8. **Rückkehr-Helper nur aus der URL:** `return-<id>` in `sys.argv`
   (ab Index 0). Die Marker-Datei ist NIE Start-Quelle — ein Normal-Start
   weniger als 60 s nach dem letzten Beenden wurde früher in die
   Helper-Schiene gekapert. Der Helper räumt den Marker beim Start weg.
9. **Control-Zugriff mit Vorfilter:** `_ctrl()` filtert gegen
   `_scan_skin_cids()` VOR `getControl()` (C++-Logspam nicht unterdrückbar).
   Phantom-IDs respektieren (339/466/467) — keine blinden Skin-Änderungen zu
   deren „Fix". Neue Phantom-IDs: Test-Liste mitziehen.
10. **Pfade und Temp-Dateien:** `xbmcvfs.translatePath` (nicht
    `xbmc.translatePath` — in Kodi 22 weg). Temp nur in `special://temp/`.
    **Niemals direkt in Addon-Datenverzeichnisse schreiben** (NAS-Rück-
    schreibcache).
11. **Sonnen-Abbildung:** EINE Koordinatenquelle für Sonne UND Bogen;
    **KEINE >300°-Faltung** (Regressionstests vorhanden). y-Skala Kodi
    linear, Card sqrt — bewusst unterschiedlich, nicht „angleichen".
12. **Dash-Flipbook zeitinvertiert abspielen** (`scene.dash_frame`);
    Generator und Code-Seite niemals einzeln „reparieren".
13. **Renaming/Entfernen eines Settings-Key** verwaist gespeicherte Werte
    Bestandsinstallationen (Kodi behält sie unter alter id). Ersatzfeld in
    Changelog UND README benennen.
14. **Zwei Default-Schichten** bei „leer = aus"-Settings: settings.xml UND
    `BOX_DEFAULTS` — beide leeren oder es wirkt nichts (s. §5.1).
15. **Encoding/Git:** UTF-8 + CRLF, kein BOM; Git-Identität repo-lokal;
    ASCII für NEUE Inhalte in pvcommon/changelog/addon.xml-`<news>`.
16. **Outbound-Gates:** Commit, Push, Tag, Release erst nach explizitem OK
    von Stefan. Lokale Arbeit (Edits, Tests, Zips, Release-Notes-Entwurf)
    läuft ohne Rückfrage. **Ausnahme (Stefan, 19.12.):** Bugfixes, die
    Stefan selbst auf seinem Gerät testen muss, direkt
    committen/pushen/releasen — Rückfrage wäre Verzögerung. Installation auf
    seinen Geräten ist SEINE Aufgabe (Kodi: Zip aus dist/ oder Repo-Kanal;
    Kopie nach `Z:` mit Hash-Abgleich ok).
17. **Versionen nie aus dem Gedächtnis:** vor jedem Release
    `gh release list -R SkyBird1980/kodi-pv-flow -L 3` + `git log
    --oneline -5`; Clone kann hinten liegen → pullen.
18. **Kein Branding ohne Erlaubnis:** 'Made with Hermes'-Footer (🦞) nie in
    Git-Inhalte ohne explizites OK. OpenClaw-Benennung: seit 20.12.2026 aus
    addon.xml-Beschreibungen/README entfernt (Stefan); die allgemeinen
    KI-Erstellungshinweise (Disclaimer „Vollstaendig KI-generiert",
    Beschreibungssaetze, README-Kopf, changelog.txt-Kopf) BLEIBEN — die
    OpenClaw-Benennung nicht wieder einführen.
19. **Repository-Add-on:** `addons.xml` + `addons.xml.sha256` NUR per
    `build_repo.ps1` generieren (liest VERSION aus pvcommon.py, assertet
    Gleichheit mit addon.xml), bei jedem Addon-Release mitcommitten.
    Feste Vorgaben s. §13.4.
20. **Doku mitziehen:** Änderungen an Optionen, Entitäts-/Label-Keys,
    Defaults oder Anzeigetexten → README (Konfig-Beispiele, Defaults,
    Migrationshinweis) im selben Commit. In dieser Datei die betroffenen
    Tabellen zeilenweise aktualisieren statt Prosa danebenzuhängen;
    Regeländerungen gehören in §10. Blöcke/Funktionen referenzieren,
    NIEMALS Zeilennummern (sie driften).
21. **Arbeitsweise:** Datei vollständig lesen, Verständnis bestätigen, dann
    kleine gezielte Änderungen (kein Komplett-Rewrite ohne Grund). Patch-
    Anker aus RAW BYTES (`open(path,'rb').read().split(b'\r\n')`), nie aus
    Zusammenfassungen; Alles-oder-nichts-Schreiben mit `count == 1`-Assert
    pro Anker. Zeilenenden aus Bytes bestimmen (CRLF vs LF pro Datei).

## 11. Bekannte Fallstricke (Learnings — nicht erneut erfinden)

- **Marker-Kaper** (v2.2.1 → v2.2.2): überlebende Marker-Datei schickte den
  nächsten Normal-Start in die Helper-Schiene. Log-Signatur:
  `return-helper: Marker erkannt` direkt nach normalem argv (Modus `'1'`),
  dann 8× `Activate of window '10000' refused because there are active modal
  dialogs`. Regel 8 ist der Fix — keinen Marker-Fallback wieder einführen.
- **Non-Existent-Control-Spam** (v2.2.0 → v2.2.1): Meldung kommt aus der
  C++-Python-Bindung (`Non-Existent Control %d`, in `kodi.exe` nachweisbar).
  Ein isVisible()-Probeaufruf hilft NICHT. Nur der statische ID-Vorfilter
  (Regel 9) stellt ab. Kein Runtime-Enumerations-API (`getControls()` gibt
  es in Kodi 22 nicht).
- **Settings-Typ `float`** (Installationsfehler v2.2.0): Abbruch mit
  `Unable to load ... addon.xml`. Siehe Regel 3.
- **NAS-Rückschreibcache** (Installationsfehler): Source == `dist/` beweist
  nichts über die installierte Datei. Nach jeder Kopie den SHA256 des Ziels
  erneut lesen. Frisch von Netz-Shares kopierte Zips können direkt
  `Failed to unpack archive` zeigen, wenn Kodi liest, während der
  NAS-Writeback noch läuft
  — Retry nach ~1 Minute oder Installation von lokaler Platte.
- **Textur-Cache nach DATEINAMEN** (Kodi): überschriebene PNGs werden nie
  neu geladen → Sonnenbahn als timestamp-benannte Datei (§6.5); nach
  Addon-Update mit geänderter Datei gleichem Pfad `ClearTextureCache` in
  onInit (§7.2).
- **Patch-Anker**: niemals wörtlich aus komprimierten/verloren gegangenen
  Zusammenfassungen übernehmen (maskierte `***`, gekürzte Tool-Ausgaben) —
  vorher exakte Bytes dumpen; Alles-oder-nichts-Schreiben.
- **Vergessene Datei-Handles** im persistenten Python-Kernel blockieren
  späteres Löschen/Überschreiben („Device or resource busy" bei frischer
  dist-ZIP): Zip-Lesezugriffe IMMER mit `with zipfile.ZipFile(...) as z:`.
- **Testläufe:** Kernel-Warnung 'Edited on disk after this kernel imported
  it' → beide Suiten als Subprozesse mit frischen Importen laufen lassen.
  `test_scene_entry.py` fährt alle Sektionen gegen eine gemeinsame `dlg`/`_ctrls`
  — frühere Sektionen hinterlassen Zustand (z. B. eine ausgeschaltete Box
  wird nie zurückgesetzt); bei neuer Sektion, die fehlschlägt: erst
  standalone mit frischer Minimal-Instanz reproduzieren, dann Ursache
  (Leak) gegen Fix (Attribute am Sektionsanfang explizit zurücksetzen)
  stellen.
- **`GetDirectory(plugin://...)`-Fehler** um Addon-Starts herum: harmlos,
  kein Handlungsbedarf.
- **Negativer CDN-Cache auf Raw-URLs** (18.12.): Sonde auf eine noch nicht
  committete `raw.githubusercontent.com/.../main/...`-URL VOR dem Push
  erzeugt einen negativen Fastly-Cache-Eintrag (404 stundenlang,
  `X-Cache: HIT`), obwohl die Datei nach dem Push live ist. Fixes: generierte
  Raw-URLs in `refs/heads/main`-Form schreiben; keine Pre-Push-Sondes auf
  nicht existierende Pfade.
- **Repository-Add-on altes Schema** (18.12.): Kodi 21+ verlangt die
  `<dir>`-Definition im Extension-Point (`<dir>` umschließt `<info>`,
  `<checksum>`, `<datadir>`) — altes Schema fliegt raus mit „uses old schema
  definition ... use <dir> definitions" plus „does not have any directory
  matching <xbmc.addon-Version>" (deshalb KEIN min/maxversion). Drei
  versteckte Pflichten (verifiziert gegen xbmc-Master: Repository.cpp,
  AddonInfoBuilder.cpp, RepositoryUpdater.cpp):
  (1) `<checksum>` ist Pflicht — ohne ihn überspringt `FetchIfChanged` das
  Verzeichnis und das Repo liefert KEINE Addons. Datei = sha256 der
  AUSGELIEFERTEN addons.xml-Bytes (Git normalisiert CRLF→LF, GitHub Raw
  liefert LF-Blobs → über LF-Bytes hashen, build_repo.ps1 macht das).
  `verify`-Attribut weglassen: ohne es ist der Digest nur ein
  Change-Detection-Token; mit `verify="sha256"` prüft Kodi jede Antwort 1:1
  gegen die geladenen Bytes — Abweichung (z. B. Zeilenende-Drift) = „index
  has wrong digest", der gesamte Index fällt aus.
  (2) addons.xml-Einträge brauchen `id`/`name`/`version`/`provider-name` als
  ATTRIBUTE — `<name>`/`<zip>`/`<info>`-Kindelemente werden ignoriert, ein
  Eintrag ohne `id` wird abgelehnt; (2b) Katalog-Einträge müssen das VOLLE
  Manifest einbetten (`<requires>` + ALLE Extensions der echten addon.xml
  inkl. Typ-Extension `xbmc.python.pluginsource`/`xbmc.ui.screensaver` +
  Metadata-Extension): ohne Typ-Extension setzt Kodi `Type()==UNKNOWN`, und
  der Addon-Browser listet das Addon nie (GenerateTypeListing läuft nur über
  bekannte Typen) → leere Repository-Liste, obwohl DB/Checksumme/Datadir
  einwandfrei sind (Bug 18.12., behoben in build_repo.ps1).
  (3) Zips werden als `<datadir>/<id>/<id>-<version>.zip` aufgelöst —
  flaches dist-Layout bedeutet Install-404. Listen-Icons + Vorschaubilder
  kommen aus `<datadir>/<id>/` (Icon je Eintrag
  `<assets><icon>icon.png</icon></assets>`; build_repo.ps1 kopiert alle
  `<assets>`-Dateien dorthin — aber LÖSCHT nie: nach Entfernen eines
  Assets-Eintrags tote Kopien manuell per `git rm` aus `dist/<id>/`).
- **Update-Kanal-Verifikation bei „keine Updates gefunden"** — serverseitig
  in dieser Reihenfolge (alles ohne Auth, Repo public): (1) Checksummen-URL ==
  sha256 der ausgelieferten (LF-)addons.xml-Bytes; (2) info-URL listet neue
  Versionen; (3) `curl -I` auf `dist/<id>/<id>-<ver>.zip` = 200; (4) client-
  seitig `%APPDATA%\kodi\kodi.log` nach Repository-/Addon-Scan-Zeilen +
  installierte Version laut `addons\<id>\addon.xml`. Alles grün und Log zeigt
  neue Version ⇒ seitens Repo kein Defekt; Verdacht fällt auf Kodi-Index-
  Cache, frischen Push (CDN-Fenster) oder ein anderes Gerät.
- **Installations-IDs:** `%APPDATA%\kodi\addons\<id>\addon.xml` — Version ist
  Attribut des ROOT-`<addon>`-Tags (`grep -o '<addon[^>]*>'`), nie den
  ersten `version="…"`-Treffer nehmen; neuest `changelog.txt` gegenlesen.
- **`xbmc.translatePath` failed in Kodi 22** (try/except schluckte → None →
  'Marker-Pad nicht ermittelbar'): `special://`-Pfade über `xbmcvfs.
  translatePath` (`_special_temp()`-Muster: erst xbmcvfs, dann xbmc, leeres
  Ergebnis = Fehler). Jede neue Pfad-Auflösung durch das xbmcvfs-Muster.
- **Push-Credentials:** auf diesem Host setzt ein leeres `credential.helper =`
  in `~/.gitconfig` die Helper-Liste zurück → git fragt Credentials ab und
  scheitert ohne tty. Dauerhaft gefixt: `PATH="/c/Program Files/Git/cmd:$PATH"
  gh auth setup-git` (System-git voranstellen, sonst läuft gh ins kaputte
  App-git). Fallback: `TOK=$(gh auth token) && git -c "credential.helper=!f()
  { echo username=x-access-token; echo \"password=$TOK\"; }; f" push origin main`.
- **`--follow-tags` pusht nur annotierte Tags** — Lightweight-Tags immer
  explizit nachschieben (`git push origin <tag>`).
- **`gh release create` kann im Repo-Clone fehlschlagen** (Git-Binär-Konflikt):
  explizites `--repo SkyBird1980/kodi-pv-flow` angeben (umgeht die
  Git-Auflösung auch INNERHALB des Clones) oder von außerhalb aufrufen.
  Fallback: `gh api repos/<o>/<r>/releases -f tag_name=… -f name=… -f body=…`.
- **Zips als Release-Assets nie vergessen** — ohne Datei-ANGabe entsteht ein
  Release OHNE Assets → Download-URL 404, Update-Kanal kaputt. Nachtragen:
  `gh release upload <tag> dist/…zip`; Verifikation: HEAD auf
  browser_download_url = 200 + Content-Length == lokale Zip-Größe (API kann
  den Status länger auf „uploaded" zeigen — HEAD maßgeblich).
- **`verify_zip*.ps1` sind VERALTET** (hardcodierte alte flache Pfade) — ihr
  All-True-Lauf validiert die ALTEN Zips. Echtes Gate: python-`zipfile`-
  Spot-Check je NEUER Zip (Pfadsprädix `+ Vorwärts-Slashes, keine
  Backslash-/pycache-Einträge, Versionsstring in addon.xml + pvcommon.py,
  Changelog-Eintrag,Added/Removed-Einträge). Zip-Struktur: Skill
  `kodi-addon-packaging`.

## 12. Häufige Aufgaben

- **Neues Setting:** settings.xml (beide Addons, legacy-v1-Format) +
  Lesung im Code + ggf. `BOX_DEFAULTS` (zwei Schichten!) + README +
  changelog.txt + `<news>` + Test.
- **Neues Label:** Key in BEIDE I18N-Blöcke + `LABEL_KEYS` + `lbl_*`-Setting
  + Render-Pfad (`label_from`) + XML-Control + Test.
- **Neue Box:** Skin-XML in BEIDEN Auflösungen (Panel + Labels), CID-
  Konstanten, `show_*`-Setting, `BOX_DEFAULTS`, `_boxes`-Eintrag,
  `_render_panels`-Zweig, Pfeil-Gate, INITIALLY_HIDDEN, Tests.
- **Neuer Pfeil:** §6.4 (Generator + beide media-Verzeichnisse + ARROW_TEX +
  XML-Init-Textur + Gate + Test).
- **Sonnen-Änderung:** §6.5 — EINE Quelle für Sonne+Bogen, Regressionstests
  (Az 90/180/225/270/305) in BEIDEN test_scene_entry.py mitziehen.
- **Text-Änderung:** I18N in pvcommon.py (beide Kopien) + ggf. XML-Defaults
  leer lassen (Runtime setzt sie).

## 13. Testen und Release

### 13.1 Tests (vor JEDEM Build)

Pro Addon-Verzeichnis: `python test_scene.py` UND
`python test_scene_entry.py` — als Subprozess, beide müssen grün sein. Der
Ty/LSP-Type-Checker kann bei frisch hinzugefügten Modul-Attributen
Falsch-Positive liefern — der Testlauf ist das maßgebliche Gate.

Abdeckung `test_scene_entry.py` (Kodi-Mocks vor Import): Tag/Nacht-Wechsel,
Sterne-Flipbook (läuft, versetzte Phasen, kein Reset), Wolken-Drift,
Strahlen-Flipbook, Dash-Pfeile (nur sichtbare, Texturnamen), Batterie-Puls,
Szene ohne Daten, PV3/PV4-kWp-Labels, Close-Wege, i18n (lang_of, Defaults,
Format de/en, label_from-Prioritäten), Speicher-Beschriftung (Name/Kapazität/
Prioritäten/parse), Skin-ID-Vorfilter (inkl. Phantom-Assertion), Marker-Pfad,
Sonnen-Regression (keine Faltung).

### 13.2 Bauen

`powershell -NoProfile -ExecutionPolicy Bypass -File build_zip_script.ps1`
und `build_zip.ps1` → `dist/<id>/<id>-<ver>.zip`. .NET
`System.IO.Compression` (**nie** `Compress-Archive`). Ausgeschlossen:
`__pycache__`, `*.pyc`, `*.pyo` und die Einmal-Skripte. Reines ASCII in den
PS-Skripten (PS-5.1-Falle). Danach Zip-Spot-Check (§11).

### 13.3 Addon-Release

1. `build_repo.ps1` ausführen (generiert addons.xml + sha256, pflegt dist-
   Layout: `dist/<id>/<id>-<ver>.zip` + icon.png + assets) — bei jedem
   Addon-Release mitcommitten.
2. Commit (Identität nach Regel 15) → Push `main`.
3. Pro Addon ein annotierter Tag: `script-v<ver>`, `screensaver-v<ver>`;
   Tags explizit pushen. **Vor dem Tag prüfen**, dass der Release-Commit den
   Version-Bump enthält.
4. `gh release create` mit explizitem `--repo` (oder außerhalb des Clones),
   je Addon EIN Release mit Title + Notes-Datei + Zip-Asset:
   `gh release create script-v<ver> --repo SkyBird1980/kodi-pv-flow --title "script.pvflow v<ver>" --notes-file <notes> dist/script.pvflow/script.pvflow-<ver>.zip`
5. Release-Notes: kumulativ seit dem letzten Release (wenn mehrere
   Fix-Runden einen Commit teilen), deutsch, [FIX]/[NEW]/[CHANGE]-Bullets.
   Notes-Entwürfe in den Scratch-Ordner — kodi-pv-flow hat KEIN
   `release_notes/`-Verzeichnis; niemals Notes-Dateien ins Repo-Wurzel-
   verzeichnis.

### 13.4 Repository-Add-on-Release (eigene Schiene)

Nur bei Strukturänderungen des Repo-Add-ons (kein changelog.txt, kein
Versions-Bump je Addon-Release): `repository.kodipvflow/` v1.1.0 nutzt das
`<dir>`-Schema (§11). Tag `repository-v<ver>` (annotiert) auf dem
Struktur-Commit, dann `gh release create repository-v<ver> --repo
SkyBird1980/kodi-pv-flow --title "repository.kodipvflow v<ver>"
--notes-file <notes> dist/repository.kodipvflow-<ver>.zip`.

Erstinstallation für Nutzer: Repo-Add-on-Zip via „Aus ZIP-Datei
installieren", danach beide Addons via „Aus Repository installieren → PV
Energiefluss Repo". Updates erkennt Kodi beim Öffnen des Addon-Browsers
(ein Klick; keine stillen Hintergrund-Updates — Kodi-Limitation, im README
dokumentiert).

### 13.5 README-Demo-Assets

Bei jedem Release aktualisieren: Screenshot
`docs/screenshots/screensaver-<ver>.png` + Demo-GIF
`screensaver-<ver>-demo.gif` (aus Screen-Aufzeichnung: ffmpeg 2-Pass-Palette,
`fps=15,scale=960:-1:flags=lanczos` + `paletteuse=dither=bayer`, kein Ton);
Referenzen + Bildunterschriften im README mitziehen, alte Versions-Dateien
per `git rm` entfernen.

## 14. Vollständigkeits-Checkliste (nach dem Neuaufbau)

- [ ] Beide Addon-Verzeichnisse vorhanden, `scene.py`/`chart.py`/`pvcommon.py`
      in jedem Verzeichnis (pvcommon: nur ADDON_ID unterscheidet sich).
- [ ] `python test_scene.py` + `python test_scene_entry.py` GRÜN in jedem
      Addon-Verzeichnis (als Subprozess).
- [ ] `node --check` entfällt (kein JS im Runtime-Pfad); `gen_assets2.js`
      läuft deterministisch und die erzeugten PNGs liegen in BEIDEN
      media-Verzeichnissen (Vergleich mit `USED`-Liste, §6.10).
- [ ] Skin-XMLs in beiden Auflösungen IDENTISCH je Addon (script: main.xml;
      screensaver: screensaver.xml mit den 3 Diff-Punkten aus §9).
- [ ] settings.xml in beiden Addons identisch (§5.1); kein `float`-Typ.
- [ ] Alle I18N-Keys in BEIDEN Sprachblöcken (§5.5); `LABEL_KEYS` vollständig;
      `LABEL_DEFAULTS` == deutsche I18N-Werte (Test-Assertion).
- [ ] Schwellen/Tore wie §5.4/§6.4 (15/20/15/30/5 W); Vorzeichenkonventionen
      (batt negativ = laden, grid positiv = Bezug).
- [ ] Sonne: keine Faltung; Regressionstests Az 90/180/225/270/305; Bahn und
      Sonne teilen `sun_xy`/Physik; timestamp-benannte Chart-Dateien.
- [ ] Animation: `anim_t` wird bei Re-Renders NICHT zurückgesetzt; Dash-
      Flipbook zeitinvertiert; alle Frame-Auswahlen deterministisch.
- [ ] script.pvflow: Rückkehr-Helper nur aus argv; Marker nur in
      `special://temp/` und nie Start-Quelle; Fenster 146 übersprungen;
      `PREVIOUS_WINDOWS`-Whitelist.
- [ ] `_ctrl()`-Vorfilter aktiv; Phantom-Liste 339/466/467 (422 ist echt).
- [ ] Versions-Parallelität: pvcommon.VERSION == addon.xml == changelog ==
      README == `<news>`-Kopf (beide Addons).
- [ ] `build_repo.ps1` läuft: addons.xml + sha256 aktuell, dist-Layout
      `<datadir>/<id>/<id>-<ver>.zip`, Repo-Zip-Struktur (4 Dateien,
      Vorwärts-Slashes, keine pycache).
- [ ] README installiert-Workflow: Repo-first (Variante A), ZIP als
      Alternative (Variante B); Marktplatz/HA-Card-Begriffe NICHT vermischen.