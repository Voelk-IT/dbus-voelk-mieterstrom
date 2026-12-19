#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Simulierter Shelly Pro 3EM zum Testen, wenn kein zweiter Zaehler da ist.

Antwortet wie ein Shelly der 2. Generation (/shelly, /rpc/EM.GetStatus,
/rpc/EMData.GetStatus) und spielt den Verbrauch einer Wohnung nach: Grundlast,
Kuehlschrank im Takt und ab und zu ein groesserer Verbraucher. Der Zaehlerstand
laeuft wie bei einem echten Zaehler hoch und uebersteht einen Neustart.

    python3 shelly-simulator.py                 Port 8930, nur vom Geraet selbst erreichbar
    python3 shelly-simulator.py --port 8931 --name Wohnung2
    python3 shelly-simulator.py --bind 0.0.0.0  auch aus dem Netzwerk erreichbar

Im Plugin als Shelly mit der Adresse 127.0.0.1:8930 eintragen.

Von Hand steuern (z. B. "Waschmaschine an"):
    wget -qO- "http://127.0.0.1:8930/sim?power=2000"    feste Leistung in Watt
    wget -qO- "http://127.0.0.1:8930/sim?power=auto"    wieder automatisch
    wget -qO- "http://127.0.0.1:8930/sim"               aktueller Stand

