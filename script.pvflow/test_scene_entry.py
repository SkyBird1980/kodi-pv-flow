# -*- coding: utf-8 -*-
"""Smoke-Test fuer den Animations-Pfad von addon.py (ohne Kodi).

xbmc/xbmcaddon/xbmcgui werden gemockt; PVFlowDialog wird NICHT
instantiiert (kein echtes Fenster), sondern die Szene-Logik ueber eine
neue Instanz mit gesetzten Attributen gefahren - wie im Addon, nur
ohne GUI. Prueft: Tag/Nacht-Umschaltung, Sterne-Funkeln (kein Reset),
Wolken-Drift, Strahlen-Drehung, Dash-Pfeile, Batterie-Puls, PV3/PV4-
kWp-Sublabels und die Close-Button-Logik (ID 390).

Aufruf:  python test_scene_entry.py   (im Addon-Ordner)
"""
import os
import sys
import types

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# --- xbmc-Module mocken, BEVOR entrypoint importiert wird -------------
_calls = []          # (methode, cid, wert) fuer Pruefungen


class FakeCtrl(object):
    def __init__(self, cid):
        self._cid = cid
        self._visible = True
        self._label = ''
        self._image = None
        self._pos = (0, 0)

    def setVisible(self, v):
        self._visible = bool(v)
        _calls.append(('vis', self._cid, v))

    def isVisible(self):
        return self._visible

    def setLabel(self, t):
        self._label = t

    def getLabel(self):
        return self._label

    def setImage(self, p):
        self._image = p
        _calls.append(('img', self._cid, p))

    def getPosition(self):
        return self._pos

    def setPosition(self, x, y):
        self._pos = (x, y)
        _calls.append(('pos', self._cid, (x, y)))

    def getWidth(self):
        return 100

    def getHeight(self):
        return 100


for name in ('xbmc', 'xbmcaddon', 'xbmcgui'):
    mod = types.ModuleType(name)
    sys.modules[name] = mod
sys.modules['xbmc'].LOGWARNING = 1
sys.modules['xbmc'].LOGINFO = 2
sys.modules['xbmc'].LOGDEBUG = 0
sys.modules['xbmc'].log = lambda *a, **k: None
sys.modules['xbmc'].Monitor = object
sys.modules['xbmc'].executebuiltin = lambda *a, **k: None
sys.modules['xbmcaddon'].Addon = lambda *a, **k: None
sys.modules['xbmcgui'].WindowXMLDialog = object
sys.modules['xbmcgui'].Control = object

import addon as ep  # noqa: E402

FAILS = []


def check(name, cond):
    print(('PASS  ' if cond else 'FAIL  ') + name)
    if not cond:
        FAILS.append(name)


# --- Instanz "kalt" aufbauen (ohne __init__, da WindowXMLDialog gemockt)
dlg = ep.PVFlowDialog.__new__(ep.PVFlowDialog)
import threading  # noqa: E402
dlg._stop = threading.Event()
dlg._media = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          'resources', 'skins', 'DefaultSkin', 'media')
dlg._tex_cache = {}
dlg._batt_sel = None
dlg._banner = None
dlg._mode = None
dlg._texts = {}
dlg._boxes = {'pv1': True, 'pv2': True, 'kostal': True,
              'front_pv': True, 'haus': True, 'netz': True, 'batt': True,
              'pv3': False, 'pv4': False}
dlg._anim_t = 0.0
dlg._night = False
dlg._star_frames = [None] * ep.STAR_COUNT
dlg._ray_frame = None
dlg._pulse_frame = None
dlg._cloud_x = [None] * ep.CLOUD_COUNT
dlg._dash_frames = {}
dlg._m = None
dlg._arrows_on = {}

_ctrls = {}


def fake_get_ctrl(cid):
    if cid not in _ctrls:
        _ctrls[cid] = FakeCtrl(cid)
    return _ctrls[cid]


dlg.getControl = fake_get_ctrl
dlg.getWidth = lambda: 1920
dlg.getHeight = lambda: 1080

# --- 1) Tag: Banner tag, Sterne aus, Wolken an -------------------------
dlg._m = {'night': False, 'charging': False, 'discharging': False}
dlg._render_scene()
check('tag: Banner Tag sichtbar', _ctrls[ep.CID_BANNER_DAY]._visible)
check('tag: Banner Nacht versteckt', not _ctrls[ep.CID_BANNER_NIGHT]._visible)
check('tag: Mond versteckt', not _ctrls[ep.CID_MOON]._visible)
check('tag: Sterne versteckt',
      all(not _ctrls[ep.CID_STAR_BASE + i]._visible
          for i in range(ep.STAR_COUNT)))
