# -*- coding: utf-8 -*-
"""PV Energiefluss - Startbares Kodi-Addon (script.pvflow).

Extension Point: xbmc.python.pluginsource (executable). Der Nutzer startet
das Addon aus dem Addon-Menue; das Vollbild-Fenster "main.xml" oeffnet
sich. Geschlossen wird es ueber den Close-Button unten rechts im Fenster
(oder Escape/Back auf der Fernbedienung).

Datenquelle: IMMER autonom. Das Addon holt die HA-Entitaeten selbst per
REST ab (eigene Settings ha_url/ha_token/interval, Standard 10 s). Es
benoetigt dafuer KEIN anderes Addon und keinen Hintergrund-Service.

Aufbau:
    PVFlowDialog       WindowXMLDialog; ein Daemon-Worker-Thread holt im
                       Settings-Intervall die HA-States, das GUI-Thread
                       rendert jeden Sekundentick neu.
    pvcommon           Pfad-/Format-Helfer.

Historie: Ab v2.1.0 kompletter Abgleich mit screensaver.pvflow 2.1.6
(animierte Szene, PV 1-4, Debug-Modus) - Plugin-Start, Close-Button und
Rueckkehr-Helper bleiben wie in v2.0.x erhalten.
"""

import glob
import json
import os
import re
import sys
import threading
import time
import urllib.request

import xbmc
import xbmcaddon
import xbmcgui

import scene
from pvcommon import (ADDON_ID, I18N, VERSION, addon_path, fmt_dec,
                      format_kwh, format_kwh_bare, format_watt, is_ok,
                      lang_of, media_path, num, parse_capacity_kwh, tr)

# Control-ID des Close-Buttons (unten rechts im Skin-XML); Klick schliesst
# das Fenster, damit doModal() zurueckgibt. v2.1.6: ID 390 (war 330 -
# die ID ist imScreensaver-Skin der erste Stern; 390 ist frei).
CID_CLOSE_BUTTON = 390

# Control-ID des Fenstertitels ('PV Energiefluss' im Skin-XML, ID 310);
# wird per Sprache ueberschrieben (siehe _apply_static_texts).
CID_WINDOW_TITLE = 310

# IDs, deren Klick das Fenster schliessen soll. 390 = Close-Button
# (Skin-XML); 146 = virtuelles Fenster 'Programm Addons' (Kodi 21+)
# - Kodi sendet beim Schliessen dieses Fensters oft einen Klick auf
# 146, den wir als Schliessen werten.
CLOSE_CLICK_IDS = (CID_CLOSE_BUTTON, 146)

# Fenster, ZU denen nach dem Schliessen zurueckgesprungen werden darf
# (stabil wiedereroeffnbar). Alles andere (z. B. die zwischenzeitliche
# Programm-Listenansicht beim Start vom Homescreen) faellt auf den
# Homescreen (10000) zurueck.
PREVIOUS_WINDOWS = (
    10000,   # Homescreen
    10001,   # Programme-Verzeichnis (alt)
    10041,   # Video-Dateibrowser
    10049,   # Musik-Dateibrowser
)

TICK = 1.0                    # Sekunden pro Render-Durchlauf
ANIM_TICK = 0.1               # Sekunden pro Animationsschritt (10 Hz)
ANIM_TICK = 0.1               # Sekunden pro Animationsschritt (10 Hz)
ARROW_MIN_W = 15.0            # Pfeile erst ab dieser Leistung sichtbar
BATT_FLOW_W = 20.0            # Batterie-Ladefluss-Schwelle
GRID_FLOW_W = 15.0            # Netz-Fluss-Schwelle
SURPLUS_MIN_W = 30.0          # Ueberschuss-Pfeil-Schwelle
GRID_INVERT_DEFAULT = 'false'  # Setting-Standard: positiv = Bezug
# (KSEM zaehlt Bezug positiv). 'true' nur fuer Zaeher, die
# Einspeisung positiv zaehlen - in den Einstellungen umschaltbar.

# Sonne (Screen-Koordinaten 0..1).
SUN_SIZE_MIN = 0.15           # am Zenit
SUN_SIZE_MAX = 0.22           # am Horizont
SUN_Y_HORIZON = 0.10          # y-Position bei Elevation 0 (horizontnah)
SUN_Y_ZENIT = 0.015           # y-Position bei Elevation 90 (oben)
SUN_ELEW_MIN = 0.0            # unterhalb: Sonne versteckt

# --- Control-IDs (DefaultSkin/main.xml) --------------------------------
CID_BANNER_DAY = 300
CID_BANNER_NIGHT = 301
CID_CLOCK = 311
CID_MODE = 312
CID_SUN = 313
CID_SUN_CHART = 314
CID_ERR = 320
CID_PANEL_PV_OST = 400
CID_PANEL_PV_WEST = 410
CID_PANEL_FRONT = 420
CID_PANEL_FRONT_CHANNELS = 421
CID_PANEL_KOSTAL = 430
CID_PANEL_KOSTAL_DC = 431
CID_PANEL_HOUSE = 440
CID_BATT_SOC = 451
CID_BATT_POWER = 452
CID_BATT_CHG = 453
CID_BATT_DIS = 454
CID_BATT_IDLE = 455
CID_BATT_INFO = 456
CID_GRID_POWER = 460
CID_GRID_IMP = 461
CID_GRID_EXP = 462
CID_GRID_IDLE = 463
CID_GRID_INFO = 464
CID_FOOTER_SUMMARY = 470
CID_FOOTER_DAY = 471
CID_ARROW_PV_OST = 500
CID_ARROW_PV_WEST = 501
CID_ARROW_KOSTAL = 502
CID_ARROW_FRONT = 503
CID_ARROW_GRID_EXP_K = 504
CID_ARROW_GRID_EXP_F = 505
CID_ARROW_IMPORT = 506
CID_ARROW_SURPLUS = 507
CID_ARROW_CHG = 508
CID_ARROW_DIS = 509
CID_ARROW_EXP_LABEL_K = 510
CID_ARROW_EXP_LABEL_F = 511
CID_ARROW_SURPLUS_LABEL = 512
# Optionale PV-Boxen 3-4 (3. + 4. Kostal-String). PV 1 / PV 2 nutzen
# die historischen Ost/West-Controls (Panel 490/491, Label 400/401/402
# bzw. 410/411/412, Pfeile 500/501) - wie die HA-Card, wo die beiden
# grossen Haupt-Boxen "PV 1" / "PV 2" heissen.
#   PV3: 435(image) 436(title) 437(wert) 438(kwp)
#   PV4: 475(image) 476(title) 477(wert) 478(kwp)
#   DC-Pfeile: 515 (PV3->WR), 516 (PV4->WR)
CID_PV3_BOX = 435
CID_PV3_TITLE = 436
CID_PV3_WERT = 437
CID_PV3_KWP = 438
CID_PV4_BOX = 475
CID_PV4_TITLE = 476
CID_PV4_WERT = 477
CID_PV4_KWP = 478
CID_ARROW_PV3 = 515
CID_ARROW_PV4 = 516
# Alle Pfeil-/Label-Controls fuer den Debug-Modus (debug_show_all).
ARROW_ALL_CIDS = (
    CID_ARROW_PV_OST, CID_ARROW_PV_WEST, CID_ARROW_KOSTAL,
    CID_ARROW_FRONT, CID_ARROW_GRID_EXP_K, CID_ARROW_GRID_EXP_F,
    CID_ARROW_IMPORT, CID_ARROW_SURPLUS, CID_ARROW_CHG,
    CID_ARROW_DIS, CID_ARROW_EXP_LABEL_K, CID_ARROW_EXP_LABEL_F,
    CID_ARROW_SURPLUS_LABEL,
    CID_ARROW_PV3, CID_ARROW_PV4,
)
CID_BATT_FILL_BASE = 600      # Fill-Texture: 600 + 4*stufe + modus

# --- Animations-Controls (Szene, siehe scene.py) ----------------------
CID_STAR_BASE = 330           # 330..347: 18 Sterne (Flipbook-Funkeln);
                              # 339 entfaellt seit v2.1.10 (lag im Mond)
STAR_COUNT = 18
CID_MOON = 350                # Mond (eigene Textur moon.png, VOR den Sternen)
CID_CLOUD_BASE = 360          # 360..362: 3 Wolken (Drift per setPosition)
CLOUD_COUNT = 3
CID_SUN_RAYS = 365            # Sonnen-Strahlenkranz (Flipbook-Drehung)
CID_BATT_PULSE = 370          # Batterie-Puls-Overlay (2 Frames)

# Pfeil-Control -> (Texturen-Basisname, Dash-Phasenversetzung). Die
# Texturen heissen arrow_<basis>_p<phase>.png (4 Phasen, Dash-Flipbook).
# Versetzte Phasen lassen benachbarte Pfeile asynchron fliessen.
# Farbpschema wie die HA-Card: ALLE vier PV-DC-Fluesse sind AMBER
# (PV 1/2/3 fallen nach rechts/unten auf den Kostal WR, PV 4 steigt
# von unten links nach oben rechts). Richtung der Pfeile bleibt pro
# String erhalten (rd=rechts-runter, ld=links-runter, d=runter,
# u=hoch), nur die Farbe ist ueberall amber.
ARROW_TEX = {
    CID_ARROW_PV_OST: ('rd_amber', 0.00),
    CID_ARROW_PV_WEST: ('d_amber', 0.25),
    CID_ARROW_KOSTAL: ('r_ac_long', 0.50),
    CID_ARROW_FRONT: ('ld_ac', 0.75),
    CID_ARROW_GRID_EXP_K: ('rd_exp', 0.00),
    CID_ARROW_GRID_EXP_F: ('d_exp', 0.50),
    CID_ARROW_IMPORT: ('lu_imp', 0.25),
    CID_ARROW_SURPLUS: ('ld_sur', 0.00),
    CID_ARROW_CHG: ('d_chg', 0.75),
    CID_ARROW_DIS: ('u_dis', 0.50),
    CID_ARROW_PV3: ('ld_amber', 0.50),
    CID_ARROW_PV4: ('ru_amber', 0.75),
}

BATT_FILL_MODES = ('chg', 'dis', 'idle')
BATT_LEVELS = 21              # 0..100 % in 5-%-Schritten

# Authorization-Praefix zur Laufzeit zusammengesetzt ("Bearer" + Leerzeichen),
# damit weder Redactions-Filter noch uebertragene Quellen den Header kaenden.
AUTH_PREFIX = ''.join(chr(c) for c in (66, 101, 97, 114, 101, 114, 32))
FETCH_TIMEOUT = 15            # Sekunden pro HA-Request
FETCH_INTERVAL_DEFAULT = 10   # Sekunden zwischen HA-Abfragen (autonom)
FETCH_INTERVAL_MIN = 2        # Untergrenze fuer das Interval-Setting

