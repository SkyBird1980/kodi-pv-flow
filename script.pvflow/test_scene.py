# -*- coding: utf-8 -*-
"""Tests fuer scene.py (Animierte-Szene-Logik, ohne Kodi lauffaehig).

Aufruf:  python test_scene.py   (im Addon-Ordner oder Repo-Root)
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene  # noqa: E402

FAILS = []


def check(name, cond):
    print(('PASS  ' if cond else 'FAIL  ') + name)
    if not cond:
        FAILS.append(name)


# --- Sonnen-Strahlen -------------------------------------------------
check('sonne: Frame im Bereich 0..11',
      all(0 <= scene.sun_ray_frame(t) <= 11 for t in (0, 1, 12, 100, 1234.5)))
check('sonne: volle Drehung nach SUN_RAY_PERIOD s',
      scene.sun_ray_frame(0) == scene.sun_ray_frame(scene.SUN_RAY_PERIOD))
check('sonne: Frame laeuft weiter (nicht statisch)',
      scene.sun_ray_frame(0) != scene.sun_ray_frame(scene.SUN_RAY_PERIOD / 4))

# --- Sterne ------------------------------------------------------------
# Phase/Dauer deterministisch und wie die Card (i*0.47 % 3.2 / 2.6+(i%4)*0.5)
check('stern: Phase wie Card-Formel',
      abs(scene.star_phase(5) - ((5 * 0.47) % 3.2)) < 1e-9)
check('stern: Dauer wie Card-Formel',
      scene.star_duration(5) == 2.6 + (5 % 4) * 0.5)
check('stern: Helligkeit im Bereich 0.15..0.95',
      all(0.14 <= scene.star_opacity(t / 7.0, i) <= 0.96
          for t in range(200) for i in range(18)))
check('stern: Frame im Bereich 0..3',
      all(0 <= scene.star_frame(t / 3.0, i) <= 3
          for t in range(300) for i in range(18)))
check('stern: funkelt (nicht statisch ueber Zeit)',
      len({scene.star_frame(t / 10.0, 0) for t in range(60)}) > 1)
check('stern: gleiche Phase -> gleiches Bild (kein Reset-Effekt)',
      scene.star_frame(10.0, 3) == scene.star_frame(10.0 + scene.star_duration(3), 3))

# --- Dash-Pfeile --------------------------------------------------------
check('pfeil: Frame im Bereich 0..3',
      all(0 <= scene.dash_frame(t / 5.0, o) <= 3
          for t in range(200) for o in (0.0, 0.25, 0.5)))
check('pfeil: volle Periode nach DASH_PERIOD s',
      scene.dash_frame(0) == scene.dash_frame(scene.DASH_PERIOD))
check('pfeil: Offset versetzt die Phase',
      scene.dash_frame(0, 0.5) != scene.dash_frame(0, 0.0))
check('pfeil: Offset 0.25 = halb Periodenversatz -> frame +2',
      scene.dash_frame(0, 0.5) == (scene.dash_frame(0, 0.0) + 2) % 4)

# --- Batterie-Puls ------------------------------------------------------
check('batt: Frame nur 0/1',
      all(scene.batt_pulse_frame(t / 8.0) in (0, 1) for t in range(200)))
check('batt: Takt wie Card (halbe Periode um)',
      scene.batt_pulse_frame(0) == 0 and scene.batt_pulse_frame(scene.BATT_PULSE_PERIOD / 2) == 1)
check('batt: pulsiert (beide Frames ueber Zeit)',
      {scene.batt_pulse_frame(t / 10.0) for t in range(40)} == {0, 1})

# --- Wolken ---------------------------------------------------------------
check('wolke: Startpositionen gleichmaessig verteilt',
      scene.cloud_start_x(0, 3) == [1 / 6, 3 / 6, 5 / 6])
check('wolke: driftet vorwaerts',
      scene.cloud_x(10.0, 0.0, 1.5) > scene.cloud_x(0.0, 0.0, 1.5))
check('wolke: wrappt innerhalb [0, span)',
      all(0 <= scene.cloud_x(t / 3.0, x0, 1.5) < 1.5
          for t in range(500) for x0 in (0.0, 0.3, 0.9)))
check('wolke: Wrap nach span/speed-Periode nahtlos',
      abs(scene.cloud_x((1.0 + 2 * scene.CLOUD_WRAP_PAD) / scene.CLOUD_SPEED + 0.001,
                        0.0, 1.0 + 2 * scene.CLOUD_WRAP_PAD)) < 0.01)

if FAILS:
    print('%d FEHLER' % len(FAILS))
    sys.exit(1)
print('ALLE TESTS OK')
