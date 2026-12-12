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
        # Leerer String -> label_from faellt auf LABEL_DEFAULTS zurueck.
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
check('pv3: kWp-Label sichtbar mit Default-Text',
      _ctrls[ep.CID_PV3_KWP]._visible
      and _ctrls[ep.CID_PV3_KWP]._label == '4,60 kWp')
check('pv4: kWp-Label sichtbar mit Default-Text',
      _ctrls[ep.CID_PV4_KWP]._visible
      and _ctrls[ep.CID_PV4_KWP]._label == '4,60 kWp')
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

if FAILS:
    print('%d FEHLER' % len(FAILS))
    sys.exit(1)
print('ALLE SZENE-ENTRYPOINT-TESTS OK')