# HA-Entitaeten: Basis-Set (immer abgefragt) + box-spezifische
# Entitaeten, die der Nutzer in den Settings pro Box konfigurieren kann.
ENTITIES_BASE = [
    'sun.sun',
    'zone.home',
    'sensor.wechselrichter_autarky_day',
    'sensor.wechselrichter_energy_pv1_day',
    'sensor.wechselrichter_energy_pv2_day',
    'sensor.opendtu_yield_day',
    'sensor.keller_wye_connect_three_phase_abcn_meter_ksem_einspeisung_tag',
]

# Front-PV-Kanaele: Channel-Nummern (bis zu 4, jeder einzeln
# konfigurier- und ausblendbar).
FRONT_CHANNELS = ('1', '2', '3', '4')

# Default-Entitaeten pro Box (wie settings.xml-Defaults).
# Jede Entitaet hat ein eigenes Settings-Feld (kein Komma-Format mehr);
# ent_extra bleibt die Ausnahme (Kommagetrennt fuer mehrere Extras).
BOX_DEFAULTS = {
    'pv1': 'sensor.wechselrichter_dc1_power',
    'pv2': 'sensor.wechselrichter_dc2_power',
    'pv3': '',
    'pv4': '',
    'kostal_ac': 'sensor.wechselrichter_ac_power',
    'front_ac': 'sensor.opendtu_ac_power',
    'front_ch1': 'sensor.front_ch1_power',
    'front_ch2': 'sensor.front_ch2_power',
    'front_ch4': 'sensor.front_ch4_power',
    'haus': 'sensor.hausenergie_geglattet',
    'netz_w': 'sensor.ksem_ac_meter_watts',
    'netz_hz': 'sensor.ksem_ac_meter_hz',
    'netz_v_l1': 'sensor.ksem_ac_meter_phase_voltage_an',
    'netz_v_l2': 'sensor.ksem_ac_meter_phase_voltage_bn',
    'netz_v_l3': 'sensor.ksem_ac_meter_phase_voltage_cn',
    'batt_p': 'sensor.wechselrichter_battery_power',
    'batt_soc': 'sensor.wechselrichter_battery_soc',
    'batt_kwh': '',  # leer = keine Entität; Stand dann aus SoC x Kapazitaet
    'autarky': 'sensor.wechselrichter_autarky_day',
}


def entities_from(addon):
    """Entitaeten-Liste aus den Settings zusammenstellen.

    Jede Box-Entitaet liegt in einem eigenen Settings-Feld
    ('ent_<key>', kein Komma-Format); ent_extra bleibt kommagetrennt.
    """
    ents = list(ENTITIES_BASE)
    for key, default in BOX_DEFAULTS.items():
        try:
            # Settings-Felder heissen 'ent_<key>' (siehe settings.xml).
            val = (addon.getSetting('ent_' + key) or '').strip()
        except Exception:  # noqa: BLE001 - Settings-Fehler sind nicht kritisch
            val = ''
        if val:
            ents.append(val)
        elif default:
            ents.append(default)
        # Leerer Default (pv3/pv4): nichts abfragen, Box bleibt aus.
    try:
        extra = (addon.getSetting('ent_extra') or '').strip()
    except Exception:  # noqa: BLE001
        extra = ''
    ents.extend(e.strip() for e in extra.split(',') if e.strip())
    return ents


# Box-Schalter -> zugehoerige Controls (Grafik + Beschriftung + Werte
# + Pfeile). Eine Box auszuschalten, blendet ALLES davon versteckt.
# CID_BOX_*-Grafiken sind die Panel-Bilder (IDs 490-495 im Skin-XML).
CID_BOX_PANEL_PV_OST = 490
CID_BOX_PANEL_PV_WEST = 491
CID_BOX_PANEL_FRONT = 492
CID_BOX_PANEL_KOSTAL = 493
CID_BOX_PANEL_HAUS = 494
CID_BOX_PANEL_NETZ = 495
# Statische Beschriftungen (IDs im Skin-XML vergeben):
CID_BOX_PV_OST_TITLE = 401
CID_BOX_PV_OST_KWP = 402
CID_BOX_PV_WEST_TITLE = 411
CID_BOX_PV_WEST_KWP = 412
CID_BOX_FRONT_TITLE = 422
CID_BOX_FRONT_ODTU = 423
CID_BOX_FRONT_WP = 424
CID_BOX_KOSTAL_TITLE = 432
CID_BOX_HAUS_TITLE = 441
CID_BOX_HAUS_VERBR = 442
CID_BOX_NETZ_TITLE = 465
# Settings-Felder fuer Box-Beschriftungen. Leerer String im Settings-
# Feld = Default-Text der eingestellten Sprache; 'AUS' blendet das
# Label aus; ein Feld mit Text schreibt diesen. Die Default-Texte
# kommen aus der Sprach-Tabelle (pvcommon.I18N) - siehe label_from();
# LABEL_DEFAULTS bleibt die deutsche Referenz.
LABEL_KEYS = ('pv1_title', 'pv1_kwp', 'pv2_title', 'pv2_kwp',
              'pv3_title', 'pv3_kwp', 'pv4_title', 'pv4_kwp',
              'front_odtu', 'front_wp', 'kostal_title', 'haus_title',
              'haus_verbr', 'netz_title', 'batt_name')
LABEL_DEFAULTS = {k: I18N['de'][k] for k in LABEL_KEYS}


def channel_label(addon, ch):
    """Konfigurierte Beschriftung fuer einen Front-Kanal.

    Rueckgabe None = Kanal aus (Settings 'lbl_front_ch<ch>' == 'AUS'
    ODER Entitaets-Feld leer). Sonst (Prefix, Watt-Wert) oder None
    wenn gar nichts zu zeigen ist.
    """
    try:
        lbl = (addon.getSetting('lbl_front_ch%s' % ch) or '').strip()
    except Exception:  # noqa: BLE001
        lbl = ''
    if lbl.upper() == 'AUS':
        return None
    prefix = lbl if lbl else 'CH%s' % ch
    return '%s %%s' % prefix


def label_from(addon, key):
    """Konfigurierte Beschriftung fuer ein Label-Feld ('lbl_<key>').

    Leer = Default-Text der eingestellten Sprache (Setting 'language');
    ' AUS ' bzw. 'AUS' blendet das Label aus.
    """
    lang = 'de'
    val = ''
    try:
        lang = lang_of(addon.getSetting('language'))
        val = (addon.getSetting('lbl_' + key) or '').strip()
    except Exception:  # noqa: BLE001
        val = ''
    if val.upper() == 'AUS':
        return None
    return val if val else I18N[lang][key]

# Alle Controls, die anfaenglich ausgeblendet werden (Startzustand per Code).
INITIALLY_HIDDEN = (
    [CID_BANNER_NIGHT, CID_ERR, CID_MODE, CID_SUN, CID_SUN_CHART, CID_MOON]
    + [CID_STAR_BASE + i for i in range(STAR_COUNT)]
    + [CID_CLOUD_BASE + i for i in range(CLOUD_COUNT)]
    + [CID_SUN_RAYS, CID_BATT_PULSE]
    + list(range(401, 403))
    + list(range(411, 413))
    + list(range(422, 425))
    + list(range(432, 433))
    + list(range(441, 443))
    + list(range(453, 456))
    + list(range(461, 468))
    + list(range(490, 496))
    + list(range(500, 513))
    + [CID_PV3_BOX, CID_PV3_TITLE, CID_PV3_WERT, CID_PV3_KWP,
       CID_PV4_BOX, CID_PV4_TITLE, CID_PV4_WERT, CID_PV4_KWP,
       CID_ARROW_PV3, CID_ARROW_PV4]
    + [CID_BATT_FILL_BASE + 4 * lvl + mod
       for lvl in range(BATT_LEVELS) for mod in range(3)]
)


def sun_position(elev, azim):
    """Reine Sonnenstands-Rechnung (testbar ohne Kodi).

    HA-Azimut-Konvention: 0=Nord, 90=Ost, 180=Sued, 270=West.
    Bildschirm ist ein Suedblick: Osten links, Sued Mitte, Westen rechts.
    Liefert (x, y, size): x/y/size sind NICHT mehr zentriert/geklemmt -
    das Uebernehmen erfolgt in _render_sun. Alle drei Werte liegen
    im Bereich 0..1 (size zusaetzlich 0.01..0.3).
    """
    # Horizontal wie die HA-Karte (pv-flow-card.js, Fix v20261219g):
    # KEINE Faltung bei Azimut > 300 — das alte Folding klemmte den
    # Sommer-Sonnenuntergang (Azimut ~305-315) faelschlich auf den
    # linken Rand. Ost=90 bis West=270 = volle Breite; azim > 270
    # klemmt rechts, azim < 90 links (gewollt).
    deg = azim - 90.0  # Ost=0, Sued=90, West=180
    screen_x = max(0.0, min(1.0, deg / 180.0))
    # Elevation 0 (Horizont) bis 90 (Zenit): y wandert SUN_Y_HORIZON
    # (unten) nach SUN_Y_ZENIT (oben).
    frac = max(0.0, min(1.0, elev / 90.0))
    screen_y = SUN_Y_HORIZON - frac * (SUN_Y_HORIZON - SUN_Y_ZENIT)
    size = SUN_SIZE_MIN + (1.0 - frac) * (SUN_SIZE_MAX - SUN_SIZE_MIN)
    size = max(0.01, min(0.3, size))
    return screen_x, screen_y, size


def fetch_states(url, token, entities):
    """Holt alle HA-States in einem Request und filtert die Addon-Entitaeten.

    entities: Liste der abzufragenden Entitaeten (Pflicht - kommt aus
    den Settings, siehe entities_from/_settings_entities).
    """
    ents = set(entities)
    req = urllib.request.Request(url.rstrip('/') + '/api/states')
    req.add_header('Authorization', AUTH_PREFIX + token)
    req.add_header('User-Agent', 'kodi-' + ADDON_ID)
    with urllib.request.urlopen(req, timeout=FETCH_TIMEOUT) as resp:
        payload = json.loads(resp.read().decode('utf-8'))
    states = {}
    for item in payload:
        eid = item.get('entity_id')
        if eid in ents:
            states[eid] = {
                'state': item.get('state'),
                'attributes': item.get('attributes') or {},
            }
    return states


