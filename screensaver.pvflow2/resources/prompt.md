# Prompt: „PV Energiefluss Bildschirmschoner II" (screensaver.pvflow2) neu erstellen

> Dieser Prompt beschreibt vollständig, wie das Addon
> `screensaver.pvflow2` (Zielstand: v2.1.6) neu erstellt werden kann -
> z. B. von einem KI-Agenten wie OpenClaw/„Zwicky".
> Quelle: https://github.com/SkyBird1980/kodi-pv-flow (ab v2.0.0 fuehrt
das Addon die ID `screensaver.pvflow2`; vorher `screensaver.pvflow`)
> Vorgaenger: `screensaver.pvflow` v1.7.9 (https://github.com/SkyBird1980/kodi-pv-flow)

---

## Prompt (kopier- und einsetzbar)

Erstelle ein **Kodi-Bildschirmschoner-Addon** mit dem Namen **„PV
Energiefluss Bildschirmschoner II"** (Addon-ID `screensaver.pvflow2`,
Version 2.1.6, Python 3, Kodi 21+), das den PV-Energiefluss aus
Home Assistant als **animierte Szene** zeigt — featuregleich zur
HA-Card `pv-flow-card`.

### Grundregeln

1. **Extension Point** `xbmc.ui.screensaver` mit `library="entrypoint.py"`
   (kein `start`-Attribut, kein pluginsource). `<requires>` nur
   `xbmc.python` version 3.0.0.