check('tag: Wolken sichtbar',
      all(_ctrls[ep.CID_CLOUD_BASE + i]._visible for i in range(ep.CLOUD_COUNT)))

# --- 2) Nacht: Wechsel, Sterne an, Wolken aus ---------------------------
dlg._m = {'night': True, 'charging': False, 'discharging': False}
dlg._render_scene()
check('nacht: Banner Nacht sichtbar', _ctrls[ep.CID_BANNER_NIGHT]._visible)
check('nacht: Mond sichtbar', _ctrls[ep.CID_MOON]._visible)
check('nacht: Sterne sichtbar',
      all(_ctrls[ep.CID_STAR_BASE + i]._visible
          for i in range(ep.STAR_COUNT)))
check('nacht: Wolken versteckt',
      all(not _ctrls[ep.CID_CLOUD_BASE + i]._visible
          for i in range(ep.CLOUD_COUNT)))

# --- 3) Sterne funkeln ueber Zeit (Flipbook laeuft, kein Reset) ---------
imgs_before = {c: _ctrls[c]._image for c in
               [ep.CID_STAR_BASE + i for i in range(ep.STAR_COUNT)]}
for _ in range(80):                      # 8 s bei 0.1 s
    dlg._anim_t += ep.ANIM_TICK
    dlg._render_scene()
imgs_after = {c: _ctrls[c]._image for c in imgs_before}
check('sterne: Flipbook hat sich gedreht', imgs_before != imgs_after)
check('sterne: nicht alle gleich (versetzte Phasen)',
      len(set(imgs_after.values())) > 1)
# Kein Reset: gleiche anim_t -> gleiche Frames (Re-Render stabil)
dlg._render_scene()
snap = {c: _ctrls[c]._image for c in imgs_after}
for _ in range(5):
    dlg._anim_t += ep.ANIM_TICK
    dlg._render_scene()
dlg._anim_t -= 5 * ep.ANIM_TICK
dlg._render_scene()
check('sterne: zurueckgedreht = gleiche Frames (kein Reset-Effekt)',
      snap == {c: _ctrls[c]._image for c in snap})

# --- 4) Wolken-Drift setPosition ---------------------------------------
dlg._m = {'night': False, 'charging': False, 'discharging': False}
dlg._render_scene()
xs0 = [_ctrls[ep.CID_CLOUD_BASE + i]._pos[0] for i in range(ep.CLOUD_COUNT)]
for _ in range(30):
    dlg._anim_t += ep.ANIM_TICK
    dlg._render_scene()
xs1 = [_ctrls[ep.CID_CLOUD_BASE + i]._pos[0] for i in range(ep.CLOUD_COUNT)]
check('wolken: Position aendert sich (Drift)', xs0 != xs1)
check('wolken: Y-Position bleibt (nur X driftet)',
      all(_ctrls[ep.CID_CLOUD_BASE + i]._pos[1] == 0
          for i in range(ep.CLOUD_COUNT)))

# --- 5) Strahlen-Flipbook (nur wenn Sonne sichtbar) ---------------------
_ctrls[ep.CID_SUN_RAYS] = FakeCtrl(ep.CID_SUN_RAYS)
_ctrls[ep.CID_SUN_RAYS]._visible = True
dlg._render_scene()
r0 = _ctrls[ep.CID_SUN_RAYS]._image
for _ in range(30):
    dlg._anim_t += ep.ANIM_TICK
    dlg._render_scene()
check('strahlen: Flipbook laeuft', r0 != _ctrls[ep.CID_SUN_RAYS]._image)
_ctrls[ep.CID_SUN_RAYS]._visible = False
r_off = _ctrls[ep.CID_SUN_RAYS]._image
for _ in range(30):
    dlg._anim_t += ep.ANIM_TICK
    dlg._render_scene()
check('strahlen: versteckt = kein Texturenwechsel',
      r_off == _ctrls[ep.CID_SUN_RAYS]._image)

