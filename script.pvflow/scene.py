# -*- coding: utf-8 -*-
"""Animierte-Szene-Logik fuer screensaver.pvflow (rein, ohne Kodi).

Alle Animationen folgen denselben Regeln wie die HA-Card pv-flow-card:

* Ein globaler Animations-Zeitraum ``anim_t`` (Sekunden) laeuft als
  Instanz-Zustand weiter - Animationen werden bei Daten-Updates /
  Re-Renders NICHT zurueckgesetzt (Card-Lektion: CSS-Keyframes und
  zurueckgesetzte Zaehler waren der Bug, der alles statisch machte).
* Jeder animierte Element-Typ hat eine deterministische Phase pro
  Element (aus Index/Geometrie abgeleitet, nie Zufall), damit Elemente
  versetzt laufen und bei Neustart gleich aussehen.
* Die Frame-Auswahl (Flipbook-Textur, Stern-Helligkeit) ist eine
  reine Funktion von (anim_t, phase) - hier getestet, nicht im GUI-Code.

Frame-Inhalte (Texturen, siehe gen_assets2.js):
    sun_rays_00..11.png   12 Drehframes des Sonnen-Strahlenkranzes
    star_0..3.png         4 Helligkeitsstufen eines Sterns (Alpha)
    arrow_<dir>_<col>_<p>.png  gestrichelte Pfeile, 4 Dash-Phasen p=0..3
    batt_pulse_0/1.png    2 Pulsframes der Batterie (Alpha)
    cloud_0..2.png        drei Wolkenformen
"""

import math

ANIM_FPS = 10.0          # Animationsticks pro Sekunde (Render-Rhythmus)

SUN_RAY_FRAMES = 12      # Sonnen-Strahlen: 12 Drehframes
SUN_RAY_PERIOD = 24.0    # Sekunden pro voller Drehung (langsam, wie die Card)

STAR_FRAMES = 4          # Helligkeitsstufen pro Stern
STAR_BASE = 0.55         # Mindest-Opacity (wie die Card)
STAR_AMP = 0.40          # Amplitude (0.55 +/- 0.40 -> 0.15..0.95)

DASH_FRAMES = 4          # Dash-Phasen pro Pfeil
DASH_PERIOD = 1.2        # Sekunden pro volle Dash-Periode (fliessend)

BATT_PULSE_PERIOD = 1.6  # Sekunden pro Puls (wie Card pvc-pls: 1.6s)

CLOUD_SPEED = 0.012      # Bildschirmbreiten pro Sekunde (langsame Drift)
CLOUD_WRAP_PAD = 0.25    # Wrap-Puffer: Wolken starten/setzen ausserhalb


def sun_ray_frame(anim_t):
    """Flipbook-Frame (0..11) fuer den Sonnen-Strahlenkranz."""
    frac = (anim_t / SUN_RAY_PERIOD) % 1.0
    return int(frac * SUN_RAY_FRAMES) % SUN_RAY_FRAMES


def star_phase(i):
    """Deterministische Phase pro Stern - wie die Card: (i*0.47) % 3.2."""
    return (i * 0.47) % 3.2


def star_duration(i):
    """Deterministische Dauer pro Stern - wie die Card: 2.6 + (i%4)*0.5."""
    return 2.6 + (i % 4) * 0.5


def star_opacity(anim_t, i):
    """Stern-Helligkeit 0..1 - Sinus wie die Card (pvc-Star rAF-Formel)."""
    ph = star_phase(i)
    dur = star_duration(i)
    return STAR_BASE + STAR_AMP * math.sin(
        (anim_t + ph) * 2.0 * math.pi / dur)


def star_frame(anim_t, i):
    """Flipbook-Frame (0..3) aus der aktuellen Stern-Helligkeit."""
    op = star_opacity(anim_t, i)
    return max(0, min(STAR_FRAMES - 1,
                      int(op * STAR_FRAMES)))


def dash_frame(anim_t, phase_offset=0.0):
    """Dash-Flipbook-Frame (0..3) - phase_offset versetzt mehrere Pfeile.

    Der Generator schiebt das Dash-Muster mit steigendem Frame-Index zum
    Schwanz hin; die Frames laufen daher zeitinvertiert (3..0), damit der
    Fluss zur Pfeilspitze hin animiert wird.
    """
    frac = ((anim_t / DASH_PERIOD) + phase_offset) % 1.0
    return (DASH_FRAMES - 1 - int(frac * DASH_FRAMES)) % DASH_FRAMES


def batt_pulse_frame(anim_t):
    """Batterie-Puls: 0 oder 1 (Halbwellen-Takt wie Card pvc-pls)."""
    frac = (anim_t / BATT_PULSE_PERIOD) % 1.0
    return 0 if frac < 0.5 else 1


def cloud_x(anim_t, x0, span):
    """Wolken-X in Bildschirmbreiten (0..1): driftet rechts, wrappet links.

    x0: Startposition in Bildschirmbreiten; span: nutzbare Breite
    (i.d.R. 1.0 + 2*CLOUD_WRAP_PAD, damit das Ein-/Aussetzen ausserhalb
    des Bildes passiert). Rueckgabe wird auf [0, span) normalisiert; der
    Aufrufer rechnet daraus Pixel und zieht den Wrap-Puffer ab.
    """
    x = (x0 + anim_t * CLOUD_SPEED) % span
    return x


def cloud_start_x(i, count):
    """Startpositionen fuer count Wolken, gleichmaessig verteilt."""
    if count <= 0:
        return []
    return [(i + 0.5) / count for i in range(count)]