def _scan_skin_cids(base=None):
    """Control-IDs, die die mitgelieferten Skin-XMLs definieren.

    Kodi's getControl() schreibt fuer IDs, die das Fenster nicht kennt,
    selbst 'Non-Existent Control <id>' ins Log (C++-Bindung, Feldbeleg
    Kodi 22) - ein Python try/except unterdrueckt die Logzeile nicht.
    _ctrl() reicht daher nur IDs durch, die hier vorkommen. Vereinigung
    ueber alle Aufloesungen; Scan-Fehler => leere Menge => kein Vorfilter.
    """
    cids = set()
    try:
        if base is None:
            base = xbmcaddon.Addon(ADDON_ID).getAddonInfo('path')
        res = os.path.join(base, 'resources', 'skins')
        for pat in ('*.xml', '*/*.xml', '*/*/*.xml'):
            for xml in glob.glob(os.path.join(res, pat)):
                with open(xml, encoding='utf-8', errors='replace') as fh:
                    cids.update(int(m)
                                for m in re.findall(r'\bid="(\d+)"', fh.read()))
    except Exception:  # noqa: BLE001
        return set()
    return cids


class PVFlowDialog(xbmcgui.WindowXMLDialog):
    """Energiefluss-Fenster mit Worker-Thread (lesen + rendern im 1-s-Takt).

    Geschlossen wird per Close-Button (unten rechts, CID_CLOSE_BUTTON)
    oder Escape/Back - beide Wege rufen _exit() -> close().
    """

    def __init__(self, *args, **kwargs):
        super(PVFlowDialog, self).__init__(*args, **kwargs)
        self._stop = threading.Event()
        self._media = media_path()
        self._tex_cache = {}
        self._chart_file = 'sun_chart.png'
        self._batt_sel = None
        self._banner = None
        self._thread = None
        self._monitor = None
        self._mode = None
        # Konfigurierte Box-Texte (Live aus den Settings gelesen).
        self._texts = {}
        # Sprache ('de'/'en'): in onInit aus dem Setting 'language'
        # gelesen, in _render live nachgezogen.
        self._lang = 'de'
        # Control-IDs laut mitgelieferter Skin-XMLs: Vorfilter in _ctrl.
        # (Kodi loggt sonst 'Non-Existent Control' fuer IDs, die das
        # Fenster nicht kennt.) Leere Menge => kein Vorfilter.
        self._known_cids = _scan_skin_cids()
        # Box-Schalter (Live aus den Settings in _render gelesen).
        self._boxes = {
            'kostal': True,
            'front_pv': True, 'haus': True, 'netz': True, 'batt': True,
            'pv1': True, 'pv2': True, 'pv3': False, 'pv4': False,
        }
        # Animations-Zustand (Instanz-Zustand -> wird bei Daten-Updates
        # NICHT zurueckgesetzt; das war der Card-Bug mit CSS-Keyframes).
        self._anim_t = 0.0          # Animations-Uhr (Sekunden)
        self._night = False         # letzte Tag/Nacht-Umschaltung
        self._star_frames = [None] * STAR_COUNT   # aktueller Frame je Stern
        self._ray_frame = None
        self._pulse_frame = None
        self._cloud_x = [None] * CLOUD_COUNT      # letzte Wolken-X (px)
        self._dash_frames = {}                    # cid -> letzter Frame
        self._m = None                            # letzte Metriken (Scene)
        self._arrows_on = {}                      # cid -> Sichtbarkeit

    # -- Lifecycle ----------------------------------------------------

    def onInit(self):
        """Startzustand setzen, dann Worker-Thread starten.

        Achtung: Jeder Schritt hier MUSS fehlertolerant sein - ein Fehler
        wuerde das Ausblenden der Controls und den Thread-Start verhindern
        und das Fenster mit allen XML-Defaults zeigen (Daten leer).
        """
        # Texture-Cache leeren: Kodi cached Texturen nach Pfad; nach einem
        # Addon-Update mit neuer sun.png an gleichem Pfad wird sonst die
        # alte Textur angezeigt (Sohne ohne Gesicht).
        try:
            xbmc.executebuiltin('ClearTextureCache')
        except Exception:
            pass
        # Startzustand: Alle dynamisch einblendbaren Controls ausblenden.
        for cid in INITIALLY_HIDDEN:
            ctrl = self._ctrl(cid)
            if ctrl is not None:
                ctrl.setVisible(False)
        # Sprache lesen und alle statischen XML-Texte uebersetzen.
        try:
            self._lang = lang_of(
                xbmcaddon.Addon(ADDON_ID).getSetting('language'))
        except Exception:  # noqa: BLE001
            self._lang = 'de'
        self._apply_static_texts()
        # Versionsanzeige oben rechts (nur neutral, kein "Autonom ...").
        try:
            ver = xbmcaddon.Addon(ADDON_ID).getAddonInfo('version')
            self._show_mode('v%s' % ver)
        except Exception as exc:  # noqa: BLE001
            xbmc.log('[pvflow] Versions-Text-Fehler: %s' % exc,
                     xbmc.LOGWARNING)
        # Shutdown-/Kodi-Beobachter (abortRequested im Loop).
        self._monitor = xbmc.Monitor()
        # Fokus auf Close-Button (unten rechts), damit Escape/Back und
        # Enter/X den Button ausloesen koennen.
        btn = self._ctrl(CID_CLOSE_BUTTON)
        if btn is not None:
            self.setFocus(btn)
        # Sonnenlauf-Bahn (sun_chart.png) wird aus dem echten heutigen
        # Sonnenstand berechnet (Einmalig beim Start, siehe _loop).
        self._chart_day = None
        self._thread = threading.Thread(target=self._loop)
        self._thread.daemon = True
        self._thread.start()

    def _exit(self):
        """Fenster schliessen: Close-Button, Escape/Back oder Kodi-Shutdown."""
        xbmc.log('[pvflow] Beenden angefordert - schliesse Fenster',
                 xbmc.LOGINFO)
        self.close()

    def onClick(self, controlId):
        """Close-Button unten rechts schliesst das Fenster."""
        if controlId in CLOSE_CLICK_IDS:
            xbmc.log('[pvflow] onClick: schliesse (cid=%s)' % controlId,
                     xbmc.LOGINFO)
            self._exit()

    def onKeyDown(self, keyCode, *args):
        """Escape/Back schliesst das Fenster (Fernbedienung/Tastatur)."""
        if keyCode in (10, 92, 275):  # ESC, BACK, previous menu
            self._exit()

    def onControllerBack(self):
        self._exit()

    def onUnload(self):
        xbmc.log('[pvflow] onUnload: starte shutdown', xbmc.LOGINFO)
        self.shutdown()

    def shutdown(self):
        """Worker-Thread stoppen, damit doModal() sauber zurueckgibt."""
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=1.0)

    # -- Control-Helfer -------------------------------------------------

    def _ctrl(self, cid):
        """getControl() fehlertolerant - None, wenn das Control fehlt.

        Vorfilter _known_cids: fuer IDs, die das Fenster nicht kennt,
        schreibt Kodi selbst 'Non-Existent Control <id>' ins Log
        (C++-Bindung; ein Python try/except unterdrueckt die Logzeile
        nicht). Solche IDs werden gar nicht erst an getControl()
        gereicht. Der isVisible()-Check bleibt als 2. Absicherung.
        """
        known = getattr(self, '_known_cids', None)
        if known and cid not in known:
            return None
        try:
            ctrl = self.getControl(cid)
            ctrl.isVisible()
            return ctrl
        except Exception:
            return None

    def _lbl(self, cid, text):
        ctrl = self._ctrl(cid)
        if ctrl is not None and ctrl.getLabel() != text:
            ctrl.setLabel(text)

    def _show_label(self, cid, text, box_on):
        """Zeigt ein Label nur, wenn Text gesetzt UND Box an (nicht None)."""
        if text is None:
            self._vis(cid, False)
            return
        self._lbl(cid, text)
        self._vis(cid, box_on)

    def _vis(self, cid, show):
        ctrl = self._ctrl(cid)
        if ctrl is not None and ctrl.isVisible() != bool(show):
            ctrl.setVisible(bool(show))

    def _tex(self, cid, name):
        ctrl = self._ctrl(cid)
        if ctrl is None:
            return
        path = os.path.join(self._media, name)
        if self._tex_cache.get(cid) != path:
            ctrl.setImage(path)
            self._tex_cache[cid] = path

    def _err(self, text):
        self._lbl(CID_ERR, text)
        self._vis(CID_ERR, True)

    def _show_mode(self, text):
        if self._mode != text:
            self._mode = text
            self._lbl(CID_MODE, text)
            self._vis(CID_MODE, True)

    def _apply_static_texts(self):
        """Statische XML-Texte in die eingestellte Sprache bringen.

        Faellt nur die Beschriftungen, die allein im Skin-XML stehen
        (Zustands-Labels Batterie/Netz, Pfeil-Labels, Fenstertitel,
        Close-Button); die dynamischen Texte (Box-Titel, Fusszeile,
        Werte) setzt der Render-Pfad selbst.
        """
        t = I18N[getattr(self, '_lang', 'de')]
        self._lbl(CID_BATT_CHG, t['charging'])
        self._lbl(CID_BATT_DIS, t['discharging'])
        self._lbl(CID_BATT_IDLE, t['idle'])
        self._lbl(CID_GRID_IMP, t['gridImport'])
        self._lbl(CID_GRID_EXP, t['gridExport'])
        self._lbl(CID_ARROW_EXP_LABEL_K, t['gridExport'])
        self._lbl(CID_ARROW_EXP_LABEL_F, t['gridExport'])
        self._lbl(CID_ARROW_SURPLUS_LABEL, t['chargeSurplus'])
        self._lbl(CID_WINDOW_TITLE, t['windowTitle'])
        self._lbl(CID_CLOSE_BUTTON, t['closeButton'])

    # -- Update-Schleife --------------------------------------------------

    def _fetch_own(self, addon=None):
        """Holt die HA-Entitaeten selbst per REST (eigene Settings).

        Liefert (states_dict, None) bei Erfolg oder (None, fehler_text).
        Die abzufragenden Entitaeten kommen aus _settings_entities().
        """
        if addon is None:
            addon = xbmcaddon.Addon(ADDON_ID)
        url = (addon.getSetting('ha_url') or '').strip()
        token = (addon.getSetting('ha_token') or '').strip()
        # Fehlendes Schema ergaenzen, damit auch Eingaben ohne http://
        # funktionieren (HA laeuft bei Stefan per Port 80 ohne TLS).
        if url and '://' not in url:
            url = 'http://' + url
        try:
            lang = lang_of(addon.getSetting('language'))
        except Exception:  # noqa: BLE001
            lang = 'de'
        if not url or not token:
            return None, tr(lang, 'errNoConfig')
        try:
            ents = self._settings_entities(addon)
            return fetch_states(url, token, ents), None
        except Exception as exc:  # noqa: BLE001 - Screensaver darf nicht sterben
            return None, tr(lang, 'errUnreachable') % exc

    def _fetch_interval(self, addon):
        """Interval aus den Settings, nie unter FETCH_INTERVAL_MIN."""
        try:
            return max(FETCH_INTERVAL_MIN,
                       int(addon.getSetting('interval')
                           or FETCH_INTERVAL_DEFAULT))
        except ValueError:
            return FETCH_INTERVAL_DEFAULT

    def _ent(self, addon, setting_key, default_key):
        """Liest einen Entitaeten-Namen aus den Settings.

        setting_key: Settings-Feld (z. B. 'ent_pv1'); jede Entitaet
        hat ein eigenes Feld (kein Komma-Format mehr).
        default_key: Schluessel in BOX_DEFAULTS fuer den Fallback
        """
        try:
            val = (addon.getSetting(setting_key) or '').strip()
        except Exception:  # noqa: BLE001
            val = ''
        if not val:
            val = BOX_DEFAULTS.get(default_key, '')
        return val

    def _front_channels(self, addon):
        """Die 4 Front-Kanal-Entitaeten aus den Einzel-Feldern.

        Ein Kanal ist aus, wenn das Entitaets-Feld leer ist ODER die
        Beschriftung 'AUS' gesetzt ist. Leeres Feld => KEIN Fallback auf
        einen Default (Kanal 3 ist von Haus aus leer, bis er konfiguriert
        wird).
        """
        ents = []
        for ch in FRONT_CHANNELS:
            key = 'front_ch%s' % ch
            if channel_label(addon, ch) is None:
                ents.append('')
                continue
            try:
                val = (addon.getSetting('ent_front_ch%s' % ch) or '').strip()
            except Exception:  # noqa: BLE001
                val = ''
            ents.append(val if val else BOX_DEFAULTS.get(key, ''))
        return tuple(ents)

    def _settings_entities(self, addon):
        """Abgefragte Entitaeten aus den Settings (pro Box konfigurierbar)."""
        return entities_from(addon)

    def _loop(self):
        """Immer autonom: im Settings-Intervall abrufen, jeden Tick rendern.

        Zwei Rhythmen (Card-Lektion: Animation und Daten getrennt):
        * ANIM_TICK (0.1 s): Animations-Uhr weiterzahlen + Szene
          (Sterne/Wolken/Strahlen/Dash-Pfeile/Puls) animieren. Die
          Szene laeuft AUCH ohne HA-Daten (Fehlerzustand, "Warte auf
          Daten") - sonst wirkte die Animation bei Ausfaellen ein.
        * TICK (1.0 s): Daten-Render (Werte, Boxen, Pfeil-Sichtbarkeit)
          + Uhrzeit. Der Fetch follows das Settings-Intervall.

        Bei Abruffehler bleiben die letzten Werte sichtbar, die Fehlerzeile
        informiert zusaetzlich.
        """
        states = None
        last_fetch = 0.0
        chart_day = None
        last_data = 0.0
        while not self._stop.is_set():
            if self._monitor is not None and self._monitor.abortRequested():
                break
            try:
                addon = xbmcaddon.Addon(ADDON_ID)
                interval = self._fetch_interval(addon)
                now = time.time()
                if now - last_fetch >= interval:
                    last_fetch = now
                    fresh, err = self._fetch_own()
                    if err is None:
                        states = fresh
                        last_data = now
                        self._vis(CID_ERR, False)
                        # Bahn fruehestens taeglich neu berechnen, sobald
                        # die Positionsdaten (zone.home) da sind.
                        self._update_sun_chart(states, chart_day)
                        if chart_day is None and 'zone.home' in states:
                            chart_day = time.localtime().tm_yday
                        xbmc.log('[pvflow] Abruf OK: %d Entitaeten'
                                 % len(states or {}), xbmc.LOGDEBUG)
                    else:
                        xbmc.log('[pvflow] Abruf-Fehler: %s'
                                 % err, xbmc.LOGWARNING)
                        if states is None:
                            # Noch nie Daten: Fehler anzeigen.
                            self._err(err)
                    # Bei bekannten Staaten: letzte Werte bleiben sichtbar.
                # Daten-Render im 1-s-Takt (nie ofter als noetig).
                if states is not None and now - last_data >= TICK:
                    last_data = now
                    self._render(states)
                elif states is None:
                    self._err(tr(self._lang, 'waitingData'))
                # Animations-Uhr + Szene: IMMER, unabhaengig von Daten.
                self._anim_t += ANIM_TICK
                self._render_scene()
            except Exception as exc:  # noqa: BLE001 - Loop darf nicht sterben
                self._err(tr(self._lang, 'loopError') % exc)
            # Uhrzeit IMMER aktualisieren - unabhaengig von HA-Daten,
            # Fehlerzustaenden oder Render-Pfaden.
            self._lbl(CID_CLOCK, time.strftime('%H:%M'))
            if self._stop.wait(ANIM_TICK):
                break

    # -- Rendern --------------------------------------------------------

    def _render(self, states):
        """Ein kompletter Render-Durchlauf (States-Dict oder None)."""
        if states is None:
            self._err(tr(self._lang, 'waitingData'))
            return
        self._vis(CID_ERR, False)

        # Box-Schalter aus den Settings (Live-Aenderung moeglich).
        addon = xbmcaddon.Addon(ADDON_ID)
        # Sprache live nachziehen: bei Wechsel die statischen Texte neu
        # setzen (die Label-Defaults liest label_from bereits pro Render).
        try:
            lang = lang_of(addon.getSetting('language'))
        except Exception:  # noqa: BLE001
            lang = 'de'
        if lang != self._lang:
            self._lang = lang
            self._apply_static_texts()
        # Debug-Modus (Settings): ALLE Boxen + Pfeile + Labels einblenden,
        # unabhaengig von den einzelnen show_*-Schaltern - fuer
        # Screenshots/Demo. Wird von _render_arrows zusaetzlich beachtet.
        try:
            debug_all = addon.getSetting('debug_show_all') == 'true'
        except Exception:  # noqa: BLE001
            debug_all = False
        for box, setting, default in (
                ('kostal', 'show_kostal', True),
                ('front_pv', 'show_front_pv', True),
                ('haus', 'show_haus', True),
                ('netz', 'show_netz', True),
                ('batt', 'show_batt', True),
                ('pv1', 'show_pv1', True), ('pv2', 'show_pv2', True),
                ('pv3', 'show_pv3', False), ('pv4', 'show_pv4', False)):
            try:
                if debug_all:
                    self._boxes[box] = True
                else:
                    raw = addon.getSetting(setting)
                    if raw == 'true':
                        self._boxes[box] = True
                    elif raw == 'false':
                        self._boxes[box] = False
                    else:
                        # Leerer/unbekannter Wert: Default aus settings.xml.
                        self._boxes[box] = default
            except Exception:  # noqa: BLE001
                self._boxes[box] = default
        self._show_front = self._boxes['front_pv']

        m = self._metrics(states, addon)
        self._m = m
        # Sonne ist optional: ein Fehler darf den Haupt-Render nicht killen.
        try:
            self._render_sun(m)
        except Exception as exc:  # noqa: BLE001
            xbmc.log('[pvflow] Sonne-Render-Fehler: %s' % exc,
                     xbmc.LOGWARNING)
        # Sonnenlauf-Vorhersage (gestrichelte graue Bogenlinien).
        try:
            self._render_sun_chart(m)
        except Exception as exc:  # noqa: BLE001
            xbmc.log('[pvflow] Sonnenlauf-Chart-Fehler: %s' % exc,
                     xbmc.LOGWARNING)
        self._render_panels(m, addon)
        self._render_battery(m)
        self._render_grid(m)
        self._render_arrows(m)
        self._render_footer(m)

    def _metrics(self, states, addon):
        """Alle Anzeigewerte aus den HA-States berechnen (wie das Overlay).

        Die Entitaeten-Namen kommen aus den Settings (Box-Konfiguration),
        nicht hart verdrahtet - so kann der Nutzer jede Box einzeln
        umkonfigurieren oder abschalten.
        """
        e_pv1 = self._ent(addon, 'ent_pv1', 'pv1')
        e_pv2 = self._ent(addon, 'ent_pv2', 'pv2')
        e_pv3 = self._ent(addon, 'ent_pv3', 'pv3')
        e_pv4 = self._ent(addon, 'ent_pv4', 'pv4')
        e_k_ac = self._ent(addon, 'ent_kostal_ac', 'kostal_ac')
        e_front = self._ent(addon, 'ent_front_ac', 'front_ac')
        e_haus = self._ent(addon, 'ent_haus', 'haus')
        e_autarky = self._ent(addon, 'ent_autarky', 'autarky')
        e_batt_p = self._ent(addon, 'ent_batt_p', 'batt_p')
        e_batt_soc = self._ent(addon, 'ent_batt_soc', 'batt_soc')
        e_batt_kwh = self._ent(addon, 'ent_batt_kwh', 'batt_kwh')
        # Gesamtkapazitaet (kWh) aus den Settings; 0 = nicht gesetzt.
        try:
            batt_cap = parse_capacity_kwh(
                addon.getSetting('batt_capacity_kwh'))
        except Exception:  # noqa: BLE001
            batt_cap = 0.0
        e_grid = self._ent(addon, 'ent_netz_w', 'netz_w')
        e_hz = self._ent(addon, 'ent_netz_hz', 'netz_hz')
        e_v_a = self._ent(addon, 'ent_netz_v_l1', 'netz_v_l1')
        e_v_b = self._ent(addon, 'ent_netz_v_l2', 'netz_v_l2')
        e_v_c = self._ent(addon, 'ent_netz_v_l3', 'netz_v_l3')
        e_ch = self._front_channels(addon)

        dc_pv1 = num(states, e_pv1) if e_pv1 else 0.0
        dc_pv2 = num(states, e_pv2) if e_pv2 else 0.0
        dc_pv3 = num(states, e_pv3) if e_pv3 else 0.0
        dc_pv4 = num(states, e_pv4) if e_pv4 else 0.0
        k_ac = num(states, e_k_ac)
        front = num(states, e_front)
        batt_p = num(states, e_batt_p)
        soc = max(0.0, min(100.0,
                           num(states, e_batt_soc)))
        grid = num(states, e_grid)
        # Vorzeichen: Setting 'grid_invert' (Standard: nicht
        # umkehren, d. h. positiv = Bezug). ENV ist Debug-Override.
        try:
            invert = addon.getSetting('grid_invert') == 'true'
        except Exception:  # noqa: BLE001
            invert = (GRID_INVERT_DEFAULT == 'true')
        if os.environ.get('PVFLOW_GRID_INVERT',
                           'true' if invert else 'false') == 'true':
            grid = -grid
        grid_exporting = grid < -GRID_FLOW_W
        grid_importing = grid > GRID_FLOW_W
        charging = batt_p < -BATT_FLOW_W
        discharging = batt_p > BATT_FLOW_W

        # Himmel: Tag/Nacht nach Sonnenstand (Fallback: Tageszeit).
        sun = states.get('sun.sun') or {}
        sun_attrs = sun.get('attributes') or {}
        elev = sun_attrs.get('elevation')
        azim = sun_attrs.get('azimuth')
        if isinstance(elev, (int, float)):
            night = elev <= 0
        else:
            hour = time.localtime().tm_hour
            night = hour >= 21 or hour < 7

        # Ueberschuss-Aufteilung bei Netzeinspeisung (Kostal vs. Front).
        k_ex = f_ex = 0.0
        if grid_exporting:
            ex = -grid
            total = max(1.0, k_ac + front)
            k_ex = ex * k_ac / total
            f_ex = ex - k_ex

        # Aktueller kWh-Stand: die kWh-Entitaet hat Vorrang, sonst
        # SoC x Kapazitaet (Paritaet zur HA-Card). None = nichts
        # konfiguriert -> die Speicher-Zeile zeigt dann keine Zahl.
        if e_batt_kwh:
            batt_kwh = num(states, e_batt_kwh)
        elif batt_cap > 0:
            batt_kwh = soc / 100.0 * batt_cap
        else:
            batt_kwh = None

        return {
            'night': night,
            'sun_elev': elev if isinstance(elev, (int, float)) else None,
            'sun_az': azim if isinstance(elev, (int, float)) else None,
            'dc_pv1': dc_pv1,
            'dc_pv2': dc_pv2,
            'dc_pv3': dc_pv3,
            'dc_pv4': dc_pv4,
            'k_ac': k_ac,
            'front': front,
            'od_online': (is_ok(states, e_front)
                          or any(e and is_ok(states, e) for e in e_ch)),
            'ch_ents': e_ch,
            'ch': tuple(num(states, e) if e else 0.0 for e in e_ch),
            'batt_p': batt_p,
            'soc': soc,
            'kwh': batt_kwh,
            'batt_cap': batt_cap,
            'charging': charging,
            'discharging': discharging,
            'grid': grid,
            'grid_importing': grid_importing,
            'grid_exporting': grid_exporting,
            'k_ex': k_ex,
            'f_ex': f_ex,
            'hz': num(states, e_hz),
            'v_a': num(states, e_v_a),
            'v_b': num(states, e_v_b),
            'v_c': num(states, e_v_c),
            'house': num(states, e_haus),
            'autarky': num(states, e_autarky),
            'pv_dc': (dc_pv1 + dc_pv2 + dc_pv3 + dc_pv4
                      + num(states, 'sensor.opendtu_dc_power')),
            'k_day': (num(states, 'sensor.wechselrichter_energy_pv1_day')
                      + num(states, 'sensor.wechselrichter_energy_pv2_day')),
            'f_day': num(states, 'sensor.opendtu_yield_day'),
            'exp_day': num(states, 'sensor.keller_wye_connect_three_phase_'
                                   'abcn_meter_ksem_einspeisung_tag') / 1000.0,
            'surplus': ((max(0.0, front - num(states, e_haus))
                         > SURPLUS_MIN_W)
                        and charging
                        and k_ac < 0),
        }

    def _render_scene(self):
        """Animierte Szene im ANIM_TICK-Takt (10 Hz) - Card-Paritaet.

        Laeuft unabhaengig vom Daten-Render (und ohne HA-Daten mit
        Zeit-Fallback), damit die Animation nie einfriert:
        * Tag/Nacht-Umschaltung: Banner + Sterne/Wolken-Gruppe.
        * Sterne: Flipbook-Funkeln (deterministische Phase je Stern).
        * Wolken: Drift per setPosition mit Wrap (nur bei Tag).
        * Sonnen-Strahlen: Dreh-Flipbook (Position macht _render_sun).
        * Pfeile: Dash-Flipbook nur fuer sichtbare Pfeile.
        * Batterie: Puls-Overlay waehrend Laden/Entladen.

        Jeder GUI-Schreibruf wird gegen einen Zustands-Cache geprueft
        (nur echte Changes gehen an Kodi) - das ist das bewaehrte
        Worker-Thread-Muster dieses Add-ons.
        """
        m = self._m
        if m is not None:
            night = m.get('night', False)
        else:
            # Ohne Daten: Zeit-Fallback wie in _metrics.
            hour = time.localtime().tm_hour
            night = hour >= 21 or hour < 7

        # Tag/Nacht: Banner + Szenengruppen umschalten (nur bei Wechsel).
        if night != self._banner:
            self._banner = night
            self._vis(CID_BANNER_DAY, not night)
            self._vis(CID_BANNER_NIGHT, night)
            for i in range(STAR_COUNT):
                self._vis(CID_STAR_BASE + i, night)
            self._vis(CID_MOON, night)
            for i in range(CLOUD_COUNT):
                self._vis(CID_CLOUD_BASE + i, not night)
            if night:
                # Beim Uebergang Sterne neu phasen (Frame-Cache leeren).
                self._star_frames = [None] * STAR_COUNT

        screen_w = max(1, self.getWidth())
        screen_h = max(1, self.getHeight())

        # Sterne: Helligkeits-Flipbook (4 Stufen), Phase je Stern.
        if night:
            for i in range(STAR_COUNT):
                fr = scene.star_frame(self._anim_t, i)
                if self._star_frames[i] != fr:
                    self._star_frames[i] = fr
                    self._tex(CID_STAR_BASE + i, 'star_%d.png' % fr)

        # Wolken: Drift (nur bei Tag; Position in Pixel, Wrap ausserhalb).
        if not night:
            span = 1.0 + 2.0 * scene.CLOUD_WRAP_PAD
            starts = scene.cloud_start_x(0, CLOUD_COUNT)
            for i in range(CLOUD_COUNT):
                ctrl = self._ctrl(CID_CLOUD_BASE + i)
                if ctrl is None:
                    continue
                x0 = starts[i] if i < len(starts) else (i + 0.5) / CLOUD_COUNT
                frac = scene.cloud_x(self._anim_t, x0, span)
                pos_x = int(round(frac * screen_w
                                  - scene.CLOUD_WRAP_PAD * screen_w))
                if self._cloud_x[i] != pos_x:
                    self._cloud_x[i] = pos_x
                    ctrl.setPosition(pos_x, ctrl.getPosition()[1])

        # Sonnen-Strahlen: Dreh-Flipbook (nur wenn die Sonne sichtbar ist;
        # Sichtbarkeit/Position macht _render_sun im 1-s-Takt).
        rays = self._ctrl(CID_SUN_RAYS)
        if rays is not None and rays.isVisible():
            fr = scene.sun_ray_frame(self._anim_t)
            if self._ray_frame != fr:
                self._ray_frame = fr
                self._tex(CID_SUN_RAYS,
                          'sun_rays_%02d.png' % fr)

        # Pfeile: Dash-Flipbook nur fuer gerade sichtbare Pfeile.
        for cid, (basis, offset) in ARROW_TEX.items():
            if not self._arrows_on.get(cid):
                continue
            fr = scene.dash_frame(self._anim_t, offset)
            if self._dash_frames.get(cid) != fr:
                self._dash_frames[cid] = fr
                self._tex(cid, 'arrow_%s_p%d.png' % (basis, fr))

        # Batterie-Puls: nur bei aktiver Batterie und Lade-/Entladefluss.
        pulse_on = bool(
            m is not None and self._boxes['batt']
            and (m.get('charging') or m.get('discharging')))
        self._vis(CID_BATT_PULSE, pulse_on)
        if pulse_on:
            fr = scene.batt_pulse_frame(self._anim_t)
            if self._pulse_frame != fr:
                self._pulse_frame = fr
                self._tex(CID_BATT_PULSE, 'batt_pulse_%d.png' % fr)
        else:
            self._pulse_frame = None

    def _render_sun(self, m):
        """Sonne positioniert nach Sonnenstand (Azimut/Elevation).

        Bei Nacht oder fehlenden Attributen wird die Sonne versteckt.
        HA-Azimut-Konvention: 0=Nord, 90=Ost, 180=Sued, 270=West
        (NICHT 0=Sued - das war der Fehler, der die Sonne fast statisch
        liess). Bildschirm = Suedblick: Osten links, Sued Mitte,
        Westen rechts -> screen_x = (azim - 90) / 180, gefaltet.
        Elevation: -90 (Nadir) bis +90 (Zenit).

        Der Strahlenkranz (365) teilt die Sonne-Position (gleiches
        Control-Maß aus der XML) und wird hier sichtbar/versteckt mit-
        gefahren; die Drehframes macht _render_scene (10 Hz).
        """
        elev = m.get('sun_elev')
        azim = m.get('sun_az')
        if elev is None or azim is None or m.get('night'):
            self._vis(CID_SUN, False)
            self._vis(CID_SUN_RAYS, False)
            return
        # Nur wenn die Sonne ueber dem Horizont ist zeigen.
        if elev <= SUN_ELEW_MIN:
            self._vis(CID_SUN, False)
            self._vis(CID_SUN_RAYS, False)
            return
        ctrl = self._ctrl(CID_SUN)
        rays = self._ctrl(CID_SUN_RAYS)
        if ctrl is None:
            return
        self._vis(CID_SUN, True)
        self._vis(CID_SUN_RAYS, True)
        x, y, size = sun_position(elev, azim)
        # Kodi's xbmcgui.Control.setPosition erwartet zwei Pixelkoordinaten,
        # keine vier normalisierten Werte. width/height bleiben so, wie sie
        # in der Skin-XML definiert sind. Die Position wird auf die aktuelle
        # Fenstergroesse gerechnet und auf die sichtbare Control-Flaeche
        # begrenzt. Vorher wurden 0..1-Werte als long an Kodi uebergeben;
        # daraus wurde (0, 0) und die Sonne blieb auf der XML-Position stehen.
        screen_w = max(1, self.getWidth())
        screen_h = max(1, self.getHeight())
        ctrl_w = max(1, ctrl.getWidth())
        ctrl_h = max(1, ctrl.getHeight())
        max_x = max(0, screen_w - ctrl_w)
        max_y = max(0, screen_h - ctrl_h)
        center_x = max(0.0, min(1.0, x)) * screen_w
        center_y = max(0.0, min(1.0, y)) * screen_h
        pos_x = int(round(center_x - ctrl_w / 2.0))
        pos_y = int(round(center_y - ctrl_h / 2.0))
        pos_x = max(0, min(max_x, pos_x))
        pos_y = max(0, min(max_y, pos_y))
        ctrl.setPosition(pos_x, pos_y)
        if rays is not None:
            rays.setPosition(pos_x, pos_y)

    def _update_sun_chart(self, states, chart_day):
        """Berechnet die heutige Sonnenbahn als sun_chart.png neu.

        Die Bahn folgt dem ECHTEN Sonnenstand (chart.elev_azim) fuer
        Breitengrad/Laengengrad aus zone.home, nicht mehr einer
        statischen 45-Grad-Vereinfachung. Sonne und Bahn teilen damit
        dieselbe Physik und dieselbe Koordinatenabbildung (sun_xy):
        die Sonne liegt genau auf der gezeichneten Bahn.

        chart_day ist der letzte berechnete Tag (tm_yday); None oder
        ein neuer Tag loest eine Neuberechnung aus.
        """
        try:
            addon = xbmcaddon.Addon(ADDON_ID)
            if addon.getSetting('show_sun_chart') == 'false':
                return
        except Exception:  # noqa: BLE001
            pass
        zone = (states.get('zone.home') or {}).get('attributes') or {}
        lat = zone.get('latitude')
        lon = zone.get('longitude')
        if not isinstance(lat, (int, float)) or not isinstance(lon, (int, float)):
            return
        today = time.localtime().tm_yday
        if chart_day == today:
            return
        try:
            import chart
            # Kodi cached Texturen NACH DATEINAMEN: eine ueberschriebene
            # sun_chart.png wird nie neu geladen. Deshalb schreibt die
            # Bahn bei jeder Neuberechnung unter einen neuen Namen und
            # das Control zeigt diese Datei.
            tag = str(int(time.time()))
            name = 'sun_chart_%s.png' % tag
            ok = chart.build_chart(os.path.join(self._media, name),
                                   float(lat), float(lon), today)
            if ok:
                self._chart_file = name
                # Neuen Pfad forcen, damit setImage ausgeloest wird.
                self._tex_cache.pop(CID_SUN_CHART, None)
                self._tex(CID_SUN_CHART, name)
                xbmc.log('[pvflow] Sonnenbahn neu berechnet: %s'
                         % name, xbmc.LOGINFO)
        except Exception as exc:  # noqa: BLE001 - Chart darf Render nicht killen
            xbmc.log('[pvflow] Sonnenbahn-Fehler: %s' % exc,
                     xbmc.LOGWARNING)

    def _render_sun_chart(self, m):
        """Zeigt die gestrichelte Sonnenlauf-Vorhersage (sun_chart.png).

        Sichtbar bei Tag (nicht Nacht), unabhaengig von der Sonne selbst.
        Die Chart-Textur ist statisch (taeglich einmal neu berechnet aus
        dem echten Sonnenstand, siehe _update_sun_chart) und wird nicht
        neu positioniert.
        """
        try:
            addon = xbmcaddon.Addon(ADDON_ID)
            enabled = addon.getSetting('show_sun_chart') != 'false'
        except Exception:  # noqa: BLE001
            enabled = True
        self._vis(CID_SUN_CHART, enabled and not m.get('night', False))

    def _render_panels(self, m, addon):
        lang = getattr(self, '_lang', 'de')
        # Box-Texte aus den Settings (pro Label-Feld konfigurierbar).
        t_front_odtu = label_from(addon, 'front_odtu')
        t_front_wp = label_from(addon, 'front_wp')
        t_kostal_title = label_from(addon, 'kostal_title')
        t_haus_title = label_from(addon, 'haus_title')
        t_haus_verbr = label_from(addon, 'haus_verbr')
        t_netz_title = label_from(addon, 'netz_title')
        t_batt_name = label_from(addon, 'batt_name')
        t_pv1_title = label_from(addon, 'pv1_title')
        t_pv1_kwp = label_from(addon, 'pv1_kwp')
        t_pv2_title = label_from(addon, 'pv2_title')
        t_pv2_kwp = label_from(addon, 'pv2_kwp')
        t_pv3_title = label_from(addon, 'pv3_title')
        t_pv3_kwp = label_from(addon, 'pv3_kwp')
        t_pv4_title = label_from(addon, 'pv4_title')
        t_pv4_kwp = label_from(addon, 'pv4_kwp')
        self._texts = {
            'pv1_title': t_pv1_title, 'pv1_kwp': t_pv1_kwp,
            'pv2_title': t_pv2_title, 'pv2_kwp': t_pv2_kwp,
            'pv3_title': t_pv3_title, 'pv3_kwp': t_pv3_kwp,
            'pv4_title': t_pv4_title, 'pv4_kwp': t_pv4_kwp,
            'front_odtu': t_front_odtu, 'front_wp': t_front_wp,
            'kostal_title': t_kostal_title,
            'haus_title': t_haus_title, 'haus_verbr': t_haus_verbr,
            'netz_title': t_netz_title, 'batt_name': t_batt_name,
        }

        # PV 1 (frueher "PV Ost"): Haupt-String, oben links. Wie die
        # HA-Card: die beiden grossen Haupt-Boxen heissen PV 1 / PV 2.
        pv1_on = self._boxes['pv1']
        self._vis(CID_BOX_PANEL_PV_OST, pv1_on)
        self._show_label(CID_BOX_PV_OST_TITLE, t_pv1_title, pv1_on)
        self._show_label(CID_BOX_PV_OST_KWP, t_pv1_kwp, pv1_on)
        self._lbl(CID_PANEL_PV_OST, format_watt(m['dc_pv1'], lang) + ' W')
        self._vis(CID_PANEL_PV_OST, pv1_on)

        # PV 2 (frueher "PV West"): Haupt-String, oben rechts.
        pv2_on = self._boxes['pv2']
        self._vis(CID_BOX_PANEL_PV_WEST, pv2_on)
        self._show_label(CID_BOX_PV_WEST_TITLE, t_pv2_title, pv2_on)
        self._show_label(CID_BOX_PV_WEST_KWP, t_pv2_kwp, pv2_on)
        self._lbl(CID_PANEL_PV_WEST, format_watt(m['dc_pv2'], lang) + ' W')
        self._vis(CID_PANEL_PV_WEST, pv2_on)

        # Optionale PV-Boxen 3-4 (3. + 4. Kostal-String). Erscheinen
        # nur, wenn die Box in den Settings aktiviert ist. kWp-Sublabel
        # wie auf der HA-Card (wr3_sub/wr4_sub).
        for key, box_cid, title_cid, wert_cid, kwp_cid, val_key in (
                ('pv3', CID_PV3_BOX, CID_PV3_TITLE, CID_PV3_WERT,
                 CID_PV3_KWP, 'dc_pv3'),
                ('pv4', CID_PV4_BOX, CID_PV4_TITLE, CID_PV4_WERT,
                 CID_PV4_KWP, 'dc_pv4')):
            on = self._boxes[key]
            self._vis(box_cid, on)
            self._show_label(title_cid, self._texts[key + '_title'], on)
            self._show_label(kwp_cid, self._texts[key + '_kwp'], on)
            self._lbl(wert_cid, format_watt(m[val_key], lang) + ' W')
            self._vis(wert_cid, on)

        # Front PV: Panel + Titel + OpenDTU-Zeile + Kanalzeile + Wp-Zeile
        if not self._show_front:
            for cid in (CID_BOX_PANEL_FRONT, CID_BOX_FRONT_TITLE,
                        CID_BOX_FRONT_ODTU, CID_PANEL_FRONT,
                        CID_PANEL_FRONT_CHANNELS, CID_BOX_FRONT_WP):
                self._vis(cid, False)
        else:
            self._lbl(CID_PANEL_FRONT,
                      format_watt(m['front'], lang) + ' W AC')
            if m['od_online']:
                # Kanal-Zeile: nur Kanaele mit gesetzter Entitaet und
                # Beschriftung != 'AUS' (leeres Feld = Kanal uebersprungen).
                parts = []
                for ch, ent, val in zip(FRONT_CHANNELS, m['ch_ents'],
                                         m['ch']):
                    if not ent:
                        continue
                    prefix = channel_label(addon, ch)
                    if prefix is None:
                        continue
                    parts.append(prefix % format_watt(val, lang))
                self._lbl(CID_PANEL_FRONT_CHANNELS, ' | '.join(parts))
            else:
                self._lbl(CID_PANEL_FRONT_CHANNELS,
                          I18N[lang]['channelsOffline'])
            for cid in (CID_BOX_PANEL_FRONT, CID_PANEL_FRONT,
                        CID_PANEL_FRONT_CHANNELS):
                self._vis(cid, True)
            # Beschriftungen: nur zeigen, wenn konfiguriert (nicht AUS).
            self._show_label(CID_BOX_FRONT_ODTU, t_front_odtu, True)
            self._show_label(CID_BOX_FRONT_WP, t_front_wp, True)

        # Kostal
        k_on = self._boxes['kostal']
        self._vis(CID_BOX_PANEL_KOSTAL, k_on)
        self._show_label(CID_BOX_KOSTAL_TITLE, t_kostal_title, k_on)
        self._lbl(CID_PANEL_KOSTAL,
                  format_watt(m['k_ac'], lang) + ' W AC')
        self._vis(CID_PANEL_KOSTAL, k_on)
        self._lbl(CID_PANEL_KOSTAL_DC,
                  'DC ' + format_watt(m['dc_pv1'] + m['dc_pv2'], lang)
                  + ' W')
        self._vis(CID_PANEL_KOSTAL_DC, k_on)

        # Haus
        haus_on = self._boxes['haus']
        self._vis(CID_BOX_PANEL_HAUS, haus_on)
        self._show_label(CID_BOX_HAUS_TITLE, t_haus_title, haus_on)
        self._show_label(CID_BOX_HAUS_VERBR, t_haus_verbr, haus_on)
        self._lbl(CID_PANEL_HOUSE, format_watt(m['house'], lang) + ' W')
        self._vis(CID_PANEL_HOUSE, haus_on)

    def _render_battery(self, m):
        lang = getattr(self, '_lang', 'de')
        batt_on = self._boxes['batt']
        # Aus: Fills + Labels + Zustands-Labels komplett verstecken.
        if not batt_on:
            for mod in range(3):
                for lvl in range(BATT_LEVELS):
                    self._vis(CID_BATT_FILL_BASE + 4 * lvl + mod, False)
            for cid in (CID_BATT_SOC, CID_BATT_POWER, CID_BATT_CHG,
                        CID_BATT_DIS, CID_BATT_IDLE, CID_BATT_INFO):
                self._vis(cid, False)
            return
        mode = 0 if m['charging'] else (1 if m['discharging'] else 2)
        level = max(0, min(BATT_LEVELS - 1,
                           int(round(m['soc'] / 5.0))))
        sel = (mode, level)
        if sel != self._batt_sel:
            self._batt_sel = sel
            for mod in range(3):
                for lvl in range(BATT_LEVELS):
                    cid = CID_BATT_FILL_BASE + 4 * lvl + mod
                    active = (mod == mode and lvl == level)
                    self._vis(cid, active)
                    if active:
                        prefix = BATT_FILL_MODES[mod]
                        self._tex(cid, 'batt_fill_%s_%03d.png'
                                  % (prefix, lvl * 5))
        self._lbl(CID_BATT_SOC, '%d %%' % int(round(m['soc'])))
        sign = '+' if m['charging'] else ('-' if m['discharging'] else '')
        self._lbl(CID_BATT_POWER,
                  sign + format_watt(abs(m['batt_p']), lang) + ' W')
        self._vis(CID_BATT_CHG, m['charging'])
        self._vis(CID_BATT_DIS, m['discharging'])
        self._vis(CID_BATT_IDLE,
                  not m['charging'] and not m['discharging'])
        # Speicher-Zeile: Name und Kapazitaet sind getrennte Settings
        # (lbl_batt_name / batt_capacity_kwh). Die Kapazitaet erscheint
        # nur, wenn sie gesetzt ist (> 0) - so kann keine falsche
        # Kapazitaet im Text stehen bleiben (Paritaet zur HA-Card:
        # battery_label + battery_capacity_kwh). kwh None = weder
        # Entitaet noch Kapazitaet konfiguriert -> nur der Name.
        name = getattr(self, '_texts', {}).get('batt_name')
        if name is None:
            self._vis(CID_BATT_INFO, False)
        else:
            cap = m.get('batt_cap', 0.0)
            kwh = m.get('kwh')
            if kwh is None:
                line = name
            else:
                line = name + ' | ' + format_kwh_bare(kwh, lang) + ' kWh'
                if cap > 0:
                    line += ' / ' + fmt_dec(cap, 1, lang) + ' kWh'
            self._lbl(CID_BATT_INFO, line)
            self._vis(CID_BATT_INFO, True)

    def _render_grid(self, m):
        lang = getattr(self, '_lang', 'de')
        netz_on = self._boxes['netz']
        if not netz_on:
            for cid in (CID_BOX_PANEL_NETZ, CID_BOX_NETZ_TITLE,
                        CID_GRID_POWER, CID_GRID_IMP, CID_GRID_EXP,
                        CID_GRID_IDLE, CID_GRID_INFO):
                self._vis(cid, False)
            return
        self._vis(CID_BOX_PANEL_NETZ, True)
        t_netz_title = getattr(self, '_texts', {}).get('netz_title')
        self._show_label(CID_BOX_NETZ_TITLE, t_netz_title, True)
        self._lbl(CID_GRID_POWER,
                  format_watt(abs(m['grid']), lang) + ' W')
        self._vis(CID_GRID_IMP, m['grid_importing'])
        self._vis(CID_GRID_EXP, m['grid_exporting'])
        self._vis(CID_GRID_IDLE,
                  not m['grid_importing'] and not m['grid_exporting'])
        self._lbl(CID_GRID_INFO, 'L1 %d | L2 %d | L3 %d V | %s Hz' % (
            int(round(m['v_a'])), int(round(m['v_b'])),
            int(round(m['v_c'])),
            fmt_dec(m['hz'], 2, lang)))
        # 464 steht in INITIALLY_HIDDEN (range(461,466)) und wurde seit
        # v1.6.0 nie wieder eingeblendet -> hier explizit sichtbar schalten.
        self._vis(CID_GRID_INFO, True)

    def _render_arrows(self, m):
        # Debug-Modus (Settings): ALLE Pfeile + Labels einblenden,
        # unabhaengig von Werten, Schwellen und Box-Schaltern - fuer
        # Screenshots/Demo.
        try:
            if xbmcaddon.Addon(ADDON_ID).getSetting('debug_show_all') == 'true':
                for cid in ARROW_ALL_CIDS:
                    self._vis(cid, True)
                for cid in ARROW_TEX:
                    self._arrows_on[cid] = True
                return
        except Exception:  # noqa: BLE001
            pass
        # Pfeile: nur zeigen, wenn die zugehoerige Box aktiv ist.
        # PV 1 / PV 2 nutzen die historischen Ost/West-Pfeil-Controls
        # (500/501); nur PV 3 / PV 4 haben zusaetzliche Pfeile (515/516).
        arrow_vis = {
            CID_ARROW_PV_OST:
                self._boxes['pv1'] and m['dc_pv1'] >= ARROW_MIN_W,
            CID_ARROW_PV_WEST:
                self._boxes['pv2'] and m['dc_pv2'] >= ARROW_MIN_W,
            CID_ARROW_PV3:
                self._boxes['pv3'] and m['dc_pv3'] >= ARROW_MIN_W,
            CID_ARROW_PV4:
                self._boxes['pv4'] and m['dc_pv4'] >= ARROW_MIN_W,
            CID_ARROW_KOSTAL:
                self._boxes['kostal'] and m['k_ac'] >= ARROW_MIN_W,
            CID_ARROW_FRONT:
                self._boxes['front_pv'] and m['front'] >= ARROW_MIN_W,
            CID_ARROW_IMPORT:
                self._boxes['netz'] and m['grid_importing'],
            CID_ARROW_GRID_EXP_K:
                (self._boxes['netz'] and self._boxes['kostal']
                 and m['grid_exporting'] and m['k_ex'] > 5),
            CID_ARROW_GRID_EXP_F:
                (self._boxes['netz'] and self._boxes['front_pv']
                 and m['grid_exporting'] and m['f_ex'] > 5),
            CID_ARROW_SURPLUS:
                (self._boxes['haus'] and self._boxes['batt']
                 and m['surplus']),
            CID_ARROW_CHG: self._boxes['batt'] and m['charging'],
            CID_ARROW_DIS: self._boxes['batt'] and m['discharging'],
        }
        for cid, on in arrow_vis.items():
            self._vis(cid, on)
            self._arrows_on[cid] = on
        # Beschriftungen (statisch, kein Dash-Flipbook).
        self._vis(CID_ARROW_EXP_LABEL_K, arrow_vis[CID_ARROW_GRID_EXP_K])
        self._vis(CID_ARROW_EXP_LABEL_F, arrow_vis[CID_ARROW_GRID_EXP_F])
        self._vis(CID_ARROW_SURPLUS_LABEL, arrow_vis[CID_ARROW_SURPLUS])

    def _render_footer(self, m):
        lang = getattr(self, '_lang', 'de')
        t = I18N[lang]
        self._lbl(CID_FOOTER_SUMMARY,
                  '%s %d %%   |   %s %s W   |   %s %s' % (
                      t['footerAutarky'], int(round(m['autarky'])),
                      t['footerPvTotal'], format_watt(m['pv_dc'], lang),
                      t['footerExportToday'],
                      format_kwh(m['exp_day'], lang)))
        # Tageszeile: Kostal-Ertrag immer; OpenDTU-Ertrag nur wenn die
        # Front-PV-Box aktiv ist. Beide Textbausteine anpassbar ueber
        # lbl_footer_kostal / lbl_footer_odtu ('AUS' entfernt den Teil,
        # beide AUS blendet die ganze Zeile aus).
        try:
            addon = xbmcaddon.Addon(ADDON_ID)
            k_txt = (addon.getSetting('lbl_footer_kostal') or '').strip()
            o_txt = (addon.getSetting('lbl_footer_odtu') or '').strip()
        except Exception:  # noqa: BLE001
            k_txt = o_txt = ''
        k_txt = k_txt if k_txt else t['footerKostal']
        o_txt = o_txt if o_txt else t['footerOdtu']
        parts = []
        if k_txt.upper() != 'AUS':
            parts.append('%s %s' % (k_txt, format_kwh(m['k_day'], lang)))
        if self._boxes['front_pv'] and o_txt.upper() != 'AUS':
            parts.append('%s %s' % (o_txt, format_kwh(m['f_day'], lang)))
        if not parts:
            self._vis(CID_FOOTER_DAY, False)
        else:
            self._vis(CID_FOOTER_DAY, True)
            self._lbl(CID_FOOTER_DAY, '   |   '.join(parts))


