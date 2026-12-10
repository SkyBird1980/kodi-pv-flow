# -*- coding: utf-8 -*-
"""PV Energiefluss - Overlay-Fenster fuer Kodi.

Zeigt den PV-Energiefluss (PV Ost/West, OpenDTU Front PV, Kostal WR, Haus,
Batterie, Netz) auf Basis der von service.py geschriebenen Statusdatei.
Werte und Schwellen entsprechen der Home-Assistant-Card "PV Energiefluss".

Aufbau:
    PVFlowDialog  Kodi-Overlay; ein Worker-Thread liest periodisch die
                  State-Datei und rendert die GUI direkt (1-s-Takt).
    pvcommon      Pfad-, Format- und Entitaets-Helfer (geteilt mit service.py).

Hinweise fuer Wartung:
    * Startzustand der Controls wird in onInit() per Code gesetzt, nie
      per <visible>-Tag im XML (XML-Bedingungen ueberschreiben setVisible).
    * Alle getControl()-Aufrufe sind fehlertolerant; ein fehlendes Control
      darf onInit() nicht abbrechen lassen.
    * Der Loop rendert JEDEN Tick (TICK), nicht nur bei Datei-Aenderung -
      sonst haengt jedes Blink-Verhalten am Daten-Intervall des Service.
"""

import json
import os
import threading
import time

import xbmc
import xbmcaddon
import xbmcgui

from pvcommon import (ADDON_ID, VERSION, addon_path, format_kwh,
                      format_kwh_bare, format_watt, is_ok, media_path,
                      num, state_file)

ACTIVATE_PREV = 10000          # ActivateWindow: vorheriges Fenster
TICK = 1.0                    # Sekunden pro Render-Durchlauf
ARROW_MIN_W = 15.0            # Pfeile erst ab dieser Leistung sichtbar
BATT_FLOW_W = 20.0            # Batterie-Ladefluss-Schwelle
GRID_FLOW_W = 15.0            # Netz-Fluss-Schwelle
SURPLUS_MIN_W = 30.0          # Ueberschuss-Pfeil-Schwelle

# --- Control-IDs (DefaultSkin/main.xml) ------------------------------
CID_BANNER_DAY = 300
CID_BANNER_NIGHT = 301
CID_ERR = 320
CID_CLOCK = 311
CID_PANEL_PV_OST = 400
CID_PANEL_PV_WEST = 410
CID_PANEL_FRONT = 420
CID_PANEL_FRONT_CHANNELS = 421
CID_PANEL_KOSTAL = 430
CID_PANEL_KOSTAL_DC = 431
CID_PANEL_HOUSE = 440
CID_BATT_SOC = 451
CID_BATT_POWER = 452
CID_BATT_CHG = 453
CID_BATT_DIS = 454
CID_BATT_IDLE = 455
CID_BATT_INFO = 456
CID_GRID_POWER = 460
CID_GRID_IMP = 461
CID_GRID_EXP = 462
CID_GRID_IDLE = 463
CID_GRID_INFO = 464
CID_FOOTER_SUMMARY = 470
CID_FOOTER_DAY = 471
CID_ARROW_PV_OST = 500
CID_ARROW_PV_WEST = 501
CID_ARROW_KOSTAL = 502
CID_ARROW_FRONT = 503
CID_ARROW_GRID_EXP_K = 504
CID_ARROW_GRID_EXP_F = 505
CID_ARROW_IMPORT = 506
CID_ARROW_SURPLUS = 507
CID_ARROW_CHG = 508
CID_ARROW_DIS = 509
CID_ARROW_EXP_LABEL_K = 510
CID_ARROW_EXP_LABEL_F = 511
CID_ARROW_SURPLUS_LABEL = 512
CID_BATT_FILL_BASE = 600      # Fill-Texture: 600 + 4*stufe + modus

BATT_FILL_MODES = ('chg', 'dis', 'idle')
BATT_LEVELS = 21              # 0..100 % in 5-%-Schritten

