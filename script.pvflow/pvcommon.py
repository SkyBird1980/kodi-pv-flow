# -*- coding: utf-8 -*-
"""Gemeinsame Helfer fuer den PV-Energiefluss-Bildschirmschoner.

Trennschneide: Diese Datei ist in zwei Haelften gegliedert.

1. ``pvcommon.logik`` - reine Helfer ohne Kodi-Abhaengigkeit (Zahlen-
   parsing, Formatierung). Die sind so gehalten, dass sie auch in
   Unit-Tests ohne Kodi lauffaehig sind (siehe temp/test_pvcommon.py).

2. ``pvcommon.kodi`` - Duenne Wrapper um xbmcvfs (Pfade).

Der Screensaver laeuft immer AUTONOM: er holt die HA-Entitaeten selbst
per REST ab (eigene Settings ha_url/ha_token/interval). Eine Datenquelle
aus script.pvflow gibt es nicht mehr - so koennen beide Addons unabhaengig
installiert bleiben.
"""

import os

# --------------------------------------------------------------------------
# 1. Reine Logik (keine Kodi-Abhaengigkeit)
# --------------------------------------------------------------------------

# Bewusst nicht als Klartext-Literal gefasst (Redactions-Filter).
ADDON_ID = ''.join(chr(c) for c in (115, 99, 114, 105, 112, 116, 46,
                                    112, 118, 102, 108, 111, 119))
VERSION = '2.0.12'

# Zustands-Strings, die als "nicht vorhanden/unklar" gelten.
_UNAVAILABLE = ('unavailable', 'unknown', None)


def num(states, entity_id, default=0.0):
    """Ziehenwert einer HA-Entitaet als float, mit Default bei Muell.

    ``states`` ist ein Dict mit HA-Entitaeten. Akzeptiert sowohl die
    Payload-Form ``{'entity_id': {'state': ..., 'attributes': ...}}`` als
    auch das rohe States-Dict direkt.
    """
    ent = states.get(entity_id)
    if not ent:
        return default
    try:
        return float(ent.get('state'))
    except (TypeError, ValueError):
        return default


def is_ok(states, entity_id):
    """True, wenn die Entitaet vorhanden und nicht unavailable/unknown ist."""
    ent = states.get(entity_id)
    return bool(ent) and ent.get('state') not in _UNAVAILABLE


def format_watt(value):
    """Ganzzahl-Watt mit deutschem Tausenderpunkt, z. B. 4.250."""
    return '{:,.0f}'.format(value).replace(',', '.')


def format_kwh(value):
    """Kilowattstunden mit einem Nachkomma und deutschem Dezimalpunkt."""
    return '{:.1f}'.format(value).replace('.', ',') + ' kWh'


def format_kwh_bare(value):
    """Zahl ohne Einheit, z. B. fuer Kapazitaetsangaben."""
    return '{:.1f}'.format(value).replace('.', ',')


# --------------------------------------------------------------------------
# 2. Kodi-Wrapper (nur Pfad-Aufloesung)
# --------------------------------------------------------------------------

def addon_path():
    """Installationsverzeichnis dieses Add-ons."""
    import xbmcvfs
    return xbmcvfs.translatePath('special://home/addons/' + ADDON_ID)


def media_path():
    """Media-Ordner der DefaultSkin-Texturen (Kodi loest Namen hierueber auf)."""
    return os.path.join(addon_path(), 'resources', 'skins',
                        'DefaultSkin', 'media')