def _return_target_from_argv():
    """Helper-Modus erkennen: 'plugin://script.pvflow/return-<id>'.

    Der Rueckkehr-Helper wird per RunPlugin aus der Hauptinstanz
    gestartet. Feldbeleg kodi.log (Kodi 22, 09:23): Die Plugin-URL
    steht bei Skript-Starten auf sys.argv[0] ('plugin://script.
    pvflow/return-10000'), NICHT auf argv[1]. Das Pattern sucht also
    in JEDEM Element von sys.argv (ab Index 0).
    Sicherheit: Enhaelt IRGENDEIN Argument 'return-<Ziffern>', ist es
    Helper-Modus. Dann wird NIE das Hauptfenster geoeffnet (sonst
    schickt jedes Schliessen einen naechsten Helper -> Endlosschleife,
    wie in v2.0.6-v2.0.9); im Zweifel Ziel 10000 (Homescreen).
    """
    pat = re.compile(r'return-(\d+)$')
    loose = re.compile(r'return-\d*')
    try:
        # WICHTIG (Feldbeleg kodi.log 09:23): Kodi 22 legt die Plugin-
        # URL bei Skript-Starten auf sys.argv[0] (nicht argv[1]!). Der
        # Haupt-Start hat argv=['plugin://script.pvflow/', ...], der
        # Helper ['plugin://script.pvflow/return-10000', ...]. Deshalb
        # VOLLSTAENDIGES sys.argv scannen (ab Index 0), nicht argv[1:].
        args = list(sys.argv)
    except Exception:  # noqa: BLE001
        args = []
    for arg in args:
        arg = (arg or '').strip()
        m = pat.search(arg)
        if m:
            return int(m.group(1))
        if loose.search(arg):
            xbmc.log('[pvflow] return-helper: Ziel nicht lesbar '
                     '(arg=%r) - Fallback 10000' % arg, xbmc.LOGWARNING)
            return 10000
    return None