2. **Eigenstaendig:** Der Screensaver holt alle HA-States selbst per
   REST (`/api/states`, Bearer-Token aus den Settings). Keine Abhaengigkeit
   von anderen Add-ons. Settings: `ha_url`, `ha_token`, `interval`
   (Standard 10 s, Minimum 2 s), `grid_invert` (Vorzeichen-Konvention des
   Netz-Messers, Standard „positiv = Bezug").
3. **Kein Import anderer Add-ons:** `pvcommon.py` und `chart.py` werden
   **kopiert** (nicht importiert), damit das Addon unabhaengig
   installierbar bleibt.
4. **GUI-Calls aus dem Worker-Thread** sind erlaubt (bewaehrt in 1.7.x):
   `setVisible`, `setLabel`, `setImage`, `setPosition` laufen aus einem
   Daemon-Thread; das Fenster bleibt ein `WindowXMLDialog`.
5. **Skin-Name** `'DefaultSkin'` (Ordner `resources/skins/DefaultSkin/`),
   Layouts fuer **beide** Auflösungen `1080p/` und `720p/` (identisches
   %-Layout), Layout-Typ `window` (nicht `dialog`).

### Daten- und Render-Architektur

- **Zwei Rhythmen im Worker-Thread:**
  - `ANIM_TICK = 0.1` s: Animations-Uhr `self._anim_t` hochzaehlen +
    `_render_scene()` (Szene). Laeuft **auch ohne HA-Daten** (Zeit-
    Fallback fuer Tag/Nacht), damit die Animation nie einfriert.
  - `TICK = 1.0` s: Daten-Render `_render(states)` (Werte, Boxen,
    Pfeil-Sichtbarkeit) + Uhrzeit.
  - HA-Fetch follows das Settings-Intervall (`last_fetch`).
- **Zustands-Caches** gegen Redundanz-Sets: jeder `setImage`/`setPosition`/
  `setVisible`-Aufruf nur bei echter Aenderung (`self._tex_cache`,
  `_star_frames`, `_dash_frames`, `_ray_frame`, `_pulse_frame`,
  `_cloud_x`, `_banner`, `_batt_sel`).
- **Animations-Zustand ist Instanz-Zustand** (`self._anim_t`): wird bei
  Daten-Updates/Re-Renders **nicht** zurueckgesetzt (Card-Lektion:
  CSS-Keyframes und zurueckgesetzte Zaehler machten alles statisch).
- **Vorzeichen-Konventionen** von Zaehlern nie hartcodieren — als Setting
  exposieren (`grid_invert`, Standard dokumentiert), ENV nur als
  Debug-Override (`PVFLOW_GRID_INVERT`).
- **Texture-Cache:** `ClearTextureCache` in `onInit`; die Sonnenbahn
  (`chart.py`) schreibt bei jeder Neuberechnung unter **neuem
  Dateinamen** (`sun_chart_<timestamp>.png`), weil Kodi Texturen nach
  Pfad cached.

### Animierte Szene (Card-Paritaet) — Modul `scene.py`

Reine Funktionen **ohne Kodi-Abhaengigkeit** (testbar), Flipbook-Muster:

- `sun_ray_frame(t)`: 12 Drehframes, Periode 24 s. **Achtung:**
  10 Strahlen (36°-Abstand), nicht 12 — 12 Strahlen bei 30°-Schritt
  waeren symmetrisch und die Rotation unsichtbar.
- Sterne: `star_phase(i) = (i*0.47) % 3.2`, `star_duration(i) =
  2.6 + (i%4)*0.5`, Opacity `0.55 + 0.40*sin((t+ph)*2π/dur)` (exakt die
  Card-Formel), 4 Helligkeitsframes (`star_0..3.png`, Alpha 38/97/155/214).
- `dash_frame(t, offset)`: 4 Dash-Phasen, Periode 1.2 s; Offset versetzt
  benachbarte Pfeile asynchron. **Kein Blinken** — nur fliessender Strich
  (Entscheidung aus v1.6.16).
- `batt_pulse_frame(t)`: 2 Frames, Periode 1.6 s (wie Card `pvc-pls`).
- Wolken: `cloud_x(t, x0, span)` driftet mit `CLOUD_SPEED = 0.012`
  Bildschirmbreiten/s, Wrap ueber `[0, span)` mit Pad 0.25;
  `cloud_start_x(i, n)` verteilt gleichmaessig.

### Assets (`gen_assets2.js`, eigener PNG-Encoder)

59 neue Texturen nach `resources/skins/DefaultSkin/media/`:
`sky_day/sky_night.png` (1920×1080-Verlaeufe), `star_0..3.png`,
`cloud_0..2.png`, `sun_rays_00..11.png` (128², Kranz 0.72–1.0 des
Sonnen-Controls), `arrow_<dir>_<farbe>_p0..3.png` fuer die 9 benutzten
Pfeiltypen (`d_chg d_exp ld_ac ld_amber lu_imp rd_amber rd_exp u_dis`
+ `r_ac_long` 256×64), `batt_pulse_0/1.png`. Die UI-Textur (Panels,
Banner, Batterie-Fills, `sun.png`, `bg.png`) bleibt 1:1 die aus 1.7.9.

**Pixel-Deko-Check** nach dem Generieren (`test_assets.js`): PNGs dekodieren
und Pruefsteine stauben (Dateigroesse beweist nichts) — Stern-Alphas
monoton, Strahlen-Frames unterschiedlich, Dash-Luecken vorhanden, Puls-
Frames unterschiedlich.

### Skin-XML (beide Auflösungen)

Neue Control-IDs (Z-Ordnung = Dokumentreihenfolge):
- `330–347` Sterne nach dem Nacht-Banner (unter Sonne/Chart).
- `360–362` Wolken ebenso.
- `365` Sonnen-Strahlen **direkt vor** der Sonne `313` (gleiches Maß,
  Position wird in `_render_sun` mitgefahren).
- `370` Batterie-Puls **direkt nach** den Fill-Controls `600..682`.
Alle neuen Controls sind per Code initial versteckt (`INITIALLY_HIDDEN`).

### Tests (alle ohne echtes Kodi)

- `test_scene.py`: scene.py — Frame-Bereiche, Monotonie, Periode,
  Card-Formeln, Wolken-Wrap.
- `test_assets.js`: Pixel-Checks der generierten Texturen.
- `test_scene_entry.py`: `xbmc`/`xbmcaddon`/`xbmcgui` mocken,
  `PVFlowScreensaver.__new__` (ohne `__init__`), Attribute setzen,
  `_render_scene()` bei Tag/Nacht/Zeitreihung fahren; prueft u. a.
  „Flipbook laeuft", „kein Reset bei gleichem anim_t", „unsichtbare
  Pfeile unveraendert".

### Doku & Release

- `changelog.txt`: Kopf mit KI-Hinweis (OpenClaw-Agent „Zwicky"), dann
  `v2.0.0` mit `[NEW]`/`[change]`-Tags; alter 1.x-Verlauf bleibt
  unter einer Trennlinie erhalten.
- `<news>` in `addon.xml` als **ASCII-Transliteration** (echte Umlaute nur
  in `settings.xml`/Skin-XML, UTF-8).
- `resources/prompt.md` (diese Datei) aktualisieren.
- ZIP nur aus lauffaehigen Dateien (`addon.xml`, `*.py`, `resources/`,
  `icon.png`, `LICENSE.txt`, `changelog.txt` — keine Tests/Generatoren),
  GitHub-Release + Tag passend zur Version (zuletzt `v2.1.6` im Repo
  `kodi-pv-flow`).

---

## Nicht vergessen (Lehren aus 1.7.x)

- `setPosition` erwartet **zwei Integer-Pixel**, keine normalisierten
  Werte (sonst bleibt die Sonne auf XML-Position).
- Sonnenstand: HA-Azimut 0=Nord/90=Ost/180=Sued/270=West, Bildschirm =
  Suedblick (Osten links). `sun_position()` ist reine Funktion.
- Pfeile erst ab `ARROW_MIN_W = 15` W sichtbar; Batterie-Ladefluss
  ab 20 W; Netz-Fluss ab 15 W; Ueberschuss-Pfeil ab 30 W.
- Debug-Modus `debug_show_all` blendet ALLE Pfeile+Labels ein (fuer
  Screenshots) — auch im Dash-Flipbook: alle Pfeil-Controls bekommen
  Texturen, auch wenn unsichtbar (Sichtbarkeit separat).
- Bei neuen HA-Entitaeten aktiv nach der **Vorzeichen-Konvention** fragen.
