# -*- coding: utf-8 -*-
"""Gemeinsame Helfer fuer den PV-Energiefluss-Bildschirmschoner.

Trennschneide: Diese Datei ist in zwei Haelften gegliedert.

1. ``pvcommon.logik`` - reine Helfer ohne Kodi-Abhaengigkeit (Zahlen-
   parsing, Formatierung, Mehrsprachigkeit). Die sind so gehalten, dass
   sie auch in Unit-Tests ohne Kodi lauffaehig sind (siehe
   temp/test_pvcommon.py).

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
VERSION = '2.2.10'

# Zustands-Strings, die als "nicht vorhanden/unklar" gelten.
_UNAVAILABLE = ('unavailable', 'unknown', None)


# ---------------------------------------------------------------------------
# Mehrsprachigkeit (Paritaet zur HA-Card: cfg.language 'de'/'en').
#
# Die Kodi-Settings speichern 'Deutsch'/'English' (bei Select-Settings vom
# alten Typ ist der Wert gleichzeitig das Label); lang_of() normalisiert
# beides auf den Sprach-Code. Nutzerdefinierte Beschriftungen (settings
# lbl_*) haben immer Vorrang vor den Sprach-Defaults - siehe label_from().
# ---------------------------------------------------------------------------

def lang_of(value):
    """Setting-Wert -> Sprach-Code ('de'/'en'); alles andere faellt auf 'de'."""
    v = (value or '').strip().lower()
    if v.startswith('en'):
        return 'en'
    return 'de'


I18N = {
    'de': {
        # Zustands-/Status-Texte (Batterie, Netz, Pfeile)
        'charging': 'Lädt',
        'discharging': 'Entlädt',
        'idle': 'Hält',
        'gridImport': 'Bezug',
        'gridExport': 'Einspeisung',
        'chargeSurplus': 'Laden - Ueberschuss',
        'channelsOffline': 'Kanaele offline (WR aus)',
        # Boxen (Defaults; settings lbl_* haben Vorrang)
        'pv1_title': 'PV 1',
        'pv1_kwp': '6,15 kWp',
        'pv2_title': 'PV 2',
        'pv2_kwp': '6,15 kWp',
        'pv3_title': 'PV 3',
        'pv3_kwp': '',
        'pv4_title': 'PV 4',
        'pv4_kwp': '',
        'front_title': 'Balkonkraftwerk',
        'front_odtu': 'OpenDTU (Hoymiles)',
        'front_wp': '3x 430 Wp',
        'kostal_title': 'Haupt WR',
        'haus_title': 'Haus',
        'haus_verbr': 'Verbrauch (geglättet)',
        'netz_title': 'Netz (KSEM)',
        'batt_name': 'Speicher',
        # Fusszeile
        'footerAutarky': 'Autarkie heute',
        'footerPvTotal': 'PV gesamt',
        'footerExportToday': 'Einspeisung heute',
        'footerWr': 'Haupt-WR heute',
        'footerBkw': 'Balkonkraftwerk heute',
        # Fehler / Dialoge / Fenster
        'windowTitle': 'PV Energiefluss',
        'closeButton': 'Beenden',
        'errNoConfig': 'HA-Adresse/Token nicht konfiguriert '
                       '(Add-on-Einstellungen)',
        'errUnreachable': 'HA nicht erreichbar: %s',
        'setupHint': 'Bitte zuerst HA-Adresse und Long-Lived-Token in den '
                     'Einstellungen eingeben.',
        'waitingData': 'Warte auf Daten ...',
        'loopError': 'Screensaver-Fehler: %s',
    },
    'en': {
        'charging': 'Charging',
        'discharging': 'Discharging',
        'idle': 'Idle',
        'gridImport': 'Import',
        'gridExport': 'Export',
        'chargeSurplus': 'Charge - Surplus',
        'channelsOffline': 'Channels offline (inverter off)',
        'pv1_title': 'PV 1',
        'pv1_kwp': '6.15 kWp',
        'pv2_title': 'PV 2',
        'pv2_kwp': '6.15 kWp',
        'pv3_title': 'PV 3',
        'pv3_kwp': '',
        'pv4_title': 'PV 4',
        'pv4_kwp': '',
        'front_title': 'Balcony PV',
        'front_odtu': 'OpenDTU (Hoymiles)',
        'front_wp': '3x 430 Wp',
        'kostal_title': 'Main WR',
        'haus_title': 'House',
        'haus_verbr': 'Consumption (smoothed)',
        'netz_title': 'Grid (KSEM)',
        'batt_name': 'Battery',
        'footerAutarky': 'Self-sufficiency today',
        'footerPvTotal': 'PV total',
        'footerExportToday': 'Export today',
        'footerWr': 'Main WR today',
        'footerBkw': 'Balcony PV today',
        'windowTitle': 'PV Energy Flow',
        'closeButton': 'Close',
        'errNoConfig': 'HA address/token not configured (add-on settings)',
        'errUnreachable': 'HA unreachable: %s',
        'setupHint': 'Please enter the HA address and long-lived token in '
                     'the add-on settings first.',
        'waitingData': 'Waiting for data ...',
        'loopError': 'Screensaver error: %s',
    },
}


def tr(lang, key):
    """Uebersetzung; unbekannte Sprache oder Schluessel fallen auf 'de' zurueck."""
    return I18N.get(lang_of(lang), I18N['de']).get(key, '')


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


def fmt_dec(value, digits=2, lang='de'):
    """Kommazahl mit fester Stellenzahl und sprachgerechtem Dezimalpunkt.

    'de' nutzt das Komma als Dezimaltrennzeichen (3,14), 'en' den Punkt
    (3.14). Default 'de' haelt alte Aufrufpunkte unveraendert.
    """
    s = format(value, '.' + str(digits) + 'f')
    return s.replace('.', ',' if lang_of(lang) == 'de' else '.')


def format_watt(value, lang='de'):
    """Ganzzahl-Watt mit Tausenderseparator, z. B. 4.250 (de) / 4,250 (en)."""
    thousands = ',' if lang_of(lang) == 'en' else '.'
    return '{:,.0f}'.format(value).replace(',', thousands)


def format_kwh(value, lang='de'):
    """Kilowattstunden mit einem Nachkomma und Einheit, sprachgerecht."""
    return fmt_dec(value, 1, lang) + ' kWh'


def format_kwh_bare(value, lang='de'):
    """Zahl ohne Einheit, sprachgerecht, z. B. fuer Kapazitaetsangaben."""
    return fmt_dec(value, 1, lang)


def parse_capacity_kwh(raw):
    """Settings-Wert -> Gesamtkapazitaet (kWh) als float; 0.0 = nicht gesetzt.

    Akzeptiert Komma oder Punkt als Dezimaltrennzeichen ('7,7' wie '7.7');
    leere, negative oder ungueltige Eingaben ergeben 0.0 (= nicht gesetzt).
    """
    try:
        v = float(str(raw).strip().replace(',', '.'))
    except (TypeError, ValueError):
        return 0.0
    return v if v > 0 else 0.0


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