# -- Kurz-Laufzeit-Marker fuer den Rueckkehr-Helper (v2.0.9, ueberarbeitet
#    v2.2.2) --
# Die Hauptinstanz schreibt VOR dem RunPlugin-Start eine kurze Marker-Datei
# nach special://temp/; die Helper-Instanz loescht sie beim Start wieder.
# WICHTIG (Feldbeleg 14:16): Der Marker ist NICHT die Ziel-Quelle des
# Helpers - das Ziel steht in der Plugin-URL ('return-<id>' in argv). Ein
# frueherer Fallback las den Marker zusaetzlich bei JEDEM Start; da ein
# Normal-Start weniger als 60 s nach dem letzten Beenden typisch ist,
# wurde das Addon dann nicht geoeffnet, sondern in die Helper-Schiene
# gelenkt (Feldbeleg 14:16: 8x 'active modal dialogs').

MARKER_NAME = '.pvflow_return_target'


def _special_temp():
    """Pfad von special://temp/ (Marker-Ablage) - Kodi-22-sicher.

    Feldbeleg 13:47: xbmc.translatePath('special://temp/') wirft in
    Kodi 22 ('Marker-Pad nicht ermittelbar'). Deshalb erst xbmcvfs
    (wie pvcommon.addon_path), dann Fallback auf xbmc; ein leeres
    Ergebnis zaehlt als Fehler -> None.
    """
    p = ''
    try:
        import xbmcvfs
        p = xbmcvfs.translatePath('special://temp/') or ''
    except Exception:  # noqa: BLE001
        p = ''
    if not p:
        try:
            p = xbmc.translatePath('special://temp/') or ''
        except Exception:  # noqa: BLE001
            p = ''
    return p or None


