# -*- coding: utf-8 -*-
"""Tests fuer die logikfreien Helfer aus pvcommon.

Kodi-Abhaengigkeit wird ersetzt: ein minimaler xbmcvfs-Stub wird vor dem
Import registriert, sodass pvcommon ohne Kodi laeuft. Gestestet wird die
reine Format-/Parsing-Logik (Trennschneide-Regel: pvcommon.logik).
"""
import os
import sys
import types

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                    'screensaver.pvflow')
sys.path.insert(0, os.path.abspath(ROOT))

# xbmcvfs-Stub, damit der Import ohne Kodi klappt.
fake = types.ModuleType('xbmcvfs')
fake.translatePath = lambda p: p
sys.modules['xbmcvfs'] = fake

import pvcommon as pc  # noqa: E402

FAILURES = []


def check(name, got, want):
    if got != want:
        FAILURES.append('%s: got %r, want %r' % (name, got, want))


def test_num():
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


def test_is_ok():
    states = {
        'a': {'state': '1'},
        'b': {'state': 'unknown'},
        'c': {'state': 'unavailable'},
        'd': {},
        'e': {'state': None},
    }
    check('is_ok a', pc.is_ok(states, 'a'), True)
    check('is_ok b', pc.is_ok(states, 'b'), False)
    check('is_ok c', pc.is_ok(states, 'c'), False)
    check('is_ok d', pc.is_ok(states, 'd'), False)
    check('is_ok e', pc.is_ok(states, 'e'), False)
    check('is_ok fehlt', pc.is_ok(states, 'z'), False)


def test_format():
    check('watt klein', pc.format_watt(42), '42')
    check('watt tausender', pc.format_watt(4250), '4.250')
    check('watt million', pc.format_watt(1234567), '1.234.567')
    check('watt negativ', pc.format_watt(-99), '-99')
    check('kwh', pc.format_kwh(12.34), '12,3 kWh')
    check('kwh bare', pc.format_kwh_bare(7.77), '7,8')


def main():
    test_num()
    test_is_ok()
    test_format()
    if FAILURES:
        print('FEHLER:')
        for f in FAILURES:
            print(' -', f)
        sys.exit(1)
    print('ALLE TESTS OK')


if __name__ == '__main__':
    main()
