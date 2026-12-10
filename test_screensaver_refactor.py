# -*- coding: utf-8 -*-
"""Tests fuer die reine Logik von screensaver.pvflow.

Kodi-Abhaengigkeit wird ersetzt: minimale Stubs fuer xbmcvfs/xbmc/
xbmcaddon/xbmcgui werden vor dem Import registriert, sodass pvcommon
und entrypoint ohne Kodi lauffaehig sind (Trennschneide-Regel).
"""
import os
import sys
import types

ROOT = os.path.abspath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), 'screensaver.pvflow'))
sys.path.insert(0, ROOT)

# --- Kodi-Abhaengigkeit ersetzen, damit Imports ohne Kodi laufen --------
fake_vfs = types.ModuleType('xbmcvfs')
fake_vfs.translatePath = lambda p: p
sys.modules['xbmcvfs'] = fake_vfs

fake_xbmc = types.ModuleType('xbmc')
fake_xbmc.log = lambda *a, **k: None
fake_xbmc.LOGINFO = 0
fake_xbmc.LOGDEBUG = 0
fake_xbmc.LOGWARNING = 1
fake_xbmc.executebuiltin = lambda *a, **k: None
fake_xbmc.Monitor = object
sys.modules['xbmc'] = fake_xbmc

fake_xbmcaddon = types.ModuleType('xbmcaddon')
fake_xbmcaddon.Addon = lambda *a, **k: None
sys.modules['xbmcaddon'] = fake_xbmcaddon

fake_xbmcgui = types.ModuleType('xbmcgui')
fake_xbmcgui.WindowXMLDialog = object
sys.modules['xbmcgui'] = fake_xbmcgui

import pvcommon as pc  # noqa: E402
import chart as ch  # noqa: E402
import entrypoint as ep  # noqa: E402

FAILURES = []


def check(name, got, want):
    if got != want:
        FAILURES.append('%s: got %r, want %r' % (name, got, want))


def near(name, got, want, tol=0.01):
    if abs(got - want) > tol:
        FAILURES.append('%s: got %r, want ~%r' % (name, got, want))


def test_pvcommon():
    states = {
        'a': {'state': '12.5'},
        'b': {'state': 'unknown'},
        'c': {},
        'd': {'state': None},
    }
    check('num ok', pc.num(states, 'a'), 12.5)
    check('num unknown', pc.num(states, 'b', 3.0), 3.0)
    check('num leer', pc.num(states, 'c', -1.0), -1.0)
    check('num None', pc.num(states, 'd', 0.0), 0.0)
    check('num fehlt', pc.num(states, 'z', 7.0), 7.0)

    ok_states = {'a': {'state': '1'}, 'b': {'state': 'unknown'},
                 'c': {'state': 'unavailable'}, 'd': {}, 'e': {'state': None}}
    check('is_ok a', pc.is_ok(ok_states, 'a'), True)
    check('is_ok b', pc.is_ok(ok_states, 'b'), False)
    check('is_ok c', pc.is_ok(ok_states, 'c'), False)
    check('is_ok d', pc.is_ok(ok_states, 'd'), False)
    check('is_ok e', pc.is_ok(ok_states, 'e'), False)
    check('is_ok fehlt', pc.is_ok(ok_states, 'z'), False)

    check('watt klein', pc.format_watt(42), '42')
    check('watt tausender', pc.format_watt(4250), '4.250')
    check('watt million', pc.format_watt(1234567), '1.234.567')
    check('watt negativ', pc.format_watt(-99), '-99')
    check('kwh', pc.format_kwh(12.34), '12,3 kWh')
    check('kwh bare', pc.format_kwh_bare(7.77), '7,8')


def test_sun_position():
    """Sonne positioniert nach Elevation/Azimut, HA-Konvention 0=Nord.

    sun_position liefert bereits zentrierte (x - size/2), geklemmte Werte.
    """
    # Live-Werte von Stefan (10.12.2026, 12:24): az=169.4, elev=12.5.
    # Sued (180) -> Mitte; 169.4 leicht oestlich von Mitte, tief.
    x, y, s = ep.sun_position(elev=12.47, azim=169.39)
    near('x sued-mitte', x, 0.441)   # 79.4/180
    near('y tief', y, 0.088)         # 0.10 - 0.139*0.085
    near('size gross', s, 0.210)

    # Sonnenaufgang Ost (90): links, am Horizont, am groessten.
    x, y, s = ep.sun_position(elev=0.5, azim=90.0)
    near('x ost', x, 0.0)
    near('y horizont', y, 0.100)
    near('size ost', s, 0.22)

    # Sonnenuntergang West (270): rechts, am Horizont.
    x, y, s = ep.sun_position(elev=0.5, azim=270.0)
    near('x west', x, 1.0)

    # Zenit (elev 90): ganz oben, am kleinsten.
    x, y, s = ep.sun_position(elev=90.0, azim=180.0)
    near('y zenit', y, 0.015)
    near('size zenit', s, 0.15)

    # Winter-Flanke (elev 12, az 130 = SSE): leicht links von Mitte.
    x, y, s = ep.sun_position(elev=12.0, azim=130.0)
    near('x sse', x, 0.222)

    # Alle Ergebnisse muessen im sicheren 0..1-Bereich liegen.
    for elev, azim in ((0.1, 0.0), (0.1, 180.0), (0.1, 359.0),
                       (89.0, 45.0), (-5.0, 200.0)):
        x, y, s = ep.sun_position(elev=elev, azim=azim)
        if not (0.0 <= x <= 1.0 and 0.0 <= y <= 1.0 and 0.0 < s <= 0.3):
            FAILURES.append('bereich elev=%s az=%s: %r' % (elev, azim, (x, y, s)))


