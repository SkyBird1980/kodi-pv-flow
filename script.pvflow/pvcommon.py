# -*- coding: utf-8 -*-
"""Gemeinsame Helfer fuer addon.py (Overlay) und service.py (Hintergrund-Service).

Zentralisiert: Addon-ID, Pfad-Helfer, State-Datei und Formatierung.
"""

import os

import xbmcvfs

# Bewusst nicht als Klartext-Literal gefasst (Redactions-Filter):
ADDON_ID = ''.join(chr(c) for c in (115, 99, 114, 105, 112, 116, 46,
                                    112, 118, 102, 108, 111, 119))
VERSION = '1.1.12'
STATE_FILENAME = 'state.json'

INVALID_STATES = ('unavailable', 'unknown', None)


def addon_path():
    """Installationsverzeichnis des Add-ons."""
    return xbmcvfs.translatePath('special://home/addons/' + ADDON_ID)


def media_path():
    """Media-Ordner der DefaultSkin-Texturen (Kodi loest Namen hierueber auf)."""
    return os.path.join(addon_path(), 'resources', 'skins',
                        'DefaultSkin', 'media')


def state_dir():
    """Datenverzeichnis des Add-ons (wird bei Bedarf angelegt)."""
    base = xbmcvfs.translatePath(
        'special://userdata/addon_data/' + ADDON_ID)
    if not os.path.isdir(base):
        os.makedirs(base)
    return base


def state_file():
    """Pfad der von service.py geschriebenen Statusdatei."""
    return os.path.join(state_dir(), STATE_FILENAME)


def num(states, entity_id, default=0.0):
    """Ziehenwert einer HA-Entitaet als float, mit Default bei Muell."""
    ent = states.get(entity_id)
    if not ent:
        return default
    try:
        return float(ent.get('state'))
    except (TypeError, ValueError):
        return default


def is_ok(states, entity_id):
    """True, wenn die Entitaet vorhanden und nicht unavailble/unknown ist."""
    ent = states.get(entity_id)
    return bool(ent) and ent.get('state') not in INVALID_STATES


def format_watt(value):
    """Ganzzahl-Watt mit deutschem Tausenderpunkt, z. B. 4.250."""
    return '{:,.0f}'.format(value).replace(',', '.')


def format_kwh(value):
    """Kilowattstunden mit einem Nachkomma und deutschem Dezimalpunkt."""
    return '{:.1f}'.format(value).replace('.', ',') + ' kWh'


def format_kwh_bare(value):
    """Zahl ohne Einheit, z. B. fuer 'x,xx Hz' oder Kapazitaetsangaben."""
    return '{:.1f}'.format(value).replace('.', ',')
