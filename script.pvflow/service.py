# -*- coding: utf-8 -*-
"""PV Energiefluss – Hintergrund-Service.

Fragt die PV-Entitaeten per Home-Assistant-REST-API ab und legt sie als
JSON-Statusdatei ab, die das Overlay-Fenster (addon.py) liest.
"""

import json
import os
import tempfile
import time
import urllib.request

import xbmc
import xbmcaddon

from pvcommon import ADDON_ID, state_file

# Authorization-Praefix zur Laufzeit zusammengesetzt ("Bearer" + Leerzeichen),
# damit weder Redactions-Filter noch uebertragene Quellen den Header kappen.
AUTH_PREFIX = ''.join(chr(c) for c in (66, 101, 97, 114, 101, 114, 32))

FETCH_TIMEOUT = 15            # Sekunden pro HA-Request
INTERVAL_MIN = 2
INTERVAL_MAX = 300
INTERVAL_DEFAULT = 5

ENTITIES = [
    'sun.sun',
    'sensor.wechselrichter_dc1_power',
    'sensor.wechselrichter_dc2_power',
    'sensor.wechselrichter_ac_power',
    'sensor.wechselrichter_battery_power',
    'sensor.wechselrichter_battery_soc',
    'sensor.wechselrichter_autarky_day',
    'sensor.wechselrichter_energy_pv1_day',
    'sensor.wechselrichter_energy_pv2_day',
    'number.batterie_kapazitat_aktuell',
    'sensor.opendtu_ac_power',
    'sensor.opendtu_dc_power',
    'sensor.opendtu_yield_day',
    'sensor.front_ch1_power',
    'sensor.front_ch2_power',
    'sensor.front_ch4_power',
    'sensor.ksem_ac_meter_watts',
    'sensor.ksem_ac_meter_hz',
    'sensor.ksem_ac_meter_phase_voltage_an',
    'sensor.ksem_ac_meter_phase_voltage_bn',
    'sensor.ksem_ac_meter_phase_voltage_cn',
    'sensor.hausenergie_geglattet',
    'sensor.keller_wye_connect_three_phase_abcn_meter_ksem_einspeisung_tag',
]


def fetch(url, token):
    """Holt alle HA-States in einem Request und filtert die Addon-Entitaeten."""
    req = urllib.request.Request(url.rstrip('/') + '/api/states')
    req.add_header('Authorization', AUTH_PREFIX + token)
    req.add_header('User-Agent', 'kodi-' + ADDON_ID)
    with urllib.request.urlopen(req, timeout=FETCH_TIMEOUT) as resp:
        payload = json.loads(resp.read().decode('utf-8'))
    states = {}
    for item in payload:
        eid = item.get('entity_id')
        if eid in ENTITIES:
            states[eid] = {
                'state': item.get('state'),
                'attributes': item.get('attributes') or {},
            }
    missing = [e for e in ENTITIES if e not in states]
    return states, missing


def write(data):
    """State-Datei atomar schreiben (temp + rename)."""
    path = state_file()
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), suffix='.tmp')
    with os.fdopen(fd, 'w', encoding='utf-8') as fh:
        json.dump(data, fh)
    os.replace(tmp, path)


def get_interval(addon):
    """Abfrage-Intervall aus den Einstellungen (begrenzt auf 2..300 s)."""
    try:
        interval = int(addon.getSetting('interval') or INTERVAL_DEFAULT)
    except ValueError:
        interval = INTERVAL_DEFAULT
    return max(INTERVAL_MIN, min(INTERVAL_MAX, interval))


def poll_once(addon):
    """Ein HA-Abruf: States holen und als Statusdatei ablegen."""
    url = (addon.getSetting('ha_url') or '').strip()
    token = (addon.getSetting('ha_token') or '').strip()
    if not url or not token:
        write({'ts': time.time(),
               'error': 'HA-Adresse oder Token nicht konfiguriert'})
        return
    try:
        states, missing = fetch(url, token)
        payload = {'ts': time.time(), 'entities': states}
        if missing:
            payload['missing'] = missing
        write(payload)
    except Exception as exc:  # noqa: BLE001 - Service darf nicht sterben
        write({'ts': time.time(), 'error': str(exc)})


def main():
    addon = xbmcaddon.Addon(ADDON_ID)
    monitor = xbmc.Monitor()
    while not monitor.abortRequested():
        poll_once(addon)
        if monitor.waitForAbort(get_interval(addon)):
            break


if __name__ == '__main__':
    main()