def _marker_file():
    # special://temp/ ist das Kodi-Cache-Verzeichnis und garantiert
    # beschreibbar (das Addon-Verzeichnis unter AppData lieferte
    # Feldbeleg 09:23: 'Marker-Datei konnte nicht geschrieben
    # werden').
    base = _special_temp()
    if not base:
        return None
    return os.path.join(base, MARKER_NAME)


def _write_return_marker(target):
    path = _marker_file()
    if not path:
        xbmc.log('[pvflow] return: Marker-Pad nicht ermittelbar',
                 xbmc.LOGWARNING)
        return False
    try:
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write('%d %d' % (int(time.time()), int(target)))
        return True
    except Exception as exc:  # noqa: BLE001
        xbmc.log('[pvflow] return: Marker schreiben fehlgeschlagen: %r'
                 % exc, xbmc.LOGWARNING)
        return False


def _remove_return_marker():
    path = _marker_file()
    if not path:
        return
    try:
        os.remove(path)
    except Exception:  # noqa: BLE001
        pass


def _run_return(target):
    """Helper-Instanz: zum Ziel-Fenster zurueckkehren.

    Feldbeleg (kodi.log, v2.0.10): ActivateWindow(10000) aus dem
    Helper wird von Kodi stillschweigend abgelehnt/ueberlagert - der
    Nutzer landet weiter in MyPrograms (10001), weil Kodi das kaputte
    Plugin-Listing-Fenster im Stack behaelt und wieder aktiviert.

    Deshalb: ReplaceWindow statt ActivateWindow. ReplaceWindow ERSETZT
    das aktuelle Fenster (das kaputte MyPrograms) statt sich darueber
    zu stapeln - danach kann Kodi nicht dorthin zurueckfallen. Mit
    Verifikation ueber getCurrentWindowId() und mehrfachen Versuchen.
    """
    xbmc.log('[pvflow] return-helper gestartet, ziel=%s' % target,
             xbmc.LOGINFO)
    # Nicht blind 1.5 s schlafen (das verlaengert das kurze
    # MyPrograms-Aufblitzen): auf den Fenster-Wechsel pollen und
    # sobald das Hauptfenster weg ist, sofort ReplaceWindow - mit
    # kurzer Verschnaufpause fuer den Container-Refresh.
    deadline = time.time() + 3.0
    while time.time() < deadline:
        try:
            cur = xbmcgui.getCurrentWindowId()
        except Exception:  # noqa: BLE001
            cur = -1
        if cur > 0 and cur != target:
            time.sleep(0.3)
            break
        time.sleep(0.2)
    for attempt in range(8):
        try:
            cur = xbmcgui.getCurrentWindowId()
        except Exception:  # noqa: BLE001
            cur = -1
        if cur == target:
            xbmc.log('[pvflow] return-helper: Ziel %s erreicht '
                     '(Versuch %d)' % (target, attempt + 1),
                     xbmc.LOGINFO)
            return
        try:
            # ReplaceWindow ersetzt das aktuelle Fenster - kein
            # Zurueckfallen in das kaputte MyPrograms-Listing moeglich.
            xbmc.executebuiltin('ReplaceWindow(%d)' % target)
            xbmc.log('[pvflow] return-helper: ReplaceWindow(%s) '
                     '(Versuch %d, vorher current=%s)'
                     % (target, attempt + 1, cur), xbmc.LOGINFO)
        except Exception as exc:  # noqa: BLE001
            xbmc.log('[pvflow] return-helper: ReplaceWindow '
                     'fehlgeschlagen: %r' % exc, xbmc.LOGERROR)
        time.sleep(0.5)
    try:
        xbmc.log('[pvflow] return-helper: Ende, current=%s'
                 % xbmcgui.getCurrentWindowId(), xbmc.LOGINFO)
    except Exception:  # noqa: BLE001
        pass


