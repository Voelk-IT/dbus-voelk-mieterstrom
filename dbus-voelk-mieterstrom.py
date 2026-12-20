#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dbus-voelk-mieterstrom  -  mehrere Shelly-Energiezaehler fuer Victron Venus OS

 * beliebig viele Shelly-Zaehler (Gen1 3EM/EM, Gen2/Gen3 Pro 3EM, Pro EM, 3EM-63 ...)
 * Verwaltung im Menue des GX-Geraets (Einstellungen -> Mieterstrom), nichts ist hart kodiert
 * optional zusaetzlich eine Weboberflaeche ("http_port" in config.json)
 * virtuelle Zaehler, die mehrere Shellys vorzeichenrichtig addieren und als
   Netzzaehler / PV-Wechselrichter / AC-Last auf dem D-Bus erscheinen
 * Abrechnungsrolle je Shelly und Uebertragung der Zaehlerstaende an ein Portal
   (Mieterstrom), siehe upload.py

Start zum Testen ohne Venus OS:  python3 dbus-voelk-mieterstrom.py --no-dbus
"""

import base64
import copy
import hashlib
import hmac
import json
import logging
import os
import platform
import re
import signal
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))

import requests
from requests.auth import HTTPBasicAuth, HTTPDigestAuth

VERSION = '1.3.1'
BASE_DIR = os.path.dirname(os.path.realpath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, 'config.json')
STATE_FILE = os.path.join(BASE_DIR, 'state.json')
UI_FILE = os.path.join(BASE_DIR, 'ui.html')
QUEUE_FILE = os.path.join(BASE_DIR, 'upload-queue.jsonl')

NO_DBUS = '--no-dbus' in sys.argv

if not NO_DBUS:
    import dbus
    from gi.repository import GLib
    sys.path.insert(1, '/opt/victronenergy/dbus-systemcalc-py/ext/velib_python')
    from vedbus import VeDbusService

import control  # noqa: E402  (Menue des GX-Geraets)
import upload   # noqa: E402  (Uebertragung an ein Portal)

log = logging.getLogger('voelk-mieterstrom')

ROLES = ('grid', 'pvinverter', 'acload')
DEFAULT_CONFIG = {
    'version': 1,
    'settings': {
        'http_port': 0,            # 0 = Weboberflaeche aus (Bedienung im GX-Menue)
        'poll_interval_ms': 1000,
        'log_level': 'INFO',
        'ui_password_hash': '',
        'upload_enabled': False,   # Zaehlerstaende an ein Portal uebertragen
        'upload_url': upload.DEFAULT_URL,
        'upload_customer': '',     # Kunden-ID, die der Kunde im Portal bekommt
        'upload_interval_s': 300,
        'upload_key': '',          # Schluessel des Geraets, wird selbst erzeugt
    },
    'meters': [],
    'virtuals': [],
}


# --------------------------------------------------------------------------
# Konfiguration
# --------------------------------------------------------------------------

def write_json_atomic(path, data):
    tmp = path + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(data, f, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def load_config():
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE) as f:
                data = json.load(f)
            cfg['settings'].update(data.get('settings', {}))
            cfg['meters'] = data.get('meters', [])
            for m in cfg['meters']:
                m.setdefault('report', 'none')
            cfg['virtuals'] = data.get('virtuals', [])
        except Exception as e:
            log.critical('config.json ist nicht lesbar (%s) - starte mit leerer Konfiguration', e)
    return cfg


_ID_RE = re.compile(r'^[a-z0-9]{1,16}$')
_HOST_RE = re.compile(r'^[A-Za-z0-9]([A-Za-z0-9.\-]{0,251}[A-Za-z0-9])?(:\d{1,5})?$')


def _int(value, lo, hi, what):
    try:
        v = int(value)
    except (TypeError, ValueError):
        raise ValueError('%s: Zahl erwartet' % what)
    if not lo <= v <= hi:
        raise ValueError('%s: muss zwischen %d und %d liegen' % (what, lo, hi))
    return v


def _port(value):
    v = _int(value, 0, 65535, 'Port')
    if 0 < v < 1024:
        raise ValueError('Port: 0 (aus) oder 1024 bis 65535')
    return v


def _slot(value):
    try:
        v = int(value)
    except (TypeError, ValueError):
        return None
    return v if 0 <= v < 64 else None


def _name(value, what):
    v = str(value or '').strip()
    if not v:
        raise ValueError('%s: Name fehlt' % what)
    return v[:40]


def validate_config(new, old):
    """Prueft die von der Oberflaeche gesendete Konfiguration und gibt eine
    bereinigte Fassung zurueck. Wirft ValueError mit lesbarer Meldung."""
    if not isinstance(new, dict):
        raise ValueError('Ungültige Daten')
    old_meters = {m['id']: m for m in old['meters']}
    s_in = new.get('settings') or {}
    settings = {
        'http_port': _port(s_in.get('http_port', 0)),
        'poll_interval_ms': _int(s_in.get('poll_interval_ms', 1000), 250, 60000, 'Abfrageintervall'),
        'log_level': s_in.get('log_level') if s_in.get('log_level') in ('DEBUG', 'INFO', 'WARNING', 'ERROR') else 'INFO',
        'ui_password_hash': old['settings'].get('ui_password_hash', ''),
        'upload_enabled': bool(s_in.get('upload_enabled')),
        'upload_url': upload.check_url(s_in.get('upload_url', upload.DEFAULT_URL)) or upload.DEFAULT_URL,
        'upload_customer': upload.check_customer(s_in.get('upload_customer')),
        'upload_interval_s': _int(s_in.get('upload_interval_s', 300), 60, 3600, 'Übertragungsabstand'),
        # der Schluessel kommt nie von der Oberflaeche
        'upload_key': old['settings'].get('upload_key') or upload.new_key(),
    }
    if settings['upload_enabled'] and not settings['upload_customer']:
        raise ValueError('Übertragung: Kunden-ID fehlt')
    pw = s_in.get('ui_password')
    if pw is not None:
        settings['ui_password_hash'] = hash_password(str(pw)) if pw else ''

    instances = {}

    def claim(inst, owner):
        if inst in instances:
            raise ValueError('Geräte-Instanz %d ist doppelt vergeben (%s und %s)' % (inst, instances[inst], owner))
        instances[inst] = owner

    meters, ids = [], set()
    for m in new.get('meters') or []:
        name = _name(m.get('name'), 'Zähler')
        mid = str(m.get('id', ''))
        if not _ID_RE.match(mid) or mid in ids:
            raise ValueError('%s: ungültige oder doppelte ID' % name)
        ids.add(mid)
        source = 'dbus' if m.get('source') == 'dbus' else 'shelly'
        host = str(m.get('host', '')).strip()
        service = str(m.get('service') or '').strip()
        if source == 'dbus':
            host = ''
            if not _SERVICE_RE.match(service) or OWN_MARK in service:
                raise ValueError('%s: kein Victron-Zähler ausgewählt' % name)
        else:
            service = ''
            if not _HOST_RE.match(host):
                raise ValueError('%s: IP-Adresse/Hostname ist ungültig' % name)
        password = m.get('password')
        if password is None:
            password = old_meters.get(mid, {}).get('password', '')
        mode = m.get('mode') if m.get('mode') in ('three', 'single') else 'three'
        pub = m.get('publish') or {}
        role = pub.get('role') if pub.get('role') in ROLES else 'none'
        if source == 'dbus':
            role = 'none'  # der Zaehler steht schon als Geraet auf dem D-Bus
        publish = {
            'role': role,
            'instance': _int(pub.get('instance', 50), 1, 255, name + ' - Geräte-Instanz'),
            'position': _int(pub.get('position', 0), 0, 2, name + ' - Position'),
        }
        if role != 'none':
            claim(publish['instance'], name)
        meters.append({
            'id': mid, 'slot': _slot(m.get('slot')), 'name': name, 'host': host,
            'source': source, 'service': service,
            'serial': str(m.get('serial') or '')[:64] if source == 'dbus' else '',
            'username': str(m.get('username') or '')[:64],
            'password': str(password or '')[:128],
            'mode': mode,
            'channel': _int(m.get('channel', 0), 0, 7, name + ' - Kanal'),
            'phase': _int(m.get('phase', 1), 1, 3, name + ' - Phase'),
            'invert': bool(m.get('invert')),
            'enabled': bool(m.get('enabled', True)),
            'report': m.get('report') if m.get('report') in upload.REPORT_ROLES else 'none',
            'publish': publish,
        })

    virtuals, vids = [], set()
    for v in new.get('virtuals') or []:
        name = _name(v.get('name'), 'Virtueller Zähler')
        vid = str(v.get('id', ''))
        if not _ID_RE.match(vid) or vid in vids or vid in ids:
            raise ValueError('%s: ungültige oder doppelte ID' % name)
        vids.add(vid)
        if v.get('role') not in ROLES:
            raise ValueError('%s: Rolle fehlt' % name)
        members, seen = [], set()
        for mem in v.get('members') or []:
            mid = str(mem.get('meter', ''))
            if mid not in ids:
                raise ValueError('%s: enthält einen unbekannten Zähler' % name)
            if mid in seen:
                continue
            seen.add(mid)
            members.append({'meter': mid, 'factor': -1 if float(mem.get('factor', 1)) < 0 else 1})
        if not members:
            raise ValueError('„%s“ hat keinen Shelly. Dort bei einem Shelly „+ addieren“ wählen' % name)
        inst = _int(v.get('instance', 40), 1, 255, name + ' - Geräte-Instanz')
        enabled = bool(v.get('enabled', True))
        if enabled:
            claim(inst, name)
        virtuals.append({
            'id': vid, 'slot': _slot(v.get('slot')), 'name': name, 'role': v['role'], 'instance': inst,
            'position': _int(v.get('position', 0), 0, 2, name + ' - Position'),
            'on_fail': v.get('on_fail') if v.get('on_fail') in ('invalid', 'partial') else 'invalid',
            'enabled': enabled,
            'members': members,
        })
    return {'version': 1, 'settings': settings, 'meters': meters, 'virtuals': virtuals}


def hash_password(password):
    salt = os.urandom(12)
    digest = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 20000)
    return base64.b64encode(salt).decode() + '$' + base64.b64encode(digest).decode()


def check_password(password, stored):
    try:
        salt, digest = (base64.b64decode(x) for x in stored.split('$'))
    except Exception:
        return False
    return hmac.compare_digest(hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 20000), digest)


# --------------------------------------------------------------------------
# Shelly-Zugriff
# --------------------------------------------------------------------------

class ShellyClient:
    """Liest einen Shelly aus und liefert die Messwerte je Kanal in einer
    einheitlichen Form: {kanal: {'p': W, 'v': V, 'i': A, 'ef': kWh, 'er': kWh}}"""

    ENERGY_EVERY = 30.0  # Zaehlerstaende (Gen2+) nur alle 30 s holen

    def __init__(self, host, username='', password='', timeout=4.0):
        self.base = 'http://' + host
        self.username = username
        self.password = password
        self.timeout = timeout
        self.session = requests.Session()
        self.auth = None
        self.gen = None
        self.kind = None       # 'em' (dreiphasig), 'em1' (Einzelkanaele), 'gen1'
        self.channels = []
        self.model = ''
        self.mac = ''
        self._energy = {}
        self._energy_ts = 0.0

    def _get(self, path, params=None):
        r = self.session.get(self.base + path, params=params, auth=self.auth, timeout=self.timeout)
        if r.status_code == 401:
            raise ValueError('Anmeldung abgelehnt - Passwort prüfen')
        r.raise_for_status()
        return r.json()

    def identify(self):
        info = self.session.get(self.base + '/shelly', timeout=self.timeout)
        info.raise_for_status()
        info = info.json()
        self.gen = int(info.get('gen', 1))
        self.mac = str(info.get('mac', ''))
        self.model = str(info.get('app') or info.get('type') or info.get('model') or 'Shelly')
        self.auth = None
        if self.password:
            if self.gen >= 2:
                self.auth = HTTPDigestAuth('admin', self.password)
            else:
                self.auth = HTTPBasicAuth(self.username or 'admin', self.password)
        if self.gen >= 2:
            status = self._get('/rpc/Shelly.GetStatus')
            if 'em:0' in status:
                self.kind, self.channels = 'em', [0, 1, 2]
            else:
                ids = sorted(int(k.split(':')[1]) for k in status if k.startswith('em1:'))
                if not ids:
                    raise ValueError('Dieses Gerät (%s) hat keine Energiemessung (EM/EM1)' % self.model)
                self.kind, self.channels = 'em1', ids
        else:
            status = self._get('/status')
            n = len(status.get('emeters') or [])
            if not n:
                raise ValueError('Dieses Gerät (%s) hat keine Energiemessung' % self.model)
            self.kind, self.channels = 'gen1', list(range(n))
        return self

    def read(self):
        if self.kind is None:
            self.identify()
        if self.kind == 'gen1':
            out = {}
            for idx, e in enumerate(self._get('/status').get('emeters') or []):
                p, v = float(e.get('power', 0)), float(e.get('voltage', 0))
                i = e.get('current')
                if i is None:
                    i = abs(p) / v if v > 1 else 0.0
                out[idx] = {'p': p, 'v': v, 'i': float(i),
                            'ef': float(e.get('total', 0)) / 1000.0,
                            'er': float(e.get('total_returned', 0)) / 1000.0}
            return out

        now = time.monotonic()
        want_energy = now - self._energy_ts >= self.ENERGY_EVERY
        out = {}
        if self.kind == 'em':
            st = self._get('/rpc/EM.GetStatus', {'id': 0})
            if want_energy:
                try:
                    ed = self._get('/rpc/EMData.GetStatus', {'id': 0})
                    self._energy = {
                        idx: (float(ed.get(ph + '_total_act_energy', 0)) / 1000.0,
                              float(ed.get(ph + '_total_act_ret_energy', 0)) / 1000.0)
                        for idx, ph in enumerate('abc')}
                    self._energy_ts = now
                except Exception as e:
                    log.debug('EMData nicht lesbar: %s', e)
            for idx, ph in enumerate('abc'):
                ef, er = self._energy.get(idx, (None, None))
                out[idx] = {'p': float(st.get(ph + '_act_power') or 0),
                            'v': float(st.get(ph + '_voltage') or 0),
                            'i': float(st.get(ph + '_current') or 0),
                            'ef': ef, 'er': er}
        else:  # em1
            for idx in self.channels:
                st = self._get('/rpc/EM1.GetStatus', {'id': idx})
                if want_energy:
                    try:
                        ed = self._get('/rpc/EM1Data.GetStatus', {'id': idx})
                        self._energy[idx] = (float(ed.get('total_act_energy', 0)) / 1000.0,
                                             float(ed.get('total_act_ret_energy', 0)) / 1000.0)
                    except Exception as e:
                        log.debug('EM1Data nicht lesbar: %s', e)
                ef, er = self._energy.get(idx, (None, None))
                out[idx] = {'p': float(st.get('act_power') or 0),
                            'v': float(st.get('voltage') or 0),
                            'i': float(st.get('current') or 0),
                            'ef': ef, 'er': er}
            if want_energy:
                self._energy_ts = now
        return out


def friendly_error(e):
    if isinstance(e, requests.exceptions.ConnectTimeout) or isinstance(e, requests.exceptions.ReadTimeout):
        return 'Keine Antwort (Zeitüberschreitung)'
    if isinstance(e, requests.exceptions.ConnectionError):
        return 'Nicht erreichbar'
    if isinstance(e, requests.exceptions.HTTPError):
        return 'HTTP-Fehler %s' % getattr(e.response, 'status_code', '?')
    return str(e) or e.__class__.__name__


class MeterRuntime(threading.Thread):
    """Fragt einen Shelly in einem eigenen Thread ab, damit ein langsamer oder
    ausgefallener Zaehler die anderen nicht aufhaelt."""

    def __init__(self, cfg, interval):
        super().__init__(daemon=True, name='shelly-' + cfg['id'])
        self.cfg = cfg
        self.interval = interval
        self.stale_after = max(5.0, interval * 5)
        self.client = ShellyClient(cfg['host'], cfg['username'], cfg['password'])
        self.reading = None      # (monotonic, {phase: {...}})
        self.error = 'Noch keine Daten'
        self._stop = threading.Event()

    def stop(self):
        self._stop.set()

    def _map(self, channels):
        """Kanaele des Shelly auf die Phasen L1..L3 legen, Vorzeichen anwenden."""
        if self.cfg['mode'] == 'three':
            picked = {idx + 1: channels.get(ch) for idx, ch in enumerate(sorted(channels)[:3])}
        else:
            picked = {self.cfg['phase']: channels.get(self.cfg['channel'])}
        phases = {}
        for ph, d in picked.items():
            if d is None:
                continue
            p, ef, er = d['p'], d['ef'], d['er']
            if self.cfg['invert']:
                p, ef, er = -p, er, ef
            i = abs(d['i'])
            phases[ph] = {'p': p, 'v': d['v'], 'i': -i if p < 0 else i, 'ef': ef, 'er': er}
        if not phases:
            raise ValueError('Kanal %d gibt es an diesem Gerät nicht' % self.cfg['channel'])
        return phases

    def run(self):
        while not self._stop.is_set():
            started = time.monotonic()
            try:
                self.reading = (time.monotonic(), self._map(self.client.read()))
                if self.error:
                    log.info('%s (%s): Daten kommen', self.cfg['name'], self.cfg['host'])
                self.error = ''
                wait = self.interval - (time.monotonic() - started)
            except Exception as e:
                msg = friendly_error(e)
                if msg != self.error:
                    log.warning('%s (%s): %s', self.cfg['name'], self.cfg['host'], msg)
                self.error = msg
                self.client.kind = None  # beim naechsten Versuch neu erkennen
                wait = max(self.interval, 3.0)
            self._stop.wait(max(0.05, wait))

    def phases(self, now=None):
        r = self.reading
        if r is None or (now or time.monotonic()) - r[0] > self.stale_after:
            return None
        return r[1]

    def energy(self):
        ph = self.phases()
        if not ph or any(d['ef'] is None or d['er'] is None for d in ph.values()):
            return (None, None)
        return (sum(d['ef'] for d in ph.values()), sum(d['er'] for d in ph.values()))

    def live(self):
        ph = self.phases()
        out = {'online': ph is not None, 'error': self.error if ph is None else '',
               'model': self.client.model, 'gen': self.client.gen, 'mac': self.client.mac}
        if ph:
            out['phases'] = {str(k): {'p': round(d['p'], 1), 'v': round(d['v'], 1), 'i': round(d['i'], 2)}
                             for k, d in ph.items()}
            out['total'] = round(sum(d['p'] for d in ph.values()), 1)
        return out


# --------------------------------------------------------------------------
# Energiezaehler, die das GX-Geraet schon selbst kennt (Victron VM-3P75CT,
# Carlo Gavazzi EM24/ET340/EM540, ABB, Eastron ueber dbus-modbus-client ...).
# Sie stehen als com.victronenergy.grid/acload/pvinverter auf dem D-Bus und
# werden von dort nur gelesen.
# --------------------------------------------------------------------------

DBUS_KINDS = {'grid': 'Netzzähler', 'acload': 'AC-Last', 'pvinverter': 'PV-Wechselrichter', 'evcharger': 'Wallbox'}
OWN_MARK = '.voelkmieterstrom_'   # eigene Dienste nie als Quelle anbieten
_SERVICE_RE = re.compile(r'^com\.victronenergy\.(grid|acload|pvinverter|evcharger)\.[A-Za-z0-9_\-.]{1,100}$')


def _num_or_none(value):
    # ungueltige Werte kommen vom D-Bus als leeres Feld
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def _text(value):
    return str(value) if isinstance(value, str) else ''


def _bus_values(bus, service, timeout=2.0):
    """Alle Werte eines Dienstes als {'/Pfad': Wert}."""
    raw = bus.call_blocking(service, '/', 'com.victronenergy.BusItem', 'GetValue', '', (), timeout=timeout)
    if not hasattr(raw, 'items'):
        raise ValueError('Dienst liefert keine Werteliste')
    return {'/' + str(k).lstrip('/'): v for k, v in raw.items()}


def scan_dbus_meters(bus=None):
    """Energiezaehler auf dem D-Bus, sortiert und ohne unsere eigenen."""
    if NO_DBUS:
        return list(FAKE_DBUS_METERS)
    own = bus is None
    if own:
        bus = new_bus()
        bus.set_exit_on_disconnect(False)
    found = []
    try:
        for name in sorted(str(n) for n in bus.list_names()):
            if not _SERVICE_RE.match(name) or OWN_MARK in name:
                continue
            try:
                v = _bus_values(bus, name, timeout=1.0)
            except Exception:
                continue
            inst = _num_or_none(v.get('/DeviceInstance'))
            found.append({'service': name, 'kind': name.split('.')[2],
                          'product': _text(v.get('/ProductName')) or 'Energiezähler',
                          'name': _text(v.get('/CustomName')),
                          'serial': _text(v.get('/Serial')),
                          'instance': None if inst is None else int(inst)})
    finally:
        if own:
            try:
                bus.close()
            except Exception:
                pass
    return found


def describe_dbus_meter(d):
    text = d['name'] or d['product']
    extra = [DBUS_KINDS.get(d['kind'], d['kind'])]
    if d['instance'] is not None:
        extra.append('Instanz %d' % d['instance'])
    if d['serial']:
        extra.append('Nr. ' + d['serial'])
    return '%s (%s)' % (text, ', '.join(extra))


FAKE_DBUS_METERS = []   # nur fuer Tests ohne D-Bus
FAKE_DBUS_VALUES = {}


def phases_from_bus(values, invert=False):
    """Werte eines Zaehler-Dienstes in unsere Form bringen.
    Rueckgabe: (phases, (bezug_kwh, lieferung_kwh))."""
    g = lambda path: _num_or_none(values.get(path))
    phases = {}
    for n in (1, 2, 3):
        p = g('/Ac/L%d/Power' % n)
        if p is None:
            continue
        v = g('/Ac/L%d/Voltage' % n) or 0.0
        i = g('/Ac/L%d/Current' % n)
        if i is None:
            i = p / v if v > 1 else 0.0
        phases[n] = {'p': p, 'v': v, 'i': abs(i),
                     'ef': g('/Ac/L%d/Energy/Forward' % n), 'er': g('/Ac/L%d/Energy/Reverse' % n)}
    if not phases:
        p = g('/Ac/Power')
        if p is None:
            raise ValueError('Zähler liefert keine Leistung')
        phases[1] = {'p': p, 'v': g('/Ac/Voltage') or 0.0, 'i': abs(g('/Ac/Current') or 0.0),
                     'ef': None, 'er': None}
    ef, er = g('/Ac/Energy/Forward'), g('/Ac/Energy/Reverse')
    if ef is None and all(d['ef'] is not None for d in phases.values()):
        ef = sum(d['ef'] for d in phases.values())
    if er is None:
        per = [d['er'] for d in phases.values()]
        # Zaehler ohne Lieferregister (z. B. PV-Wechselrichter): Lieferung = 0
        er = sum(per) if all(x is not None for x in per) else (0.0 if ef is not None else None)
    for d in phases.values():
        if invert:
            d['p'], d['ef'], d['er'] = -d['p'], d['er'], d['ef']
        d['i'] = -d['i'] if d['p'] < 0 else d['i']
    if invert:
        ef, er = er, ef
    return phases, (ef, er)


class DbusMeterRuntime(threading.Thread):
    """Liest einen Energiezaehler, den das GX-Geraet selbst fuehrt."""

    def __init__(self, cfg, interval):
        super().__init__(daemon=True, name='dbus-' + cfg['id'])
        self.cfg = cfg
        self.interval = max(1.0, interval)
        self.stale_after = max(5.0, self.interval * 5)
        self.reading = None      # (monotonic, phases, (ef, er))
        self.error = 'Noch keine Daten'
        self.service = cfg['service']
        self.product = ''
        self._bus = None
        self._stop = threading.Event()

    def stop(self):
        self._stop.set()

    def _values(self):
        if NO_DBUS:
            if self.service not in FAKE_DBUS_VALUES:
                raise ValueError('Zähler ist nicht mehr am GX-Gerät angemeldet')
            return FAKE_DBUS_VALUES[self.service]
        if self._bus is None:
            self._bus = new_bus()
            self._bus.set_exit_on_disconnect(False)
        if not self._bus.name_has_owner(self.service):
            # nach einem Portwechsel heisst der Dienst anders: ueber die Seriennummer wiederfinden
            serial = self.cfg.get('serial')
            match = [d for d in scan_dbus_meters(self._bus) if serial and d['serial'] == serial]
            if len(match) != 1:
                raise ValueError('Zähler ist nicht mehr am GX-Gerät angemeldet')
            self.service = match[0]['service']
            log.info('%s: Zähler jetzt unter %s', self.cfg['name'], self.service)
        return _bus_values(self._bus, self.service)

    def run(self):
        while not self._stop.is_set():
            started = time.monotonic()
            try:
                values = self._values()
                phases, totals = phases_from_bus(values, self.cfg['invert'])
                self.product = _text(values.get('/ProductName'))
                self.reading = (time.monotonic(), phases, totals)
                if self.error:
                    log.info('%s (%s): Daten kommen', self.cfg['name'], self.service)
                self.error = ''
            except Exception as e:
                msg = str(e) if isinstance(e, ValueError) else 'D-Bus: %s' % (str(e)[:120] or type(e).__name__)
                if msg != self.error:
                    log.warning('%s (%s): %s', self.cfg['name'], self.service, msg)
                self.error = msg
                if self._bus is not None and not isinstance(e, ValueError):
                    try:
                        self._bus.close()
                    except Exception:
                        pass
                    self._bus = None
            self._stop.wait(max(0.2, self.interval - (time.monotonic() - started)))

    def phases(self, now=None):
        r = self.reading
        if r is None or (now or time.monotonic()) - r[0] > self.stale_after:
            return None
        return r[1]

    def energy(self):
        r = self.reading
        return r[2] if r is not None else (None, None)

    def live(self):
        ph = self.phases()
        out = {'online': ph is not None, 'error': self.error if ph is None else '',
               'model': self.product or 'Victron-Zähler', 'gen': '', 'mac': self.cfg.get('serial', '')}
        if ph:
            out['phases'] = {str(k): {'p': round(d['p'], 1), 'v': round(d['v'], 1), 'i': round(d['i'], 2)}
                             for k, d in ph.items()}
            out['total'] = round(sum(d['p'] for d in ph.values()), 1)
        return out


def system_values(v):
    """Akku, PV, Netz und Verbrauch aus den Werten von com.victronenergy.system.
    Was die Anlage nicht hat, fehlt (None); ohne jeden Wert kommt None zurueck."""
    g = lambda path: _num_or_none(v.get(path))

    def total(paths):
        vals = [x for x in (g(p) for p in paths) if x is not None]
        return round(sum(vals), 1) if vals else None

    phases = ('L1', 'L2', 'L3')
    out = {
        'soc': g('/Dc/Battery/Soc'),
        'battery_w': g('/Dc/Battery/Power'),
        'battery_v': g('/Dc/Battery/Voltage'),
        'pv_w': total(['/Dc/Pv/Power'] + ['/Ac/PvOnGrid/%s/Power' % p for p in phases]
                      + ['/Ac/PvOnOutput/%s/Power' % p for p in phases]
                      + ['/Ac/PvOnGenset/%s/Power' % p for p in phases]),
        'grid_w': total(['/Ac/Grid/%s/Power' % p for p in phases]),
        'load_w': total(['/Ac/Consumption/%s/Power' % p for p in phases]),
    }
    out = {k: (round(x, 2) if x is not None else None) for k, x in out.items()}
    return out if any(x is not None for x in out.values()) else None


_SOURCE_RE = re.compile(r'^com\.victronenergy\.(solarcharger|pvinverter|multi)\.[A-Za-z0-9_\-.]{1,100}$')


def source_values(kind, v):
    """Eine Erzeugungsquelle (MPPT-Laderegler, PV-Wechselrichter, Multi RS mit
    PV-Eingang) aus den Werten ihres D-Bus-Dienstes. None, wenn sie keine PV hat."""
    g = lambda path: _num_or_none(v.get(path))
    if kind == 'pvinverter':
        power, total = g('/Ac/Power'), g('/Ac/Energy/Forward')
    else:
        power = g('/Yield/Power')
        # /Yield/System zaehlt immer weiter, /Yield/User laesst sich zuruecksetzen
        total = g('/Yield/System')
        if total is None:
            total = g('/Yield/User')
    if power is None and total is None:
        return None
    inst = _num_or_none(v.get('/DeviceInstance'))
    name = _text(v.get('/CustomName')) or _text(v.get('/ProductName')) or 'PV'
    out = {'id': '%s%d' % ('p' if kind == 'pvinverter' else 's', int(inst or 0)),
           'name': name[:60], 'kind': 'pvinverter' if kind == 'pvinverter' else 'mppt',
           'power_w': None if power is None else round(power, 1),
           'yield_kwh': None if total is None else round(total, 3)}
    # Laderegler mit mehreren Eingaengen: Leistung je Eingang
    n = int(g('/NrOfTrackers') or 0)
    if n > 1:
        out['trackers'] = [round(g('/Pv/%d/P' % i) or 0.0, 1) for i in range(min(n, 8))]
    return out


class SystemReader:
    """Liest die Anlagenwerte des GX-Geraets (nur lesend, eigene Verbindung)."""

    SERVICE = 'com.victronenergy.system'

    def __init__(self):
        self._bus = None

    def sources(self):
        """Alle Erzeugungsquellen am GX-Geraet, fuer den PV-Ertrag je Quelle."""
        if NO_DBUS:
            names = sorted(k for k in FAKE_DBUS_VALUES if _SOURCE_RE.match(k))
            read = lambda n: FAKE_DBUS_VALUES[n]
        else:
            if self._bus is None:
                self._bus = new_bus()
                self._bus.set_exit_on_disconnect(False)
            names = sorted(str(n) for n in self._bus.list_names() if _SOURCE_RE.match(str(n)) and OWN_MARK not in str(n))
            read = lambda n: _bus_values(self._bus, n, timeout=1.5)
        out, seen = [], set()
        for name in names[:16]:
            try:
                src = source_values(name.split('.')[2], read(name))
            except Exception:
                continue
            if src and src['id'] not in seen:
                seen.add(src['id'])
                out.append(src)
        return out

    def __call__(self):
        if NO_DBUS:
            return system_values(FAKE_DBUS_VALUES.get(self.SERVICE, {}))
        try:
            if self._bus is None:
                self._bus = new_bus()
                self._bus.set_exit_on_disconnect(False)
            return system_values(_bus_values(self._bus, self.SERVICE))
        except Exception:
            if self._bus is not None:
                try:
                    self._bus.close()
                except Exception:
                    pass
                self._bus = None
            raise


def make_runtime(cfg, interval):
    if cfg.get('source') == 'dbus':
        return DbusMeterRuntime(cfg, interval)
    return MeterRuntime(cfg, interval)


# --------------------------------------------------------------------------
# D-Bus
# --------------------------------------------------------------------------

def _fmt(unit, digits):
    return lambda p, v: '---' if v is None else '%s %s' % (round(v, digits), unit)


class DummyService(dict):
    """Ersatz fuer VeDbusService im Testbetrieb (--no-dbus)."""


def new_bus():
    # jede Geraete-Instanz braucht eine eigene Verbindung zum D-Bus
    kind = dbus.bus.BusConnection.TYPE_SESSION if 'DBUS_SESSION_BUS_ADDRESS' in os.environ \
        else dbus.bus.BusConnection.TYPE_SYSTEM
    return dbus.bus.BusConnection(kind)


class DbusMeter:
    """Ein Geraet auf dem D-Bus. Solange keine gueltigen Werte vorliegen, gibt es
    den Dienst gar nicht - genau wie bei einem Victron-Zaehler, dessen Verbindung
    abreisst (dbus-cgwacs entfernt ihn dann ebenfalls). systemcalc waehlt den
    Netzzaehler allein danach aus, ob der Dienst existiert; /Connected wertet es
    dafuer nicht aus."""

    def __init__(self, role, instance, name, serial, position=0, product='Shelly Multi'):
        self.role, self.instance, self.name, self.serial = role, instance, name, serial
        self.position, self.product = position, product
        self.servicename = 'com.victronenergy.%s.voelkmieterstrom_%03d' % (role, instance)
        self.svc = None
        self.bus = None

    def _create(self):
        if NO_DBUS:
            self.svc = DummyService()
            return
        role, instance = self.role, self.instance
        self.bus = new_bus()
        # sonst beendet libdbus den ganzen Prozess, wenn wir die Verbindung spaeter schliessen
        self.bus.set_exit_on_disconnect(False)
        try:
            svc = VeDbusService(self.servicename, bus=self.bus, register=False)
            late_register = True
        except TypeError:  # aeltere velib_python ohne register-Parameter
            svc = VeDbusService(self.servicename, bus=self.bus)
            late_register = False
        svc.add_path('/Mgmt/ProcessName', __file__)
        svc.add_path('/Mgmt/ProcessVersion', '%s, Python %s' % (VERSION, platform.python_version()))
        svc.add_path('/Mgmt/Connection', 'Shelly HTTP')
        svc.add_path('/DeviceInstance', instance)
        svc.add_path('/ProductId', 0xA144 if role == 'pvinverter' else 45069)
        svc.add_path('/DeviceType', 345)
        svc.add_path('/ProductName', self.product)
        svc.add_path('/CustomName', self.name)
        svc.add_path('/FirmwareVersion', VERSION)
        svc.add_path('/HardwareVersion', 0)
        svc.add_path('/Connected', 1)
        svc.add_path('/Role', role)
        svc.add_path('/Serial', self.serial)
        svc.add_path('/UpdateIndex', 0)
        svc.add_path('/ErrorCode', 0)
        if role == 'pvinverter':
            svc.add_path('/Position', self.position)
            svc.add_path('/StatusCode', 7)
        w, v, a, kwh = _fmt('W', 1), _fmt('V', 1), _fmt('A', 2), _fmt('kWh', 2)
        svc.add_path('/Ac/Power', None, gettextcallback=w)
        svc.add_path('/Ac/Current', None, gettextcallback=a)
        svc.add_path('/Ac/Energy/Forward', None, gettextcallback=kwh)
        svc.add_path('/Ac/Energy/Reverse', None, gettextcallback=kwh)
        for n in (1, 2, 3):
            svc.add_path('/Ac/L%d/Power' % n, None, gettextcallback=w)
            svc.add_path('/Ac/L%d/Voltage' % n, None, gettextcallback=v)
            svc.add_path('/Ac/L%d/Current' % n, None, gettextcallback=a)
            svc.add_path('/Ac/L%d/Energy/Forward' % n, None, gettextcallback=kwh)
            svc.add_path('/Ac/L%d/Energy/Reverse' % n, None, gettextcallback=kwh)
        self._fill(svc, self._pending[0], self._pending[1])  # erst Werte, dann sichtbar werden
        if late_register:
            svc.register()
        self.svc = svc
        log.info('%s: gültige Werte, D-Bus-Dienst %s angemeldet', self.name, self.servicename)

    def _destroy(self):
        if self.svc is None:
            return
        self.svc = None
        if self.bus is not None:
            try:
                self.bus.close()  # nimmt den Dienst sofort vom D-Bus
            except Exception as e:
                log.warning('%s: D-Bus-Verbindung liess sich nicht schliessen: %s', self.name, e)
            self.bus = None
        log.warning('%s: keine gültigen Werte, D-Bus-Dienst %s abgemeldet', self.name, self.servicename)

    def publish(self, phases, energy):
        """phases: {1: {'p','v','i'}, ...} oder None, wenn keine gueltigen Werte da sind.
        energy: {'f','r', 'L1f','L1r', ...} in kWh (fehlende Eintraege = unbekannt)."""
        if phases is None:
            self._destroy()
            return
        if self.svc is None:
            self._pending = (phases, energy)
            self._create()
            return
        self._fill(self.svc, phases, energy)
        if not NO_DBUS:
            self.svc['/UpdateIndex'] = (self.svc['/UpdateIndex'] + 1) % 256

    @staticmethod
    def _fill(s, phases, energy):
        for n in (1, 2, 3):
            d = phases.get(n)
            s['/Ac/L%d/Power' % n] = d['p'] if d else None
            s['/Ac/L%d/Voltage' % n] = d['v'] if d else None
            s['/Ac/L%d/Current' % n] = d['i'] if d else None
            s['/Ac/L%d/Energy/Forward' % n] = energy.get('L%df' % n) if d else None
            s['/Ac/L%d/Energy/Reverse' % n] = energy.get('L%dr' % n) if d else None
        s['/Ac/Power'] = sum(d['p'] for d in phases.values())
        s['/Ac/Current'] = sum(d['i'] for d in phases.values())
        s['/Ac/Energy/Forward'] = energy.get('f')
        s['/Ac/Energy/Reverse'] = energy.get('r')


class ControlBus:
    """D-Bus-Dienst, ueber den das Menue des GX-Geraets den Treiber bedient."""

    def __init__(self):
        self.on_write = None
        if NO_DBUS:
            self.svc = DummyService()
            return
        self.bus = new_bus()
        try:
            self.svc = VeDbusService(control.SERVICE_NAME, bus=self.bus, register=False)
            self._late = True
        except TypeError:
            self.svc = VeDbusService(control.SERVICE_NAME, bus=self.bus)
            self._late = False
        self.svc.add_path('/Mgmt/ProcessName', __file__)
        self.svc.add_path('/Mgmt/ProcessVersion', '%s, Python %s' % (VERSION, platform.python_version()))
        self.svc.add_path('/Mgmt/Connection', 'Shelly HTTP')
        self.svc.add_path('/Version', VERSION)

    def add(self, path, value, writeable=False):
        if NO_DBUS:
            self.svc[path] = value
        elif writeable:
            self.svc.add_path(path, value, writeable=True, onchangecallback=self._changed)
        else:
            self.svc.add_path(path, value)

    def _changed(self, path, value):
        try:
            return bool(self.on_write(path, value))
        except Exception:
            log.exception('Menü: Fehler bei %s', path)
            return False

    def register(self):
        if not NO_DBUS and self._late:
            self.svc.register()

    def __setitem__(self, path, value):
        self.svc[path] = value

    def __getitem__(self, path):
        return self.svc[path]


# --------------------------------------------------------------------------
# Virtueller Zaehler
# --------------------------------------------------------------------------

class VirtualMeter:
    MAX_DT = 10.0  # laengere Luecken werden nicht aufintegriert

    def __init__(self, cfg, meters, energy):
        self.cfg = cfg
        self.members = [(meters[m['meter']], m['factor']) for m in cfg['members'] if m['meter'] in meters]
        self.energy = {k: float(v) for k, v in (energy or {}).items()}
        self.energy.setdefault('f', 0.0)
        self.energy.setdefault('r', 0.0)
        self.last = None
        self.phases = None
        self.missing = []
        self.dbus = DbusMeter(cfg['role'], cfg['instance'], cfg['name'], 'VIRT-' + cfg['id'].upper(),
                              cfg['position'], 'Shelly Summenzähler')

    def update(self, now):
        data = [(m, f, m.phases(now)) for m, f in self.members]
        self.missing = [m.cfg['name'] for m, _, ph in data if ph is None]
        usable = [(f, ph) for _, f, ph in data if ph is not None]
        if not usable or (self.missing and self.cfg['on_fail'] == 'invalid'):
            self.phases, self.last = None, None
            self.dbus.publish(None, self.energy)
            return
        phases = {}
        for n in (1, 2, 3):
            parts = [(f, ph[n]) for f, ph in usable if n in ph]
            if not parts:
                continue
            p = sum(f * d['p'] for f, d in parts)
            volts = [d['v'] for _, d in parts if d['v'] > 1]
            v = sum(volts) / len(volts) if volts else 0.0
            phases[n] = {'p': p, 'v': v, 'i': p / v if v > 1 else 0.0}
        # Zaehlerstaende des Summenzaehlers selbst mitzaehlen: nur so stimmen
        # Bezug/Einspeisung, wenn ein Shelly bezieht waehrend der andere einspeist.
        if self.last is not None:
            dt = min(now - self.last, self.MAX_DT)
            total = sum(d['p'] for d in phases.values())
            self._add('f', 'r', total, dt)
            for n, d in phases.items():
                self._add('L%df' % n, 'L%dr' % n, d['p'], dt)
        self.last = now
        self.phases = phases
        self.dbus.publish(phases, self.energy)

    def _add(self, fwd, rev, power, dt):
        kwh = power * dt / 3600000.0
        if kwh >= 0:
            self.energy[fwd] = self.energy.get(fwd, 0.0) + kwh
        else:
            self.energy[rev] = self.energy.get(rev, 0.0) - kwh

    def live(self):
        out = {'valid': self.phases is not None, 'missing': self.missing,
               'ef': round(self.energy['f'], 3), 'er': round(self.energy['r'], 3)}
        if self.phases:
            out['phases'] = {str(k): {'p': round(d['p'], 1), 'v': round(d['v'], 1), 'i': round(d['i'], 2)}
                             for k, d in self.phases.items()}
            out['total'] = round(sum(d['p'] for d in self.phases.values()), 1)
        return out


class PublishedMeter:
    """Ein einzelner Shelly, der zusaetzlich als eigenes Geraet erscheinen soll."""

    def __init__(self, meter):
        self.meter = meter
        pub = meter.cfg['publish']
        self.dbus = DbusMeter(pub['role'], pub['instance'], meter.cfg['name'],
                              'SHELLY-' + meter.cfg['id'].upper(), pub['position'], 'Shelly Energiezähler')

    def update(self, now):
        ph = self.meter.phases(now)
        if ph is None:
            self.dbus.publish(None, {})
            return
        energy = {}
        for n, d in ph.items():
            energy['L%df' % n], energy['L%dr' % n] = d['ef'], d['er']
        if all(d['ef'] is not None for d in ph.values()):
            energy['f'] = sum(d['ef'] for d in ph.values())
            energy['r'] = sum(d['er'] for d in ph.values())
        self.dbus.publish(ph, energy)


# --------------------------------------------------------------------------
# Anwendung
# --------------------------------------------------------------------------

class App:
    def __init__(self):
        self.config = load_config()
        s = self.config['settings']
        if not s.get('upload_key'):
            # einmalig: Schluessel, mit dem sich dieses Geraet am Portal ausweist
            s['upload_key'] = upload.new_key()
            try:
                write_json_atomic(CONFIG_FILE, self.config)
            except OSError as e:
                log.warning('config.json konnte nicht geschrieben werden: %s', e)
        logging.getLogger().setLevel(getattr(logging, s.get('log_level', 'INFO'), logging.INFO))
        self.interval = s['poll_interval_ms'] / 1000.0
        self.lock = threading.Lock()
        self.quit = None
        state = {}
        if os.path.exists(STATE_FILE):
            try:
                with open(STATE_FILE) as f:
                    state = json.load(f)
            except Exception as e:
                log.warning('state.json nicht lesbar: %s', e)

        self.meters = {}
        for m in self.config['meters']:
            if m['enabled']:
                self.meters[m['id']] = make_runtime(m, self.interval)
        self.published = [PublishedMeter(m) for m in self.meters.values() if m.cfg['publish']['role'] != 'none']
        self.virtuals = {}
        for v in self.config['virtuals']:
            if v['enabled']:
                self.virtuals[v['id']] = VirtualMeter(v, self.meters, state.get(v['id']))
        for m in self.meters.values():
            m.start()
        self.uploader = None
        if s.get('upload_enabled') and s.get('upload_customer') and s.get('upload_url'):
            self.uploader = upload.Uploader(self.meters, s, QUEUE_FILE, VERSION, system=SystemReader())
            self.uploader.start()
            log.info('Übertragung an %s alle %d s, Gerät %s', s['upload_url'], s['upload_interval_s'],
                     self.uploader.device)
        log.info('%d Zähler, %d virtuelle Zähler aktiv', len(self.meters), len(self.virtuals))
        self.menu = None
        self._ticks = 0

    def start_menu(self, defer):
        bus = ControlBus()
        self.menu = control.MenuControl(self, bus, defer)
        bus.on_write = self.menu.on_write
        bus.register()
        self.menu_bus = bus

    def tick(self):
        now = time.monotonic()
        for item in self.published + list(self.virtuals.values()):
            try:
                item.update(now)
            except Exception:
                log.exception('Fehler beim Aktualisieren')
        self._ticks += 1
        if self.menu is not None and self._ticks % 2 == 0:
            try:
                self.menu.refresh()
            except Exception:
                log.exception('Fehler beim Aktualisieren des Menüs')
        return True

    def save_state(self):
        try:
            write_json_atomic(STATE_FILE, {vid: v.energy for vid, v in self.virtuals.items()})
        except Exception as e:
            log.warning('state.json konnte nicht geschrieben werden: %s', e)
        return True

    def public_config(self):
        cfg = copy.deepcopy(self.config)
        cfg['settings']['ui_password_set'] = bool(cfg['settings'].pop('ui_password_hash', ''))
        cfg['settings'].pop('upload_key', None)
        for m in cfg['meters']:
            m['has_password'] = bool(m.pop('password', ''))
        return cfg

    def live(self):
        return {'meters': {mid: m.live() for mid, m in self.meters.items()},
                'virtuals': {vid: v.live() for vid, v in self.virtuals.items()},
                'upload': self.upload_info(),
                'version': VERSION}

    def upload_info(self):
        key = self.config['settings'].get('upload_key', '')
        up = self.uploader
        return {'active': up is not None, 'code': upload.pairing_code(key),
                'device': up.device if up else upload.device_id(),
                'status': up.status() if up else 'Ausgeschaltet',
                'waiting': len(up.queue) if up else 0}

    def apply_config(self, new):
        with self.lock:
            cfg = validate_config(new, self.config)
            write_json_atomic(CONFIG_FILE, cfg)
            self.config = cfg
        log.info('Konfiguration gespeichert - Dienst startet neu')
        threading.Timer(0.5, self.quit).start()

    scan_dbus_meters = staticmethod(lambda: scan_dbus_meters())
    describe_dbus_meter = staticmethod(lambda d: describe_dbus_meter(d))

    def probe_dbus(self, service):
        if not _SERVICE_RE.match(str(service)) or OWN_MARK in str(service):
            raise ValueError('Kein Victron-Zähler ausgewählt')
        try:
            if NO_DBUS:
                values = FAKE_DBUS_VALUES[service]
            else:
                bus = new_bus()
                bus.set_exit_on_disconnect(False)
                try:
                    values = _bus_values(bus, service)
                finally:
                    bus.close()
            phases, (ef, er) = phases_from_bus(values)
        except ValueError:
            raise
        except Exception:
            raise ValueError('Zähler antwortet nicht')
        return {'model': _text(values.get('/ProductName')) or 'Victron-Zähler',
                'phases': {n: round(d['p'], 1) for n, d in sorted(phases.items())},
                'forward_kwh': ef, 'reverse_kwh': er}

    def probe(self, data):
        host = str(data.get('host', '')).strip()
        if not _HOST_RE.match(host):
            raise ValueError('IP-Adresse/Hostname ist ungültig')
        password = data.get('password')
        if password is None:
            old = {m['id']: m for m in self.config['meters']}.get(str(data.get('id', '')), {})
            password = old.get('password', '')
        client = ShellyClient(host, str(data.get('username') or ''), str(password or ''), timeout=5)
        try:
            client.identify()
            channels = client.read()
        except Exception as e:
            raise ValueError(friendly_error(e))
        return {'model': client.model, 'gen': client.gen, 'mac': client.mac, 'kind': client.kind,
                'suggest_mode': 'three' if len(channels) == 3 and client.kind != 'em1' else 'single',
                'channels': [{'id': k, 'p': round(d['p'], 1), 'v': round(d['v'], 1)}
                             for k, d in sorted(channels.items())]}


# --------------------------------------------------------------------------
# Weboberflaeche
# --------------------------------------------------------------------------

def make_handler(app):
    auth_ok = set()

    class Handler(BaseHTTPRequestHandler):
        server_version = 'Mieterstrom/' + VERSION
        protocol_version = 'HTTP/1.1'

        def log_message(self, fmt, *args):
            log.debug('http: ' + fmt, *args)

        def _send(self, code, body, ctype='application/json', extra=None):
            if not isinstance(body, bytes):
                body = json.dumps(body).encode()
            self.send_response(code)
            self.send_header('Content-Type', ctype)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def _authorized(self):
            stored = app.config['settings'].get('ui_password_hash', '')
            if not stored:
                return True
            header = self.headers.get('Authorization', '')
            if header in auth_ok:
                return True
            try:
                kind, token = header.split(' ', 1)
                user, pw = base64.b64decode(token).decode().split(':', 1)
            except Exception:
                kind, pw = '', ''
            if kind.lower() == 'basic' and check_password(pw, stored):
                auth_ok.clear()
                auth_ok.add(header)
                return True
            self._send(401, {'error': 'Anmeldung erforderlich'},
                       extra={'WWW-Authenticate': 'Basic realm="Shelly Multi", charset="UTF-8"'})
            return False

        def do_GET(self):
            if not self._authorized():
                return
            path = self.path.split('?')[0]
            if path in ('/', '/index.html'):
                with open(UI_FILE, 'rb') as f:
                    self._send(200, f.read(), 'text/html; charset=utf-8')
            elif path == '/api/config':
                self._send(200, app.public_config())
            elif path == '/api/live':
                self._send(200, app.live())
            elif path == '/api/dbus-meters':
                self._send(200, [dict(d, text=describe_dbus_meter(d)) for d in scan_dbus_meters()])
            else:
                self._send(404, {'error': 'Nicht gefunden'})

        def do_POST(self):
            if not self._authorized():
                return
            # nur echte JSON-Anfragen der eigenen Seite annehmen (kein Formular von fremden Seiten)
            if 'application/json' not in self.headers.get('Content-Type', ''):
                return self._send(415, {'error': 'JSON erwartet'})
            try:
                length = int(self.headers.get('Content-Length', 0))
                if length > 200000:
                    raise ValueError('Anfrage zu groß')
                data = json.loads(self.rfile.read(length) or b'{}')
                path = self.path.split('?')[0]
                if path == '/api/config':
                    app.apply_config(data)
                    auth_ok.clear()
                    self._send(200, {'ok': True})
                elif path == '/api/probe':
                    if data.get('source') == 'dbus':
                        self._send(200, app.probe_dbus(data.get('service')))
                    else:
                        self._send(200, app.probe(data))
                elif path == '/api/upload-now':
                    if app.uploader is None:
                        raise ValueError('Übertragung ist nicht eingeschaltet (erst speichern)')
                    app.uploader.trigger()
                    self._send(200, {'ok': True})
                else:
                    self._send(404, {'error': 'Nicht gefunden'})
            except ValueError as e:
                self._send(400, {'error': str(e)})
            except Exception as e:
                log.exception('Fehler in der Weboberfläche')
                self._send(500, {'error': str(e)})

    return Handler


def start_http(app):
    port = app.config['settings']['http_port']
    if not port:
        return
    try:
        server = ThreadingHTTPServer(('0.0.0.0', port), make_handler(app))
    except OSError as e:
        log.critical('Weboberfläche: Port %d ist nicht verfügbar (%s). '
                     '"http_port" in config.json ändern.', port, e)
        return
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True, name='http').start()
    log.info('Weboberfläche läuft auf Port %d', port)


def main():
    logging.basicConfig(format='%(asctime)s %(levelname)s %(message)s', level=logging.INFO)
    log.info('dbus-voelk-mieterstrom %s startet', VERSION)
    tick_ms = 500

    if NO_DBUS:
        app = App()
        stop = threading.Event()
        app.quit = stop.set
        app.start_menu(lambda fn: fn())
        signal.signal(signal.SIGTERM, lambda *a: stop.set())
        start_http(app)
        n = 0
        try:
            while not stop.wait(tick_ms / 1000.0):
                app.tick()
                n += 1
                if n % 120 == 0:
                    app.save_state()
        except KeyboardInterrupt:
            pass
    else:
        from dbus.mainloop.glib import DBusGMainLoop, threads_init
        threads_init()  # Victron-Zaehler werden in eigenen Threads vom D-Bus gelesen
        DBusGMainLoop(set_as_default=True)
        app = App()
        loop = GLib.MainLoop()
        app.quit = lambda: GLib.idle_add(loop.quit)

        def defer(fn):
            def once():
                fn()
                return False
            GLib.idle_add(once)
        app.start_menu(defer)
        start_http(app)
        app.tick_ms = min(tick_ms, max(250, int(app.interval * 1000)))
        GLib.timeout_add(app.tick_ms, app.tick)
        GLib.timeout_add_seconds(600, app.save_state)
        for sig in (signal.SIGTERM, signal.SIGINT):
            GLib.unix_signal_add(GLib.PRIORITY_HIGH, sig, lambda *a: loop.quit() or False)
        loop.run()

    app.save_state()
    if app.uploader is not None:
        app.uploader.stop()
        app.uploader.flush()
    log.info('beendet')
    # Threads und D-Bus-Namen sauber loslassen; daemontools startet den Dienst neu
    os._exit(0)


if __name__ == '__main__':
    main()