# --- 6) Dash-Pfeile nur fuer sichtbare Pfeile ---------------------------
dlg._arrows_on = {ep.CID_ARROW_PV_OST: True, ep.CID_ARROW_CHG: True}
_ctrls[ep.CID_ARROW_PV_OST] = FakeCtrl(ep.CID_ARROW_PV_OST)
_ctrls[ep.CID_ARROW_CHG] = FakeCtrl(ep.CID_ARROW_CHG)
_ctrls[ep.CID_ARROW_DIS] = FakeCtrl(ep.CID_ARROW_DIS)
dlg._render_scene()
a_ost0 = _ctrls[ep.CID_ARROW_PV_OST]._image
a_dis0 = _ctrls[ep.CID_ARROW_DIS]._image
for _ in range(20):
    dlg._anim_t += ep.ANIM_TICK
    dlg._render_scene()
check('pfeile: sichtbarer Pfeil hat Dash-Flipbook',
      a_ost0 != _ctrls[ep.CID_ARROW_PV_OST]._image)
check('pfeile: unsichtbarer Pfeil unveraendert',
      a_dis0 == _ctrls[ep.CID_ARROW_DIS]._image)
# Alle PV-DC-Pfeile sind AMBER (Card-Paritaet): PV1 = rd_amber.
check('pfeile: Textur-Name im Dash-Format (PV1 = amber)',
      _ctrls[ep.CID_ARROW_PV_OST]._image
      and os.path.basename(_ctrls[ep.CID_ARROW_PV_OST]._image)
      .startswith('arrow_rd_amber_p'))

# --- 7) Batterie-Puls ----------------------------------------------------
dlg._m = {'night': False, 'charging': True, 'discharging': False}
dlg._render_scene()
check('batt-puls: bei Ladefluss sichtbar', _ctrls[ep.CID_BATT_PULSE]._visible)
p0 = _ctrls[ep.CID_BATT_PULSE]._image
for _ in range(20):
    dlg._anim_t += ep.ANIM_TICK
    dlg._render_scene()
check('batt-puls: Flipbook laeuft', p0 != _ctrls[ep.CID_BATT_PULSE]._image)
dlg._m = {'night': False, 'charging': False, 'discharging': False}
dlg._render_scene()
check('batt-puls: ohne Fluss versteckt', not _ctrls[ep.CID_BATT_PULSE]._visible)
dlg._boxes['batt'] = False
dlg._m = {'night': False, 'charging': True, 'discharging': False}
dlg._render_scene()
check('batt-puls: Box aus = versteckt', not _ctrls[ep.CID_BATT_PULSE]._visible)

# --- 8) Ohne Daten (self._m = None): Zeit-Fallback laeuft nicht crashen -
dlg._m = None
dlg._render_scene()
check('ohne Daten: Szene laeuft (kein Crash, Banner gesetzt)',
      dlg._banner in (True, False))

# --- 9) PV3/PV4 kWp-Sublabel (Card-Paritaet wr3_sub/wr4_sub) ------------
class FakeAddon(object):
    def getSetting(self, key):
        # Leerer String -> label_from faellt auf den deutschen Sprach-
        # Default zurueck (language leer = 'de').
        return ''


dlg._boxes['pv3'] = True
dlg._boxes['pv4'] = True
dlg._show_front = True  # wird im echten Lauf aus _boxes['front_pv'] gesetzt
m_pv = {'night': False, 'sun_elev': None, 'sun_az': None,
        'dc_pv1': 1000, 'dc_pv2': 2000, 'dc_pv3': 3000, 'dc_pv4': 4000,
        'k_ac': 6000, 'front': 500, 'od_online': False,
        'ch_ents': [], 'ch': (), 'batt_p': 900, 'soc': 50, 'kwh': 3.5,
        'charging': False, 'discharging': False, 'grid': -800,
        'grid_importing': False, 'grid_exporting': True, 'k_ex': 0,
        'f_ex': 0, 'hz': 50.0, 'v_a': 230, 'v_b': 231, 'v_c': 229,
        'house': 7000, 'autarky': 0.5, 'pv_dc': 10000, 'k_day': 0,
        'f_day': 0, 'exp_day': 0}
_ctrls[ep.CID_PV3_KWP] = FakeCtrl(ep.CID_PV3_KWP)
_ctrls[ep.CID_PV4_KWP] = FakeCtrl(ep.CID_PV4_KWP)
dlg._render_panels(m_pv, FakeAddon())
check('pv3: kWp-Label ohne Default (Text leer, Box an)',
      _ctrls[ep.CID_PV3_KWP]._visible
      and _ctrls[ep.CID_PV3_KWP]._label == '')
