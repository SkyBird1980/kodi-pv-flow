# -*- coding: utf-8 -*-
"""Sonnenlauf-Chart: gestrichelte graue Bogenlinie und aktuelle Sonne.

Die helpers in diesem Modul sind reine Zahlenlogik und damit ohne Kodi
testbar. Die vorhandene, animierte sun.png bleibt das sichtbare Sonne-
Symbol. Diese Datei rendert die graue Bahnuebersicht nicht neu und
verwendet deshalb auch keine Kodi-Control-Positionierung.

Koordinaten wie sun_position() in entrypoint.py:
- x: Ost=links, Sued=Mitte, West=rechts (Azimut 90/180/270)
- y: Elevation 0 (Horizont, unten) bis 90 (Zenit, oben)
"""
import math

W, H = 1920, 1080
Y_HORIZON = 0.10
Y_ZENIT = 0.015


def sun_xy(elev, azim):
    """Sonnenmittelpunkt in Pixeln.

    Nutzt dieselbe Azimut-Faltung und dieselbe Y-Formel wie
    sun_position() in entrypoint.py, multipliziert mit der Chartgroesse.
    """
    az = azim - 360.0 if azim > 300.0 else azim
    deg = az - 90.0
    fx = max(0.0, min(1.0, deg / 180.0))
    frac = max(0.0, min(1.0, elev / 90.0))
    fy = Y_HORIZON - frac * (Y_HORIZON - Y_ZENIT)
    return fx * W, fy * H


def arc_point(t):
    """Punkt der typischen Tagesbahn fuer t=0 (Ost) bis t=1 (West).

    Die Linie ist eine Uebersicht, keine exakte astronomical Ephemeride.
    Fuer konkrete, tageszeitabhaengige Positionen liefert entrypoint.py
    weiterhin sun_position() aus den HA-Werten zurueck.
    """
    t = max(0.0, min(1.0, float(t)))
    azim = 90.0 + t * 180.0
    elev = 45.0 * math.sin(math.pi * t)
    return sun_xy(elev, azim)