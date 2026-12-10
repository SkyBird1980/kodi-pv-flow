# -*- coding: utf-8 -*-
"""Sonnenlauf-Chart: die graue Tagesbahn als sun_chart.png.

Die Bahn wird NICHT mehr statisch gemalt, sondern beim Start aus dem
echten Sonnenstand fuer HEUTE berechnet (Datum + Breitengrad/
Laengengrad). Sonne und Bahn nutzen dieselbe Koordinatenabbildung
(sun_xy) und dieselbe Physik (elev_azim): die Sonne liegt damit
taelang exact auf der gezeichneten Bahn.

Die Sonne selbst ist weiterhin ein separates Image-Control (313),
das entrypoint.py in Pixeln positioniert.
"""
import math
import os
import struct
import time
import zlib

W, H = 1920, 1080

# Y-Formel wie SUN_Y_HORIZON/SUN_Y_ZENIT in entrypoint.py (0..1).
Y_HORIZON = 0.10
Y_ZENIT = 0.015

# Bogen: gestrichelt, schwarz, duenn.
ARC_COLOR = (0, 0, 0)
ARC_ALPHA = 255     # voll undurchsichtig (1px-Strich wirkt sonst grau)
ARC_DASH = 16      # Pixel Segment
ARC_GAP = 10       # Pixel Luecke
ARC_THICK = 1      # Strichstaerke (einfacher Pixelstrich)

_base = None


def sun_xy(elev, azim):
    """Sonnenmittelpunkt in Pixeln fuer einen Sonnenstand.

    Nutzt dieselbe Azimut-Faltung und dieselbe Y-Formel wie
    sun_position() in entrypoint.py.
    """
    az = azim - 360.0 if azim > 300.0 else azim
    deg = az - 90.0
    fx = max(0.0, min(1.0, deg / 180.0))
    frac = max(0.0, min(1.0, elev / 90.0))
    fy = Y_HORIZON - frac * (Y_HORIZON - Y_ZENIT)
    return fx * W, fy * H


def declination(day_of_year):
    """Sonendeklination in Grad (grobe Formel, +-0.3 Grad)."""
    return 23.44 * math.sin(math.radians(360.0 * (284 + day_of_year) / 365.0))


def elev_azim(lat, lon, day_of_year, hour):
    """Echter Sonnenstand (elev, azim) fuer lokalen Uhrzeit-Wert.

    hour ist Dezimalstunden (z. B. 12.5 = 12:30). Die Laengengrad-
    Korrektur der wahren Ortszeit wird absichtlich weggelassen: die
    Bahn soll zur angezeigten Uhrzeit passen, nicht zur wahren
    Ortszeit. Azimut: 0=Nord, 90=Ost, 180=Sued, 270=West (HA-
    Konvention).
    """
    d = math.radians(declination(day_of_year))
    la = math.radians(lat)
    ha = math.radians(15.0 * (hour - 12.0))  # Stundenwinkel
    sin_e = (math.sin(la) * math.sin(d)
             + math.cos(la) * math.cos(d) * math.cos(ha))
    sin_e = max(-1.0, min(1.0, sin_e))
    elev = math.degrees(math.asin(sin_e))
    # Azimut ab Sued (positiv westwaerts) -> ab Nord im Uhrzeigersinn.
    az_s = math.atan2(math.sin(ha),
                      math.cos(ha) * math.sin(la) - math.tan(d) * math.cos(la))
    azim = (180.0 + math.degrees(az_s)) % 360.0
    return elev, azim


def todays_path(lat, lon, day_of_year=None, step_min=5):
    """Punkte [(elev, azim), ...] der heutige Bahn ueber Tag, nur elev>0."""
    if day_of_year is None:
        day_of_year = time.localtime().tm_yday
    pts = []
    minutes = 0
    while minutes < 24 * 60:
        elev, azim = elev_azim(lat, lon, day_of_year, minutes / 60.0)
        if elev > 0.0:
            pts.append((elev, azim))
        minutes += step_min
    return pts


def _put(px, py, color, alpha):
    if 0 <= px < W and 0 <= py < H:
        _base[py][px] = (color[0], color[1], color[2], alpha)


def _blend(px, py, color, alpha):
    if 0 <= px < W and 0 <= py < H:
        old = _base[py][px]
        oa = old[3] / 255.0
        na = (alpha / 255.0) + oa * (1.0 - alpha / 255.0)
        if na > 0:
            nr = (color[0] * alpha / 255.0 + old[0] * oa * (1.0 - alpha / 255.0)) / na
            ng = (color[1] * alpha / 255.0 + old[1] * oa * (1.0 - alpha / 255.0)) / na
            nb = (color[2] * alpha / 255.0 + old[2] * oa * (1.0 - alpha / 255.0)) / na
            _base[py][px] = (int(nr), int(ng), int(nb), int(na * 255))


def _draw_arc(points):
    """Gestrichelte Linie durch die Bahn-Punkte (Pixelkoordinaten)."""
    phase = 0
    for i in range(len(points) - 1):
        x0, y0 = sun_xy(*points[i])
        x1, y1 = sun_xy(*points[i + 1])
        dx, dy = x1 - x0, y1 - y0
        seglen = math.hypot(dx, dy)
        if seglen < 1e-6:
            continue
        steps = max(1, int(seglen))
        for s in range(steps):
            sx = x0 + dx * s / steps
            sy = y0 + dy * s / steps
            if phase < ARC_DASH:
                for ox in range(-ARC_THICK // 2, ARC_THICK // 2 + 1):
                    for oy in range(-ARC_THICK // 2, ARC_THICK // 2 + 1):
                        _blend(int(sx) + ox, int(sy) + oy, ARC_COLOR, ARC_ALPHA)
            phase += 1
            if phase >= ARC_DASH + ARC_GAP:
                phase = 0


def _encode_png():
    ihdr = struct.pack('>IIBBBBB', W, H, 8, 6, 0, 0, 0)
    idat = bytearray()
    for row in _base:
        idat.append(0)
        for r, g, b, a in row:
            idat.extend((r, g, b, a))
    idat = zlib.compress(bytes(idat), 6)

    def chunk(tag, data):
        c = tag + data
        return (struct.pack('>I', len(data)) + c
                + struct.pack('>I', zlib.crc32(c) & 0xffffffff))

    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr)
            + chunk(b'IDAT', idat) + chunk(b'IEND', b''))


def _write_png(path, data):
    """Atomar schreiben (tmp + replace), damit Kodi die Datei halten kann."""
    tmp = path + '.tmp'
    for _ in range(3):
        try:
            with open(tmp, 'wb') as fh:
                fh.write(data)
            os.replace(tmp, path)
            return True
        except OSError:
            time.sleep(0.2)
    return False


def build_chart(path, lat, lon, day_of_year=None):
    """Berechnet die heutige Bahn und schreibt sun_chart.png.

    Liefert True bei Erfolg. Gibt False zurueck, wenn keine Bahnpunkte
    berechnet wurden (Polare) oder der Pfad nicht geschrieben werden
    konnte.
    """
    global _base
    pts = todays_path(lat, lon, day_of_year)
    if len(pts) < 2:
        return False
    _base = [[(0, 0, 0, 0)] * W for _ in range(H)]
    _draw_arc(pts)
    return _write_png(path, _encode_png())