check('pv4: kWp-Label ohne Default (Text leer, Box an)',
      _ctrls[ep.CID_PV4_KWP]._visible
      and _ctrls[ep.CID_PV4_KWP]._label == '')
dlg._boxes['pv3'] = False
dlg._boxes['pv4'] = False
dlg._render_panels(m_pv, FakeAddon())
check('pv3/pv4: Box aus -> kWp-Label versteckt',
      not _ctrls[ep.CID_PV3_KWP]._visible
      and not _ctrls[ep.CID_PV4_KWP]._visible)

# --- 10) Close-Button-Logik (v2.1.6): ID 390, Klick schliesst; Escape/Back;
#       die Screensaver-Stern-ID 330 schliesst NICHT mehr. --------------
closed = []
dlg.close = lambda: closed.append(True)
check('close: CID_CLOSE_BUTTON ist 390 (war 330)', ep.CID_CLOSE_BUTTON == 390)
check('close: 390 steht in CLOSE_CLICK_IDS', ep.CID_CLOSE_BUTTON in ep.CLOSE_CLICK_IDS)
dlg.onClick(ep.CID_CLOSE_BUTTON)
check('close: Klick auf 390 schliesst', closed == [True])
closed.clear()
dlg.onClick(ep.CID_STAR_BASE)   # 330 = Stern: darf NICHT schliessen
check('close: Klick auf 330 (Stern) schliesst NICHT', closed == [])
dlg._stop.clear()
dlg.onKeyDown(10)
check('close: Escape (keyCode 10) schliesst', closed == [True])
closed.clear()
dlg.onKeyDown(92)
check('close: Back (keyCode 92) schliesst', closed == [True])
closed.clear()
dlg.onControllerBack()
check('close: onControllerBack schliesst', closed == [True])

# --- 11) i18n: Spracheinstellung + Formatierung (v2.2.0) -----------------
check('i18n: lang_of mappt Deutsch/English',
      ep.lang_of('Deutsch') == 'de' and ep.lang_of('English') == 'en')
check('i18n: lang_of faellt auf de zurueck',
      ep.lang_of('') == 'de' and ep.lang_of(None) == 'de'
      and ep.lang_of('Franzoesisch') == 'de')
check('i18n: LABEL_DEFAULTS == deutsche I18N-Defaults',
      ep.LABEL_DEFAULTS == {k: ep.I18N['de'][k] for k in ep.LABEL_KEYS})
check('i18n: format_watt/de/en',
      ep.format_watt(4250) == '4.250' and ep.format_watt(4250, 'en') == '4,250')
check('i18n: format_kwh/de/en',
      ep.format_kwh(3.5) == '3,5 kWh' and ep.format_kwh(3.5, 'en') == '3.5 kWh')


class FakeAddonLang(object):
    def __init__(self, lang, overrides=None):
        self._lang = lang
        self._ov = overrides or {}

    def getSetting(self, key):
        if key == 'language':
            return self._lang
        return self._ov.get(key, '')


check('i18n: label_from Leer -> English-Default',
      ep.label_from(FakeAddonLang('English'), 'haus_verbr')
      == 'Consumption (smoothed)')
check('i18n: label_from Ueberschreibung gewinnt gegen Sprach-Default',
      ep.label_from(FakeAddonLang('English', {'lbl_haus_verbr': 'MEIN'}),
                    'haus_verbr') == 'MEIN')
check('i18n: label_from AUS blendet aus',
      ep.label_from(FakeAddonLang('Deutsch', {'lbl_haus_verbr': 'AUS'}),
                    'haus_verbr') is None)

# Statische XML-Texte: Englisch setzen und zurueck auf Deutsch.
dlg._lang = 'en'
dlg._apply_static_texts()
check('i18n: en -> Batterie-Status uebersetzt',
      _ctrls[ep.CID_BATT_CHG]._label == 'Charging'
      and _ctrls[ep.CID_BATT_DIS]._label == 'Discharging'
      and _ctrls[ep.CID_BATT_IDLE]._label == 'Idle')
check('i18n: en -> Netz-Labels uebersetzt',
      _ctrls[ep.CID_GRID_IMP]._label == 'Import'
      and _ctrls[ep.CID_GRID_EXP]._label == 'Export')
