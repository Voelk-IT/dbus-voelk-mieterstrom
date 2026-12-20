# -*- coding: utf-8 -*-
"""
Uebertragung der Zaehlerstaende an ein Portal (z. B. fuer Mieterstrom).

Das GX-Geraet baut die Verbindung selbst nach aussen auf (HTTPS, POST). Es ist
also keine Portfreigabe und kein VPN noetig, das Geraet darf hinter jedem
Router stehen.

 * In festen Abstaenden wird fuer jeden Shelly mit einer Abrechnungsrolle ein
   Messpunkt gebildet (Leistung und Zaehlerstaende des Shelly in kWh).
 * Messpunkte, die nicht uebertragen werden konnten, bleiben in upload-queue.jsonl
   liegen und werden nachgeliefert, sobald das Portal wieder erreichbar ist.
 * Das Geraet weist sich mit einem selbst erzeugten Schluessel aus. Der Kunde
   tippt am GX-Geraet nur seine Kunden-ID ein und traegt den hier angezeigten
   Geraete-Code im Portal ein. Erst danach nimmt das Portal Daten an.

Sicherheit: Dieses Modul oeffnet keinen Port und nimmt keine Befehle entgegen.
Von der Antwort des Portals wird nur der Statuscode ausgewertet, Weiterleitungen
werden nicht verfolgt, und das Zertifikat des Portals wird immer geprueft. Im
Quelltext steht kein Geheimnis; der Schluessel liegt nur in config.json auf dem
Geraet und wird nirgends angezeigt.

Aufbau der Daten: siehe docs/UEBERTRAGUNG.md
"""

import collections
import hashlib
import itertools
import json
import logging
import os
import re
import secrets
import threading
import time
import uuid

import requests

log = logging.getLogger('voelk-mieterstrom')

DEFAULT_URL = 'https://mieterstrom.voelk-solar.de/api/v1/messwerte'
REPORT_ROLES = ('none', 'grid', 'inverter', 'load')
SCHEMA = 1

_CUSTOMER_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9\-]{0,23}$')
_URL_RE = re.compile(r'^(https?)://([A-Za-z0-9.\-]+|\[[0-9A-Fa-f:]+\])(:\d{1,5})?(/[^\s]*)?$')
_LOCAL = ('localhost', '127.0.0.1', '[::1]')


def check_url(value):
    """Gibt die bereinigte Adresse zurueck. Unverschluesseltes http ist nur zum
    Testen gegen den eigenen Rechner erlaubt, sonst ginge der Schluessel offen
    ueber die Leitung."""
    url = str(value or '').strip()
    if not url:
        return ''
    m = _URL_RE.match(url)
    if not m or len(url) > 200:
        raise ValueError('Portal-Adresse ist ungültig (https://...)')
    if m.group(1) == 'http' and m.group(2) not in _LOCAL:
        raise ValueError('Portal-Adresse muss mit https:// beginnen')
    return url


def check_customer(value):
    cid = str(value or '').strip()
    if cid and not _CUSTOMER_RE.match(cid):
        raise ValueError('Kunden-ID: nur Buchstaben, Ziffern und Bindestrich (höchstens 24 Zeichen)')
    return cid


def new_key():
    return secrets.token_hex(24)


