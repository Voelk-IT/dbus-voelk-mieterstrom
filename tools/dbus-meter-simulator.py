#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Simulierter Energiezaehler auf dem D-Bus des GX-Geraets - zum Ausprobieren
der Zaehlerart "Victron-Energiezaehler", ohne dass ein echter Zaehler
angeschlossen ist. Er sieht fuer das GX-Geraet aus wie eine AC-Last.

    python3 tools/dbus-meter-simulator.py [--watt 600] [--instance 77] [--name "Wohnung Test"]

Beenden mit Strg+C; der Zaehler verschwindet dann wieder vom GX-Geraet.
"""
import argparse
import math
import sys
import time

sys.path.insert(1, '/opt/victronenergy/dbus-systemcalc-py/ext/velib_python')
import dbus  # noqa: E402
from dbus.mainloop.glib import DBusGMainLoop  # noqa: E402
from gi.repository import GLib  # noqa: E402
from vedbus import VeDbusService  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('--watt', type=float, default=600.0)
ap.add_argument('--instance', type=int, default=77)
ap.add_argument('--name', default='Wohnung Test (simuliert)')
ap.add_argument('--start-kwh', type=float, default=1000.0)
args = ap.parse_args()

DBusGMainLoop(set_as_default=True)
name = 'com.victronenergy.acload.simuliert_%d' % args.instance
try:
    svc = VeDbusService(name, register=False)
    late = True
except TypeError:
    svc = VeDbusService(name)
    late = False
svc.add_path('/Mgmt/ProcessName', __file__)
svc.add_path('/Mgmt/ProcessVersion', '1.0')
svc.add_path('/Mgmt/Connection', 'Simulation')
svc.add_path('/DeviceInstance', args.instance)
svc.add_path('/ProductId', 0xA1B1)
svc.add_path('/ProductName', 'Energy Meter VM-3P75CT (simuliert)')
svc.add_path('/CustomName', args.name)
svc.add_path('/Serial', 'SIM%06d' % args.instance)
svc.add_path('/FirmwareVersion', '1.0')
svc.add_path('/Connected', 1)
svc.add_path('/Role', 'acload')
svc.add_path('/Ac/Power', 0.0)
svc.add_path('/Ac/Energy/Forward', args.start_kwh)
svc.add_path('/Ac/Energy/Reverse', 0.0)
for n in (1, 2, 3):
    svc.add_path('/Ac/L%d/Power' % n, 0.0)
    svc.add_path('/Ac/L%d/Voltage' % n, 230.0)
    svc.add_path('/Ac/L%d/Current' % n, 0.0)
    svc.add_path('/Ac/L%d/Energy/Forward' % n, args.start_kwh / 3)
    svc.add_path('/Ac/L%d/Energy/Reverse' % n, 0.0)
if late:
    svc.register()

last = [time.monotonic()]


def tick():
    now = time.monotonic()
    dt, last[0] = now - last[0], now
    total = args.watt * (1 + 0.15 * math.sin(now / 20.0))
    svc['/Ac/Power'] = round(total, 1)
    svc['/Ac/Energy/Forward'] = svc['/Ac/Energy/Forward'] + total * dt / 3600000.0
    for n, share in ((1, 0.5), (2, 0.3), (3, 0.2)):
        p = total * share
        svc['/Ac/L%d/Power' % n] = round(p, 1)
        svc['/Ac/L%d/Current' % n] = round(p / 230.0, 2)
        svc['/Ac/L%d/Energy/Forward' % n] = svc['/Ac/L%d/Energy/Forward' % n] + p * dt / 3600000.0
    return True


GLib.timeout_add(1000, tick)
print('Simulierter Zaehler %s, etwa %.0f W' % (name, args.watt))
GLib.MainLoop().run()