check('i18n: en -> Fenstertitel + Close-Button',
      _ctrls[ep.CID_WINDOW_TITLE]._label == 'PV Energy Flow'
      and _ctrls[ep.CID_CLOSE_BUTTON]._label == 'Close')
dlg._lang = 'de'
dlg._apply_static_texts()
check('i18n: de -> Texte zurueckgesetzt',
      _ctrls[ep.CID_BATT_CHG]._label == 'Lädt'
      and _ctrls[ep.CID_WINDOW_TITLE]._label == 'PV Energiefluss')

# Render-Pfad mit Englisch: PV-3/4-kWp-Defaults sind leer (keine
# erfundenen Anzeigewerte - universelle Nutzbarkeit).
dlg._lang = 'en'
dlg._boxes['pv3'] = True
_ctrls[ep.CID_PV3_KWP] = FakeCtrl(ep.CID_PV3_KWP)
dlg._render_panels(m_pv, FakeAddonLang('English'))
check('i18n: en -> kWp-Default leer (kein erfundener Wert)',
      _ctrls[ep.CID_PV3_KWP]._label == '')
dlg._boxes['pv3'] = False
dlg._lang = 'de'

# --- 12) Speicher-Beschriftung: Name + Kapazitaet getrennt (v2.2.0) ---
dlg._boxes['batt'] = True  # Section 7 hatte die Box wieder aus
batt_m = {'night': False, 'sun_elev': None, 'sun_az': None,
          'dc_pv1': 0, 'dc_pv2': 0, 'dc_pv3': 0, 'dc_pv4': 0,
          'k_ac': 0, 'front': 0, 'od_online': False,
          'ch_ents': [], 'ch': (), 'batt_p': 0, 'soc': 50,
          'kwh': 4.0, 'batt_cap': 8.0,
          'charging': False, 'discharging': False, 'grid': 0,
          'grid_importing': False, 'grid_exporting': False,
          'k_ex': 0, 'f_ex': 0, 'hz': 50.0, 'v_a': 230, 'v_b': 230,
          'v_c': 230, 'house': 0, 'autarky': 0, 'pv_dc': 0,
          'k_day': 0, 'f_day': 0, 'exp_day': 0}
dlg._texts = {'batt_name': 'HVS'}
dlg._render_battery(batt_m)
check('batt: Name + aktueller Stand + Kapazitaet',
      _ctrls[ep.CID_BATT_INFO]._label == 'HVS | 4,0 kWh / 8,0 kWh')
dlg._render_battery(dict(batt_m, batt_cap=0.0))
check('batt: ohne Kapazitaet -> kein Kapazitaets-Teil (keine Fehlbennung)',
      _ctrls[ep.CID_BATT_INFO]._label == 'HVS | 4,0 kWh')
dlg._render_battery(dict(batt_m, kwh=None, batt_cap=0.0))
check('batt: weder Stand noch Kapazitaet -> nur Name',
      _ctrls[ep.CID_BATT_INFO]._label == 'HVS')
dlg._texts = {'batt_name': None}
dlg._render_battery(batt_m)
check('batt: AUS blendet die Zeile aus',
      not _ctrls[ep.CID_BATT_INFO]._visible)
dlg._texts = {'batt_name': 'HVS'}
dlg._render_battery(batt_m)
check('batt: wieder sichtbar mit Text',
      _ctrls[ep.CID_BATT_INFO]._visible
      and _ctrls[ep.CID_BATT_INFO]._label == 'HVS | 4,0 kWh / 8,0 kWh')
dlg._lang = 'en'
dlg._render_battery(batt_m)
check('batt: en -> Dezimalpunkt',
      _ctrls[ep.CID_BATT_INFO]._label == 'HVS | 4.0 kWh / 8.0 kWh')
dlg._lang = 'de'
check('batt: parse_capacity_kwh (Komma/Punkt/leer/ungueltig)',
      ep.parse_capacity_kwh('7,7') == 7.7
      and ep.parse_capacity_kwh('7.7') == 7.7
      and ep.parse_capacity_kwh('') == 0.0
      and ep.parse_capacity_kwh('abc') == 0.0
      and ep.parse_capacity_kwh('-3') == 0.0)

# --- 13) Skin-ID-Vorfilter + Marker-Pfad (v2.2.1) ------------------------
_skin_base = os.path.dirname(os.path.abspath(__file__))
_skin_cids = ep._scan_skin_cids(_skin_base)
check('scan: echte Skin-IDs erkannt (423/456)',
      423 in _skin_cids and 456 in _skin_cids)