# Alle Controls, die anfaenglich ausgeblendet werden (Startzustand per Code).
INITIALLY_HIDDEN = (
    [CID_BANNER_NIGHT, CID_ERR]
    + list(range(453, 456))
    + list(range(461, 464))
    + list(range(500, 513))
    + [CID_BATT_FILL_BASE + 4 * lvl + mod
       for lvl in range(BATT_LEVELS) for mod in range(3)]
)


class PVFlowDialog(xbmcgui.WindowXMLDialog):
    """Overlay-Fenster mit Worker-Thread (lesen + rendern im 1-s-Takt)."""

    def __init__(self, *args, **kwargs):
        super(PVFlowDialog, self).__init__(*args, **kwargs)
        self._stop = threading.Event()
        self._media = media_path()
        self._tex_cache = {}
        self._batt_sel = None
        self._banner = None
        self._tick = 0
        self._thread = None
        self._monitor = None

    # -- Lifecycle ----------------------------------------------------

    def onInit(self):
        # Startzustand: Alle dynamisch einblendbaren Controls ausblenden.
        # (XML-Bedingungen mit <visible> ueberschreiben setVisible() in
        # Kodi teilweise, deshalb wird der Startzustand hier per Code
        # gesetzt; jedes getControl() ist einzeln abgesichert.)
        for cid in INITIALLY_HIDDEN:
            ctrl = self._ctrl(cid)
            if ctrl is not None:
                ctrl.setVisible(False)
        self._monitor = xbmc.Monitor()
        self._thread = threading.Thread(target=self._loop)
        self._thread.daemon = True
        self._thread.start()

    def onUnload(self):
        # Fenster-Threads muessen VOR dem Zurueckgeben beendet sein, sonst
        # blockt/kills Kodi den Prozess beim Beenden (Py_Finalize wuerde
        # auf GUI-Zugriffe eines zerstoerenden Fensters warten).
        xbmc.log('[pvflow] onUnload: starte shutdown', xbmc.LOGINFO)
        self.shutdown()

    def shutdown(self):
        """Worker-Thread stoppen und joinsichern beenden.

        Wird zusaetzlich zu onUnload() auch aus main() nach doModal()
        gerufen: wenn Kodi das Fenster ohne onUnload() schliesst (z. B.
        Sprung zurueck ins Programm-Listing), lief der Thread sonst
        endlos weiter und CPythonInvoker musste ihn nach ~5 s killen.
        """
        xbmc.log('[pvflow] shutdown: starte', xbmc.LOGINFO)
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=1.0)
            xbmc.log('[pvflow] shutdown: Thread beendet=%s'
                     % (not self._thread.is_alive()), xbmc.LOGINFO)

    # -- Control-Helfer -------------------------------------------------

    def _ctrl(self, cid):
        """getControl() fehlertolerant - None bei Fehler/fehlt."""
        try:
            return self.getControl(cid)
        except Exception:
            return None

    def _lbl(self, cid, text):
        ctrl = self._ctrl(cid)
        if ctrl is not None and ctrl.getLabel() != text:
            ctrl.setLabel(text)

    def _vis(self, cid, show):
        ctrl = self._ctrl(cid)
        if ctrl is not None and ctrl.isVisible() != bool(show):
            ctrl.setVisible(bool(show))

    def _tex(self, cid, name):
        ctrl = self._ctrl(cid)
        if ctrl is None:
            return
        path = os.path.join(self._media, name)
        if self._tex_cache.get(cid) != path:
            ctrl.setImage(path)
            self._tex_cache[cid] = path

    def _err(self, text):
        self._lbl(CID_ERR, text)
        self._vis(CID_ERR, True)

    # -- Update-Schleife --------------------------------------------------

    def _read_state(self):
        """Liest die State-Datei; gibt (mtime, dict) oder None zurueck."""
        path = state_file()
        if not os.path.exists(path):
            return None
        with open(path, 'r', encoding='utf-8') as fh:
            return (os.path.getmtime(path), json.load(fh))

    def _loop(self):
        data = None
        while not self._stop.is_set():
            # Kodi-Abort (Shutdown/Fensterzerstoerung) beachten, damit der
            # Thread nie laenger als ein Tick weiterlaeuft.
            if self._monitor is not None and self._monitor.abortRequested():
                break
            try:
                fresh = self._read_state()
                if fresh is not None:
                    data = fresh
                if data is not None:
                    self._render(data[1])
                else:
                    self._err('Warte auf erste Daten (Service startet)...')
            except Exception as exc:  # noqa: BLE001 - Loop darf nicht sterben
                self._err('Overlay-Fehler: %s' % exc)
            if self._stop.wait(TICK):
                break

    # -- Rendern --------------------------------------------------------

    def _render(self, data):
        if data.get('error'):
            self._err('Home Assistant nicht erreichbar: %s' % data['error'])
            return
        self._vis(CID_ERR, False)
        states = data.get('entities', {})
        self._tick += 1
        blink = (self._tick % 2) == 0

        m = self._metrics(states)
        self._render_banner(m['night'])
        self._render_panels(m)
        self._render_battery(m)
        self._render_grid(m)
        self._render_arrows(m, blink)
        self._render_footer(m)

    def _metrics(self, states):
        """Alle Anzeigewerte aus den HA-States berechnen."""
        dc_ost = num(states, 'sensor.wechselrichter_dc1_power')
        dc_west = num(states, 'sensor.wechselrichter_dc2_power')
        k_ac = num(states, 'sensor.wechselrichter_ac_power')
        front = num(states, 'sensor.opendtu_ac_power')
        batt_p = num(states, 'sensor.wechselrichter_battery_power')
        soc = max(0.0, min(100.0,
                           num(states, 'sensor.wechselrichter_battery_soc')))
        grid = num(states, 'sensor.ksem_ac_meter_watts')
        if xbmcaddon.Addon(ADDON_ID).getSetting('grid_invert') == 'true':
            grid = -grid
        grid_exporting = grid < -GRID_FLOW_W
        grid_importing = grid > GRID_FLOW_W
        charging = batt_p < -BATT_FLOW_W
        discharging = batt_p > BATT_FLOW_W

        # Himmel: Tag/Nacht nach Sonnenstand (Fallback: Tageszeit).
        sun = states.get('sun.sun') or {}
        elev = (sun.get('attributes') or {}).get('elevation')
        if isinstance(elev, (int, float)):
            night = elev <= 0
        else:
            hour = time.localtime().tm_hour
            night = hour >= 21 or hour < 7

        # Ueberschuss-Aufteilung bei Netzeinspeisung (Kostal vs. Front).
        k_ex = f_ex = 0.0
        if grid_exporting:
            ex = -grid
            total = max(1.0, k_ac + front)
            k_ex = ex * k_ac / total
            f_ex = ex - k_ex

        return {
            'night': night,
            'dc_ost': dc_ost,
            'dc_west': dc_west,
            'k_ac': k_ac,
            'front': front,
            'od_online': (is_ok(states, 'sensor.opendtu_ac_power')
                          or is_ok(states, 'sensor.front_ch1_power')),
            'ch1': num(states, 'sensor.front_ch1_power'),
            'ch2': num(states, 'sensor.front_ch2_power'),
            'ch4': num(states, 'sensor.front_ch4_power'),
            'batt_p': batt_p,
            'soc': soc,
            'kwh': num(states, 'number.batterie_kapazitat_aktuell'),
            'charging': charging,
            'discharging': discharging,
            'grid': grid,
            'grid_importing': grid_importing,
            'grid_exporting': grid_exporting,
            'k_ex': k_ex,
            'f_ex': f_ex,
            'hz': num(states, 'sensor.ksem_ac_meter_hz'),
            'v_a': num(states, 'sensor.ksem_ac_meter_phase_voltage_an'),
            'v_b': num(states, 'sensor.ksem_ac_meter_phase_voltage_bn'),
            'v_c': num(states, 'sensor.ksem_ac_meter_phase_voltage_cn'),
            'house': num(states, 'sensor.hausenergie_geglattet'),
            'autarky': num(states, 'sensor.wechselrichter_autarky_day'),
            'pv_dc': (dc_ost + dc_west
                      + num(states, 'sensor.opendtu_dc_power')),
            'k_day': (num(states, 'sensor.wechselrichter_energy_pv1_day')
                      + num(states, 'sensor.wechselrichter_energy_pv2_day')),
            'f_day': num(states, 'sensor.opendtu_yield_day'),
            'exp_day': num(states, 'sensor.keller_wye_connect_three_phase_'
                                   'abcn_meter_ksem_einspeisung_tag') / 1000.0,
            'surplus': ((max(0.0, front - num(states,
                                              'sensor.hausenergie_geglattet'))
                         > SURPLUS_MIN_W)
                        and charging
                        and k_ac < 0),
        }

    def _render_banner(self, night):
        if self._banner != night:
            self._banner = night
            self._vis(CID_BANNER_DAY, not night)
            self._vis(CID_BANNER_NIGHT, night)

    def _render_panels(self, m):
        self._lbl(CID_PANEL_PV_OST, format_watt(m['dc_ost']) + ' W')
        self._lbl(CID_PANEL_PV_WEST, format_watt(m['dc_west']) + ' W')
        self._lbl(CID_PANEL_FRONT, format_watt(m['front']) + ' W AC')
        if m['od_online']:
            self._lbl(CID_PANEL_FRONT_CHANNELS, 'CH1 %s · CH2 %s · CH4 %s' % (
                format_watt(m['ch1']), format_watt(m['ch2']),
                format_watt(m['ch4'])))
        else:
            self._lbl(CID_PANEL_FRONT_CHANNELS, 'Kanäle offline (WR aus)')
        self._lbl(CID_PANEL_KOSTAL, format_watt(m['k_ac']) + ' W AC')
        self._lbl(CID_PANEL_KOSTAL_DC,
                  'DC ' + format_watt(m['dc_ost'] + m['dc_west']) + ' W')
        self._lbl(CID_PANEL_HOUSE, format_watt(m['house']) + ' W')

    def _render_battery(self, m):
        # Fuellstand als Texture: 600 + 4*stufe + modus (chg/dis/idle).
        mode = 0 if m['charging'] else (1 if m['discharging'] else 2)
        level = max(0, min(BATT_LEVELS - 1,
                           int(round(m['soc'] / 5.0))))
        sel = (mode, level)
        if sel != self._batt_sel:
            self._batt_sel = sel
            for mod in range(3):
                for lvl in range(BATT_LEVELS):
                    cid = CID_BATT_FILL_BASE + 4 * lvl + mod
                    active = (mod == mode and lvl == level)
                    self._vis(cid, active)
                    if active:
                        prefix = BATT_FILL_MODES[mod]
                        self._tex(cid, 'batt_fill_%s_%03d.png'
                                  % (prefix, lvl * 5))
        self._lbl(CID_BATT_SOC, '%d %%' % int(round(m['soc'])))
        sign = '+' if m['charging'] else ('−' if m['discharging'] else '')
        self._lbl(CID_BATT_POWER,
                  sign + format_watt(abs(m['batt_p'])) + ' W')
        self._vis(CID_BATT_CHG, m['charging'])
        self._vis(CID_BATT_DIS, m['discharging'])
        self._vis(CID_BATT_IDLE,
                  not m['charging'] and not m['discharging'])
        self._lbl(CID_BATT_INFO, 'HVS · '
                  + format_kwh_bare(m['kwh']) + ' kWh / 7,7 kWh')

    def _render_grid(self, m):
        self._lbl(CID_GRID_POWER, format_watt(abs(m['grid'])) + ' W')
        self._vis(CID_GRID_IMP, m['grid_importing'])
        self._vis(CID_GRID_EXP, m['grid_exporting'])
        self._vis(CID_GRID_IDLE,
                  not m['grid_importing'] and not m['grid_exporting'])
        self._lbl(CID_GRID_INFO, 'L1 %d · L2 %d · L3 %d V · %s Hz' % (
            int(round(m['v_a'])), int(round(m['v_b'])),
            int(round(m['v_c'])),
            '{:.2f}'.format(m['hz']).replace('.', ',')))

    def _render_arrows(self, m, blink):
        # Pfeile: erst ab ARROW_MIN_W sichtbar, aktive blinken im 1-s-Takt.
        self._vis(CID_ARROW_PV_OST, m['dc_ost'] >= ARROW_MIN_W and blink)
        self._vis(CID_ARROW_PV_WEST, m['dc_west'] >= ARROW_MIN_W and blink)
        self._vis(CID_ARROW_KOSTAL, m['k_ac'] >= ARROW_MIN_W and blink)
        self._vis(CID_ARROW_FRONT, m['front'] >= ARROW_MIN_W and blink)
        self._vis(CID_ARROW_IMPORT, m['grid_importing'])
        self._vis(CID_ARROW_GRID_EXP_K,
                  m['grid_exporting'] and m['k_ex'] > 5 and blink)
        self._vis(CID_ARROW_GRID_EXP_F,
                  m['grid_exporting'] and m['f_ex'] > 5 and blink)
        self._vis(CID_ARROW_EXP_LABEL_K, m['grid_exporting'] and m['k_ex'] > 5)
        self._vis(CID_ARROW_EXP_LABEL_F,
                  m['grid_exporting'] and m['f_ex'] > 5)
        self._vis(CID_ARROW_SURPLUS, m['surplus'] and blink)
        self._vis(CID_ARROW_SURPLUS_LABEL, m['surplus'])
        self._vis(CID_ARROW_CHG, m['charging'])
        self._vis(CID_ARROW_DIS, m['discharging'])

    def _render_footer(self, m):
        self._lbl(CID_FOOTER_SUMMARY,
                  'Autarkie heute %d %%   ·   PV gesamt %s W   ·   '
                  'Einspeisung heute %s' % (
                      int(round(m['autarky'])), format_watt(m['pv_dc']),
                      format_kwh(m['exp_day'])))
        self._lbl(CID_FOOTER_DAY, 'Kostal heute %s   ·   OpenDTU heute %s'
                  % (format_kwh(m['k_day']), format_kwh(m['f_day'])))
        self._lbl(CID_CLOCK, time.strftime('%H:%M'))