def test_chart_coordinates():
    """Die Bahnkoordinaten folgen derselben Logik wie sun_position()."""
    x, y = ch.sun_xy(elev=12.47, azim=169.39)
    near('chart x sued-mitte', x / ch.W, 0.441)
    near('chart y tief', y / ch.H, 0.088)


def test_chart_sun_path():
    """Die Tagesbahn folgt dem echten Sonnenstand (Berlin, Winter).

    Referenz: 10.12., 12:00 MEZ, Berlin (52.5, 13.4) -> elev ~14.3,
    azim ~180+ (HA-Konvention 0=Nord). Die Bahn besteht nur aus
    Punkten ueber dem Horizont und ist symmetrisch zur Mittagssonne.
    (Bewusste Modellwahl: keine Laengengrad-Korrektur der wahren
    Ortszeit, damit die Bahn zur angezeigten Uhrzeit passt.)
    """
    elev, azim = ch.elev_azim(52.5, 13.4, 344, 12.0)
    near('elev 12:00 Berlin Winter', elev, 14.3, 1.5)
    near('azim 12:00 Berlin Winter', azim, 185.0, 5.0)

    # Mittag: Sonne sueedlich (azimut ~180) und am hoechsten.
    pts = ch.todays_path(52.5, 13.4, day_of_year=344)
    if not pts:
        FAILURES.append('todays_path leer')
        return
    import operator
    _elev = operator.itemgetter(0)
    mid = max(pts, key=_elev)
    near('hoogpunkt sueed', mid[1], 180.0, 2.0)
    check('alle punkte ueber horizon', all(e > 0.0 for e, a in pts), True)

    # Sommer: laengerer Tag, hoeherer Mittag.
    pts_summer = ch.todays_path(52.5, 13.4, day_of_year=172)
    mid_summer = max(pts_summer, key=_elev)
    if mid_summer[0] <= mid[0]:
        FAILURES.append('sommer nicht hoeher als winter')


def test_entrypoint():
    check('AUTH_PREFIX', ep.AUTH_PREFIX, 'Bearer ')
    check('TICK', ep.TICK, 1.0)
    check('SUN_SIZE_MIN', ep.SUN_SIZE_MIN, 0.15)
    check('SUN_SIZE_MAX', ep.SUN_SIZE_MAX, 0.22)
    check('BATT_LEVELS', ep.BATT_LEVELS, 21)
    check('FETCH_INTERVAL_MIN', ep.FETCH_INTERVAL_MIN, 2)
    check('ENTITIES sun.sun', 'sun.sun' in ep.ENTITIES, True)
    check('ENTITIES_BASE sun.sun', 'sun.sun' in ep.ENTITIES_BASE, True)
    check('ENTITIES_BASE ksem nicht mehr hart', 'sensor.ksem_ac_meter_watts' in ep.ENTITIES_BASE, False)
    check('BOX_DEFAULTS netz_w', 'sensor.ksem_ac_meter_watts' in ep.BOX_DEFAULTS['netz_w'], True)
    check('BOX_DEFAULTS front_ch1', ep.BOX_DEFAULTS['front_ch1'], 'sensor.front_ch1_power')
    check('BOX_DEFAULTS front_ch2', ep.BOX_DEFAULTS['front_ch2'], 'sensor.front_ch2_power')
    check('BOX_DEFAULTS front_ch4', ep.BOX_DEFAULTS['front_ch4'], 'sensor.front_ch4_power')
    check('BOX_DEFAULTS batt_p', ep.BOX_DEFAULTS['batt_p'], 'sensor.wechselrichter_battery_power')
    check('BOX_DEFAULTS netz_hz', ep.BOX_DEFAULTS['netz_hz'], 'sensor.ksem_ac_meter_hz')
    check('entities_for front=False', 'sensor.front_ch1_power' in ep.entities_for(front=False), False)
    check('entities_for front=True', 'sensor.front_ch1_power' in ep.entities_for(front=True), True)
    check('entities_for extra', 'sensor.test_extra' in ep.entities_for(front=True, extra=['sensor.test_extra']), True)
    check('Box-CID-Panel 490', ep.CID_BOX_PANEL_PV_OST, 490)
    check('Box-CID-Panel 495', ep.CID_BOX_PANEL_NETZ, 495)
    import inspect
    sig = inspect.signature(ep.fetch_states)
    check('fetch_states sig', list(sig.parameters), ['url', 'token', 'entities'])


def main():
    test_pvcommon()
    test_sun_position()
    test_chart_coordinates()
    test_chart_sun_path()
    test_entrypoint()
    if FAILURES:
        print('FEHLER:')
        for f in FAILURES:
            print(' -', f)
        sys.exit(1)
    print('ALLE TESTS OK')


if __name__ == '__main__':
    main()