check('scan: Phantom-IDs 339/466/467 nicht im Set',
      not ({339, 466, 467} & _skin_cids))
check('scan: BKW-Titel-Control 422 im Set', 422 in _skin_cids)
check('scan: fehlende Basis -> leere Menge',
      ep._scan_skin_cids(os.path.join(_skin_base, 'gibts_nicht')) == set())
dlg._known_cids = {456}
check('ctrl: Vorfilter - unbekannte ID wird nicht abgefragt',
      dlg._ctrl(999) is None)
dlg._known_cids = None
import tempfile  # noqa: E402
_vfs = types.ModuleType('xbmcvfs')
_vfs.translatePath = lambda p: tempfile.gettempdir()
sys.modules['xbmcvfs'] = _vfs
check('marker: Pfad via xbmcvfs ermittelbar',
      (ep._marker_file() or '').endswith(ep.MARKER_NAME))

# v2.2.2: Helper-Ziel kommt NUR aus argv (Feldbeleg 14:16). Ein frischer
# Marker darf einen Normal-Start nicht in die Helper-Schiene lenken, und
# der alte Marker-Fallback _consume_return_marker ist entfernt.
_old_argv = list(sys.argv)
try:
    ep._write_return_marker(10000)
    sys.argv = ['plugin://script.pvflow/', '1', '', 'resume:false']
    check('helper: frischer Marker aendert den Normal-Start nicht',
          ep._return_target_from_argv() is None)
    check('helper: Marker-Fallback _consume_return_marker entfernt',
          not hasattr(ep, '_consume_return_marker'))
    sys.argv = ['plugin://script.pvflow/return-10000', '-1', '', 'resume:false']
    check('helper: argv-Ziel wird erkannt',
          ep._return_target_from_argv() == 10000)
finally:
    sys.argv = _old_argv
ep._remove_return_marker()

# --- Sonnen-Abbildung: KEINE >300-Faltung (Regression v2.2.5) -------------
# Das alte Folding (azim > 300 -> -60..0) klemmte den Sommer-Sonnenuntergang
# (Azimut ~305-315) faelschlich auf den linken Rand (wie in der HA-Card bis
# v20261219g). Ost=90 bis West=270 = volle Breite, ausserhalb geklemmt.
_x_ost, _, _ = ep.sun_position(0.0, 90.0)
_x_sued, _, _ = ep.sun_position(45.0, 180.0)
_x_west, _, _ = ep.sun_position(0.0, 270.0)
_x_ut, _, _ = ep.sun_position(5.0, 305.0)
_x_sw, _, _ = ep.sun_position(10.0, 225.0)
check('Sonne: Ost (Az 90) -> links (x=0.0)', abs(_x_ost - 0.0) < 1e-9)
check('Sonne: Sued (Az 180) -> Mitte (x=0.5)', abs(_x_sued - 0.5) < 1e-9)
check('Sonne: West (Az 270) -> rechts (x=1.0)', abs(_x_west - 1.0) < 1e-9)
check('Sonne: Sommer-Untergang (Az 305) -> rechts (x=1.0)', abs(_x_ut - 1.0) < 1e-9)
check('Sonne: Suedwest (Az 225) -> x=0.75', abs(_x_sw - 0.75) < 1e-9)
import chart  # noqa: E402
_cx_ut, _ = chart.sun_xy(5.0, 305.0)
check('Bogen: Az 305 -> x=Breite (rechts)', abs(_cx_ut - chart.W) < 1e-6)
_cx_ost, _ = chart.sun_xy(0.0, 90.0)
check('Bogen: Az 90 -> x=0 (links)', abs(_cx_ost) < 1e-6)

# --- Footer 'PV gesamt': BKW-DC muss in der Abfrage-Liste stehen (v2.2.11) ---
# Regression: sensor.opendtu_dc_power stand nicht in ENTITIES_BASE -> wurde nie
# abgefragt, pv_dc enthielt fuer das Balkonkraftwerk immer 0 (nur Haupt-WR).
_ents = ep.entities_from(FakeAddon())
check('Footer: BKW-DC-Entitaet wird abgefragt (pv_dc)',
      'sensor.opendtu_dc_power' in _ents)

if FAILS:
    print('%d FEHLER' % len(FAILS))
    sys.exit(1)
print('ALLE SZENE-ENTRYPOINT-TESTS OK')