def main():
    addon = xbmcaddon.Addon(ADDON_ID)
    url = (addon.getSetting('ha_url') or '').strip()
    token = (addon.getSetting('ha_token') or '').strip()
    if not url or not token:
        addon.openSettings()
        url = (addon.getSetting('ha_url') or '').strip()
        token = (addon.getSetting('ha_token') or '').strip()
        if not url or not token:
            xbmcgui.Dialog().ok(
                'PV Energiefluss',
                'Bitte zuerst HA-Adresse und Long-Lived Token in den '
                'Einstellungen eingeben.')
            return
    media_dir = media_path()
    xbmc.log('[pvflow] start v%s | media=%s | exists=%s'
             % (VERSION, media_dir, os.path.isdir(media_dir)),
             xbmc.LOGINFO)
    try:
        n = len([f for f in os.listdir(media_dir)
                 if f.lower().endswith('.png')])
        xbmc.log('[pvflow] %d PNGs im media-Ordner' % n, xbmc.LOGINFO)
    except OSError as exc:
        xbmc.log('[pvflow] media-Ordner Fehler: %s' % exc, xbmc.LOGERROR)
    dlg = PVFlowDialog('main.xml', addon_path(), 'DefaultSkin')
    dlg.doModal()
    # Zusaetzliche Sicherheit: falls Kodi das Fenster geschlossen hat,
    # ohne onUnload() aufzurufen, hier den Worker-Thread beenden - sonst
    # wartet CPythonInvoker bis zum Kill ('script didn't stop in 5s').
    dlg.shutdown()
    del dlg
    # Zurueck zum Ursprungsfenster: DoModal()+del dlg laesst Kodi sonst
    # im Programm-Listing landen. Das vorherige Fenster (von wo aus das
    # Addon gestartet wurde) wird per ActivateWindow(10000) geoeffnet.
    # Wichtig: kurz warten, bis Kodi das Modal-Fenster abgeschlossen hat,
    # sonst "Activate of window '10000' refused because there are active
    # modal dialogs" -> Fehler-Sound.
    time.sleep(0.3)
    try:
        xbmc.executebuiltin('ActivateWindow(%d)' % ACTIVATE_PREV)
    except Exception:
        xbmc.log('[pvflow] ActivateWindow fehlgeschlagen', xbmc.LOGERROR)


if __name__ == '__main__':
    main()