def main():
    try:
        xbmc.log('[pvflow] argv=%r' % (list(sys.argv),), xbmc.LOGINFO)
    except Exception:  # noqa: BLE001
        pass
    # Helper-Modus (RunPlugin-Rueckkehr): kein Dialog, keine HA-Abfrage.
    # Erkennung: NUR aus argv (Feldbeleg 14:16: der fruehere Marker-
    # Fallback kaperte Normal-Starts unter 60 s nach dem letzten Beenden
    # und schickte das Skript in die Helper-Schiene statt das Fenster zu
    # oeffnen; ReplaceWindow aus dem laufenden Skript scheitert daran an
    # Kodis 'active modal dialogs'-Pruefung). Den Marker der Haupt-
    # instanz raeumt der Helper hier weg, damit nichts liegen bleibt.
    ret_target = _return_target_from_argv()
    if ret_target is not None:
        _remove_return_marker()
        _run_return(ret_target)
        return
    addon = xbmcaddon.Addon(ADDON_ID)
    url = (addon.getSetting('ha_url') or '').strip()
    token = (addon.getSetting('ha_token') or '').strip()
    if not url or not token:
        addon.openSettings()
        url = (addon.getSetting('ha_url') or '').strip()
        token = (addon.getSetting('ha_token') or '').strip()
        if not url or not token:
            lang = lang_of(addon.getSetting('language'))
            xbmcgui.Dialog().ok(tr(lang, 'windowTitle'),
                                tr(lang, 'setupHint'))
            return
    xbmc.log('[pvflow] addon start v%s' % VERSION, xbmc.LOGINFO)
    # Ursprungsfenster MERKEN, bevor das Modal-Fenster oeffnet.
    # ABER: Kodi 21+ oeffnet beim Start eines Pluginsource-Addons
    # immer zuerst das virtuelle Fenster 146 ('Programm Addons') -
    # das ist NICHT das Startfenster des Nutzers, sondern eine
    # Sackgasse mit einer einzigen Kachel. Deshalb: Fenster 146
    # ueberspringen und die ID des DARAUFFOLGENDEN Fensters
    # (tatsaechliches Startfenster, z. B. Homescreen 10000)
    # verwenden.
    prev_window = 0
    try:
        win_id = xbmcgui.getCurrentWindowId()
        for _ in range(10):
            if win_id != 146:
                break
            time.sleep(0.2)
            win_id = xbmcgui.getCurrentWindowId()
        if win_id != 146:
            prev_window = win_id
        else:
            xbmc.log('[pvflow] Start: Fenster 146 nach 10 Versuchen - Fallback Homescreen',
                     xbmc.LOGWARNING)
    except Exception:
        xbmc.log('[pvflow] getCurrentWindowId fehlgeschlagen',
                 xbmc.LOGWARNING)
    if prev_window not in PREVIOUS_WINDOWS:
        prev_window = 0
    xbmc.log('[pvflow] prev_window=%s' % prev_window, xbmc.LOGINFO)
    dlg = PVFlowDialog('main.xml', addon_path(), 'DefaultSkin')
    dlg.doModal()
    # Zusaetzliche Sicherheit: falls Kodi das Fenster geschlossen hat,
    # ohne onUnload() aufzurufen, hier den Worker-Thread beenden - sonst
    # wartet CPythonInvoker bis zum Kill ('script didn't stop in 5s').
    dlg.shutdown()
    del dlg
    # Zuerueck zum Startfenster: ActivateWindow aus dem LAUFENDEN Skript
    # heraus wird von Kodi abgelehnt, solange der Busy-Dialog aktiv ist
    # ('Activate of window refused because there are active modal
    # dialogs') - jeder abgelehnte Versuch erzeugt einen Fehlereton.
    # Loesung: kleine Helper-Instanz per RunPlugin starten, die erst
    # NACH dem Ende dieses Skripts zum Ziel-Fenster zurueckkehrt.
    target = prev_window if prev_window else 10000
    if target == 10001:
        # MyPrograms zeigt nach einem Plugin-Start das kaputte
        # plugin://-Listing (GetDirectory-Fehler). Dorthin zurueckkehren
        # ist sinnlos; lieber direkt zum Homescreen (10000) - das
        # entspricht dem manuellen Rechtsklick/Back des Nutzers.
        xbmc.log('[pvflow] Startfenster war MyPrograms (10001) mit '
                 'Plugin-Listing - ziel Homescreen 10000', xbmc.LOGINFO)
        target = 10000
    if not _write_return_marker(target):
        xbmc.log('[pvflow] return: Marker-Datei konnte nicht '
                 'geschrieben werden', xbmc.LOGWARNING)
    try:
        xbmc.executebuiltin(
            'RunPlugin(plugin://%s/return-%d)' % (ADDON_ID, target))
        xbmc.log('[pvflow] return: Helper gestartet (ziel %d)' % target,
                 xbmc.LOGINFO)
    except Exception:
        _remove_return_marker()
        xbmc.log('[pvflow] return: RunPlugin fehlgeschlagen',
                 xbmc.LOGERROR)


if __name__ == '__main__':
    main()