def pairing_code(key):
    """Achtstelliger Code zum Vergleichen am Bildschirm, aus dem Schluessel
    abgeleitet. Das Portal bildet ihn auf dieselbe Weise."""
    if not key:
        return ''
    n = int(hashlib.sha256(key.encode()).hexdigest(), 16) % 100000000
    return '%04d-%04d' % (n // 10000, n % 10000)


def device_id():
    """Kennung des GX-Geraets (VRM-Portal-ID), sonst die MAC-Adresse."""
    for path in ('/data/venus/unique-id', '/etc/venus/unique-id'):
        try:
            with open(path) as f:
                value = re.sub(r'[^A-Za-z0-9]', '', f.read())[:32]
            if value:
                return value.lower()
        except OSError:
            pass
    return '%012x' % uuid.getnode()


def _error_text(e):
    if isinstance(e, requests.exceptions.SSLError):
        return 'Zertifikat des Portals nicht gültig (Uhrzeit des GX-Geräts prüfen)'
    if isinstance(e, requests.exceptions.Timeout):
        return 'Portal antwortet nicht'
    if isinstance(e, requests.exceptions.ConnectionError):
        return 'Portal nicht erreichbar (Internet?)'
    return str(e) or e.__class__.__name__


class Uploader(threading.Thread):
    BATCH = 200          # Messpunkte je Anfrage
    MAX_QUEUE = 10000    # etwa 5 Wochen bei 5 Minuten Abstand
    DROP = 500           # so viele der aeltesten verwerfen, wenn der Puffer voll ist
    RETRY = 60.0         # Sekunden bis zum naechsten Versuch nach einem Fehler
    MIN_TIME = 1704067200  # 1.1.2024 - davor ist die Uhr des Geraets nicht gestellt

    def __init__(self, meters, settings, queue_file, version='', clock=time.time, system=None):
        super().__init__(daemon=True, name='upload')
        self.meters = meters                      # {id: MeterRuntime}
        self._system = system
        self.url = settings['upload_url']
        self.customer = settings['upload_customer']
        self.key = settings['upload_key']
        self.interval = max(60, int(settings['upload_interval_s']))
        self.queue_file = queue_file
        self.version = version
        self.clock = clock
        self.device = device_id()
        self.code = pairing_code(self.key)
        self.session = requests.Session()
        self.queue = collections.deque()
        self._on_disk = 0        # so viele Messpunkte (die aeltesten) stehen in der Datei
        self._stale = False      # Datei enthaelt bereits uebertragene Messpunkte
        self._lock = threading.Lock()
        self._halt = threading.Event()
        self._wake = threading.Event()
        self._retry_at = 0.0
        self.error = ''
        self.last_ok = None
        self.sent = 0
        self._load()

    # ----- Puffer auf dem Datentraeger ---------------------------------

    def _load(self):
        try:
            with open(self.queue_file) as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        rec = json.loads(line)
                    except ValueError:
                        self._stale = True     # halbe Zeile nach Stromausfall
                        continue
                    if isinstance(rec, dict) and 'ts' in rec:
                        self.queue.append(rec)
        except OSError:
            return
        self._on_disk = len(self.queue)
        if self.queue:
            log.info('Übertragung: %d Messpunkte warten noch auf Nachlieferung', len(self.queue))

    def _sync_disk(self):
        """Datei auf den Stand des Puffers bringen. Solange alles sofort
        uebertragen wird, gibt es keine Datei und es wird nichts geschrieben."""
        try:
            if not self.queue:
                if self._on_disk or self._stale or os.path.exists(self.queue_file):
                    try:
                        os.remove(self.queue_file)
                    except FileNotFoundError:
                        pass
                self._on_disk, self._stale = 0, False
            elif self._stale:
                tmp = self.queue_file + '.tmp'
                with open(tmp, 'w') as f:
                    for rec in self.queue:
                        f.write(json.dumps(rec, separators=(',', ':')) + '\n')
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(tmp, self.queue_file)
                self._on_disk, self._stale = len(self.queue), False
            elif self._on_disk < len(self.queue):
                with open(self.queue_file, 'a') as f:
                    for rec in itertools.islice(self.queue, self._on_disk, None):
                        f.write(json.dumps(rec, separators=(',', ':')) + '\n')
                    f.flush()
                    os.fsync(f.fileno())
                self._on_disk = len(self.queue)
        except OSError as e:
            log.warning('Übertragung: Puffer konnte nicht gespeichert werden: %s', e)

    # ----- Messpunkt bilden ----------------------------------------------

    def sample(self, ts):
        entries = []
        for mid, m in self.meters.items():
            role = m.cfg.get('report', 'none')
            if role == 'none':
                continue
            ph = m.phases()
            entry = {'id': mid, 'name': m.cfg['name'], 'role': role, 'online': ph is not None}
            if ph:
                entry['power_w'] = round(sum(d['p'] for d in ph.values()), 1)
                # Zaehlerstand: das Summenregister des Zaehlers, wenn er eins hat
                ef, er = m.energy()
                entry['forward_kwh'] = None if ef is None else round(ef, 3)
                entry['reverse_kwh'] = None if er is None else round(er, 3)
                entry['phases'] = {
                    'L%d' % n: {'power_w': round(d['p'], 1), 'voltage_v': round(d['v'], 1),
                                'current_a': round(d['i'], 2),
                                'forward_kwh': None if d['ef'] is None else round(d['ef'], 3),
                                'reverse_kwh': None if d['er'] is None else round(d['er'], 3)}
                    for n, d in sorted(ph.items())}
            entries.append(entry)
        if not entries:
            return False
        with self._lock:
            record = {'ts': int(ts), 'meters': entries}
            # Anlagenwerte des GX-Geraets (Akku, PV, Netz, Verbrauch), wenn es welche hat
            if self._system is not None:
                try:
                    values = self._system()
                except Exception as e:
                    values = None
                    log.debug('Anlagenwerte nicht lesbar: %s', e)
                if values:
                    record['system'] = values
                # Erzeugungsquellen einzeln (MPPT-Laderegler, PV-Wechselrichter)
                try:
                    sources = self._system.sources() if hasattr(self._system, 'sources') else None
                except Exception as e:
                    sources = None
                    log.debug('Erzeugungsquellen nicht lesbar: %s', e)
                if sources:
                    record['sources'] = sources
            self.queue.append(record)
            if len(self.queue) > self.MAX_QUEUE:
                for _ in range(self.DROP):
                    self.queue.popleft()
                if self._on_disk:
                    self._on_disk = max(0, self._on_disk - self.DROP)
                    self._stale = True
                log.warning('Übertragung: Puffer voll, die ältesten %d Messpunkte wurden verworfen', self.DROP)
        return True

    # ----- Senden -----------------------------------------------------------

    def _post(self, records):
        body = {'schema': SCHEMA, 'customer': self.customer, 'device': self.device,
                'plugin': self.version, 'sent': int(self.clock()), 'records': records}
        # verify=True ausdruecklich: das Zertifikat wird immer geprueft. Keine
        # Weiterleitungen, damit der Schluessel nur an die eingestellte Adresse geht.
        return self.session.post(self.url, json=body, timeout=(10, 30), verify=True,
                                 allow_redirects=False, headers={
            'Authorization': 'Bearer ' + self.key,
            'User-Agent': 'dbus-voelk-mieterstrom/' + self.version})

    def send(self):
        """Uebertraegt den Puffer, die aeltesten Messpunkte zuerst. Ein Messpunkt
        wird erst entfernt, wenn das Portal ihn mit 2xx bestaetigt hat."""
        error = ''
        while True:
            with self._lock:
                batch = list(itertools.islice(self.queue, 0, self.BATCH))
            if not batch:
                break
            try:
                r = self._post(batch)
                code = r.status_code
            except requests.exceptions.RequestException as e:
                error = _error_text(e)
                break
            if 200 <= code < 300:
                with self._lock:
                    for _ in batch:
                        self.queue.popleft()
                    if self._on_disk:
                        self._on_disk = max(0, self._on_disk - len(batch))
                        self._stale = True
                self.sent += len(batch)
                self.last_ok = self.clock()
                continue
            if code in (401, 403):
                error = 'Noch nicht gekoppelt: Kunden-ID prüfen und im Portal den Geräte-Code %s eintragen' % self.code
            elif code == 404 or 300 <= code < 400:
                error = 'Portal-Adresse stimmt nicht (Antwort %d)' % code
            elif code == 429:
                error = 'Portal bremst (zu viele Anfragen), neuer Versuch folgt'
            else:
                error = 'Portal meldet Fehler %d' % code
            break
        if error and error != self.error:
            log.warning('Übertragung: %s - %d Messpunkte bleiben im Puffer', error, len(self.queue))
        elif self.error and not error:
            log.info('Übertragung: läuft wieder')
        self.error = error
        self._retry_at = time.monotonic() + self.RETRY if error else 0.0
        with self._lock:
            self._sync_disk()
        return not error

    # ----- Ablauf -----------------------------------------------------------

    def trigger(self):
        """Sofort einen Messpunkt bilden und uebertragen (Knopf im Menue)."""
        self._force = True
        self._wake.set()

    _force = False

    def stop(self):
        self._halt.set()
        self._wake.set()

    def _slot(self, now):
        return (int(now) // self.interval + 1) * self.interval

    def run(self):
        due = self._slot(self.clock())
        if self.queue:
            self._retry_at = time.monotonic() + 5
        while not self._halt.is_set():
            now = self.clock()
            if due - now > self.interval:       # Uhr wurde zurueckgestellt
                due = self._slot(now)
            self._wake.wait(min(5.0, max(0.2, due - now)))
            self._wake.clear()
            if self._halt.is_set():
                break
            forced, self._force = self._force, False
            now = self.clock()
            try:
                todo = forced
                if now >= due or forced:
                    if now < self.MIN_TIME:
                        self.error = 'Uhrzeit des GX-Geräts ist nicht gestellt'
                    else:
                        # bei einem verpassten Takt (Uhr vorgestellt) zaehlt der aktuelle
                        ts = now if forced or now - due >= self.interval else due
                        todo = self.sample(ts) or todo
                    if now >= due:
                        due = self._slot(now)
                if self.queue and (todo or (self._retry_at and time.monotonic() >= self._retry_at)):
                    self.send()
            except Exception:
                log.exception('Übertragung: unerwarteter Fehler')
                self._retry_at = time.monotonic() + self.RETRY

    def flush(self):
        """Beim Beenden: was noch im Speicher liegt, auf den Datentraeger."""
        with self._lock:
            self._sync_disk()

    def status(self):
        waiting = len(self.queue)
        if self.error:
            text = self.error
            if waiting:
                text += ' - %d Messpunkte warten' % waiting
            return text
        if self.last_ok:
            text = 'Zuletzt übertragen um %s' % time.strftime('%H:%M', time.localtime(self.last_ok))
            return text + (' - %d Messpunkte warten' % waiting if waiting else '')
        if not any(m.cfg.get('report', 'none') != 'none' for m in self.meters.values()):
            return 'Kein Shelly hat eine Abrechnungsrolle'
        return 'Wartet auf den ersten Messpunkt'