NUR ZUM TESTEN. Die Werte sind erfunden und duerfen nicht abgerechnet werden.
"""
import argparse
import json
import math
import os
import random
import signal
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

BASE_W = 110.0                      # Grundlast (Router, Standby)
FRIDGE = (85.0, 18 * 60, 42 * 60)   # Leistung, Sekunden an, Sekunden aus
APPLIANCES = (                      # Name, Leistung, Dauer in Minuten, Starts je Tag
    ('Wasserkocher', 2000.0, 3, 4),
    ('Herd', 1600.0, 25, 1.5),
    ('Waschmaschine', 900.0, 70, 0.5),
    ('Staubsauger', 700.0, 12, 0.4),
    ('Licht und Unterhaltung', 180.0, 180, 1.2),
)


class Simulator:
    def __init__(self, state_file, seed):
        self.state_file = state_file
        self.lock = threading.Lock()
        self.rng = random.Random(seed)
        self.manual = None              # feste Leistung in W oder None
        self.running = {}               # Name -> Endzeit
        self.energy_wh = 0.0            # Zaehlerstand
        self.power = BASE_W
        self.last = time.time()
        try:
            with open(state_file) as f:
                self.energy_wh = float(json.load(f).get('energy_wh', 0.0))
        except (OSError, ValueError):
            pass

    def step(self):
        """Leistung neu bestimmen und Energie seit dem letzten Aufruf aufaddieren."""
        with self.lock:
            now = time.time()
            dt = max(0.0, min(now - self.last, 3600.0))   # ein Uhrensprung zaehlt nicht
            self.energy_wh += self.power * dt / 3600.0
            self.last = now
            if self.manual is not None:
                self.power = self.manual
                return
            on, off = FRIDGE[1], FRIDGE[2]
            p = BASE_W + (FRIDGE[0] if now % (on + off) < on else 0.0)
            hour = time.localtime(now).tm_hour
            awake = 6 <= hour < 23
            for name, watts, minutes, per_day in APPLIANCES:
                if self.running.get(name, 0) > now:
                    p += watts
                elif awake and dt > 0 and self.rng.random() < per_day * dt / (17 * 3600.0):
                    self.running[name] = now + minutes * 60
                    p += watts
            self.power = round(p + 8.0 * math.sin(now / 37.0), 1)   # leichtes Schwanken

    def save(self):
        with self.lock:
            data = {'energy_wh': round(self.energy_wh, 3), 'saved': int(time.time())}
        tmp = self.state_file + '.tmp'
        try:
            with open(tmp, 'w') as f:
                json.dump(data, f)
            os.replace(tmp, self.state_file)
        except OSError as e:
            sys.stderr.write('Zaehlerstand nicht gespeichert: %s\n' % e)


def handler(sim, name):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _json(self, obj, code=200):
            body = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            url = urlparse(self.path)
            sim.step()
            p = sim.power
            if url.path == '/shelly':
                self._json({'name': name, 'id': 'shellypro3em-simulator', 'mac': '02000053494D', 'model': 'SPEM-003CEBEU',
                            'gen': 2, 'app': 'Pro3EM', 'ver': 'simulator', 'auth_en': False, 'profile': 'triphase'})
            elif url.path == '/rpc/Shelly.GetStatus':
                self._json({'em:0': {'id': 0}, 'emdata:0': {'id': 0}})
            elif url.path == '/rpc/EM.GetStatus':
                # die ganze Wohnung haengt an Phase A
                self._json({'id': 0,
                            'a_current': round(p / 230.0, 3), 'a_voltage': 230.0, 'a_act_power': p,
                            'a_aprt_power': p, 'a_pf': 1.0, 'a_freq': 50.0,
                            'b_current': 0.0, 'b_voltage': 230.0, 'b_act_power': 0.0, 'b_aprt_power': 0.0, 'b_pf': 1.0, 'b_freq': 50.0,
                            'c_current': 0.0, 'c_voltage': 230.0, 'c_act_power': 0.0, 'c_aprt_power': 0.0, 'c_pf': 1.0, 'c_freq': 50.0,
                            'total_current': round(p / 230.0, 3), 'total_act_power': p, 'total_aprt_power': p})
            elif url.path == '/rpc/EMData.GetStatus':
                e = round(sim.energy_wh, 2)
                self._json({'id': 0,
                            'a_total_act_energy': e, 'a_total_act_ret_energy': 0.0,
                            'b_total_act_energy': 0.0, 'b_total_act_ret_energy': 0.0,
                            'c_total_act_energy': 0.0, 'c_total_act_ret_energy': 0.0,
                            'total_act': e, 'total_act_ret': 0.0})
            elif url.path == '/sim':
                want = parse_qs(url.query).get('power', [None])[0]
                if want is not None:
                    if want == 'auto':
                        sim.manual = None
                    else:
                        try:
                            sim.manual = max(0.0, min(float(want), 11000.0))
                        except ValueError:
                            return self._json({'error': 'power=<Watt> oder power=auto'}, 400)
                    sim.step()
                self._json({'power_w': sim.power, 'mode': 'auto' if sim.manual is None else 'manual',
                            'energy_kwh': round(sim.energy_wh / 1000.0, 3),
                            'running': sorted(n for n, t in sim.running.items() if t > time.time())})
            else:
                self._json({'error': 'not found'}, 404)
    return H


def main():
    ap = argparse.ArgumentParser(description='Simulierter Shelly Pro 3EM (nur zum Testen)')
    ap.add_argument('--port', type=int, default=8930)
    ap.add_argument('--bind', default='127.0.0.1')
    ap.add_argument('--name', default='Simulator')
    ap.add_argument('--state', default=None, help='Datei fuer den Zaehlerstand')
    args = ap.parse_args()
    state = args.state or os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                       'shelly-simulator-%d.json' % args.port)
    sim = Simulator(state, seed=args.port)
    server = ThreadingHTTPServer((args.bind, args.port), handler(sim, args.name))

    def stop(*_):
        sim.step()
        sim.save()
        os._exit(0)
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)

    def tick():
        n = 0
        while True:
            time.sleep(5)
            sim.step()
            n += 1
            if n % 12 == 0:
                sim.save()
    threading.Thread(target=tick, daemon=True).start()
    print('Simulierter Shelly "%s" auf %s:%d, Zaehlerstand %.3f kWh' % (args.name, args.bind, args.port, sim.energy_wh / 1000.0))
    sys.stdout.flush()
    server.serve_forever()


if __name__ == '__main__':
    main()
