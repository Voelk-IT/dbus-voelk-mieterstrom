# -*- coding: utf-8 -*-
"""
Bedienung ueber das Menue des GX-Geraets.

Der Treiber stellt dafuer einen eigenen D-Bus-Dienst bereit
(com.victronenergy.voelkmieterstrom). Die Menueseiten (qml/) lesen und schreiben nur
dessen Pfade. Aenderungen landen zuerst in einer Arbeitskopie und werden erst
mit /Apply geprueft, gespeichert und uebernommen.

Das Menue der klassischen Oberflaeche kennt nur feste Listen, deshalb gibt es
eine feste Zahl von Plaetzen: 8 Shellys und 4 virtuelle Zaehler.

Unter /Upload liegt die Uebertragung der Zaehlerstaende an ein Portal.
"""

import copy
import logging
import threading

import upload

log = logging.getLogger('voelk-mieterstrom')

SERVICE_NAME = 'com.victronenergy.voelkmieterstrom'
METER_SLOTS = 8
VIRTUAL_SLOTS = 4
METER_ROLES = ['none', 'acload', 'pvinverter', 'grid']      # Wert im Menue = Index
VIRTUAL_ROLES = ['grid', 'pvinverter', 'acload']
MODES = ['three', 'single']
FAIL = ['invalid', 'partial']
REPORT_ROLES = ['none', 'grid', 'inverter', 'load']           # Abrechnungsrolle, Wert im Menue = Index


def empty_meter(slot):
    return {'id': '', 'name': '', 'host': '', 'source': 'shelly', 'service': '', 'serial': '', 'username': '', 'password': '', 'mode': 'three',
            'channel': 0, 'phase': 1, 'invert': False, 'enabled': True, 'report': 'none',
            'publish': {'role': 'none', 'instance': 50 + slot, 'position': 0}}


def empty_virtual(slot):
    return {'id': '', 'name': '', 'role': 'grid', 'instance': 40 + slot, 'position': 0,
            'on_fail': 'invalid', 'enabled': True, 'members': {}}


def _watts(value):
    return '%d W' % round(value)


class MenuControl:
    def __init__(self, app, backend, defer):
        """backend: Objekt mit add(path, value, writeable), __setitem__, __getitem__
        defer(fn): fuehrt fn im Hauptthread aus (GLib.idle_add)."""
        self.app = app
        self.b = backend
        self.defer = defer
        self.status = ''
        self.test_result = [''] * METER_SLOTS
        self.bus_meters = []          # Energiezaehler, die das GX-Geraet selbst kennt
        self._scan_age = 0
        self.rescan()
        self._load()
        self._register()
        self.refresh()

    # ----- Arbeitskopie <-> Konfiguration -------------------------------

    def _place(self, items, count, empty):
        """Eintraege der Konfiguration auf die festen Plaetze verteilen."""
        slots = [None] * count
        extras = []
        waiting = []
        for item in items:
            s = item.get('slot')
            if isinstance(s, int) and 0 <= s < count and slots[s] is None:
                slots[s] = item
            else:
                waiting.append(item)
        for item in waiting:
            free = [i for i, x in enumerate(slots) if x is None]
            if free:
                slots[free[0]] = item
            else:
                extras.append(item)  # mehr Eintraege als Plaetze: unveraendert mitfuehren
        return [copy.deepcopy(x) if x else empty(i) for i, x in enumerate(slots)], extras

    def _load(self):
        cfg = self.app.config
        self.meters, self.extra_meters = self._place(cfg['meters'], METER_SLOTS, empty_meter)
        virtuals, self.extra_virtuals = self._place(cfg['virtuals'], VIRTUAL_SLOTS, empty_virtual)
        slot_of = {m['id']: i for i, m in enumerate(self.meters) if m['id']}
        extra_ids = {m['id'] for m in self.extra_meters}
        self.virtuals = []
        for v in virtuals:
            if isinstance(v['members'], list):
                keep = [mem for mem in v['members'] if mem['meter'] in extra_ids]
                v['members'] = {slot_of[mem['meter']]: mem['factor'] for mem in v['members']
                                if mem['meter'] in slot_of}
                v['_extra_members'] = keep
            self.virtuals.append(v)
        self.interval = int(cfg['settings']['poll_interval_ms'])
        st = cfg['settings']
        self.upload = {'upload_enabled': bool(st.get('upload_enabled')),
                       'upload_url': str(st.get('upload_url') or ''),
                       'upload_customer': str(st.get('upload_customer') or ''),
                       'upload_interval_s': int(st.get('upload_interval_s') or 300)}
        self.saved = self.snapshot()

    def meter_used(self, i):
        m = self.meters[i]
        if m.get('source') == 'dbus':
            return bool(m.get('service'))
        return bool(m['host'].strip())

    def rescan(self):
        try:
            self.bus_meters = self.app.scan_dbus_meters()
        except Exception as e:
            log.warning('Suche nach Energiezählern am GX-Gerät fehlgeschlagen: %s', e)

    def _pick_of(self, m):
        for n, d in enumerate(self.bus_meters):
            if d['service'] == m.get('service') or (m.get('serial') and d['serial'] == m['serial']):
                return n + 1
        return 0

    def virtual_used(self, j):
        v = self.virtuals[j]
        return bool(v['name'].strip()) or any(self.meter_used(i) for i in v['members'])

    def _ids(self):
        taken = {m['id'] for m in self.meters + self.extra_meters if m['id']}
        taken |= {v['id'] for v in self.virtuals + self.extra_virtuals if v['id']}
        return taken

    def _new_id(self, prefix, slot):
        taken = self._ids()
        n = 0
        while True:
            cand = '%s%d%s' % (prefix, slot, '' if n == 0 else 'abcdefghij'[n - 1])
            if cand not in taken:
                return cand
            n += 1

    def snapshot(self):
        """Konfiguration, wie sie aus der Arbeitskopie entstehen wuerde."""
        meters, ids = [], {}
        for i, m in enumerate(self.meters):
            if not self.meter_used(i):
                continue
            if not m['id']:
                m['id'] = self._new_id('ms', i)
            ids[i] = m['id']
            out = copy.deepcopy(m)
            out['slot'] = i
            out['name'] = m['name'].strip() or 'Zähler %d' % (i + 1)
            out['host'] = m['host'].strip()
            meters.append(out)
        virtuals = []
        for j, v in enumerate(self.virtuals):
            if not self.virtual_used(j):
                continue
            if not v['id']:
                v['id'] = self._new_id('vs', j)
            out = {k: copy.deepcopy(val) for k, val in v.items() if not k.startswith('_') and k != 'members'}
            out['slot'] = j
            out['name'] = v['name'].strip() or 'Summenzähler %d' % (j + 1)
            out['members'] = [{'meter': ids[i], 'factor': f} for i, f in sorted(v['members'].items())
                              if i in ids] + list(v.get('_extra_members', []))
            virtuals.append(out)
        settings = dict(self.app.config['settings'])
        settings['poll_interval_ms'] = self.interval
        settings.update(self.upload)
        settings.pop('ui_password_hash', None)
        settings.pop('upload_key', None)
        return {'settings': settings, 'meters': meters + copy.deepcopy(self.extra_meters),
                'virtuals': virtuals + copy.deepcopy(self.extra_virtuals)}

    @property
    def dirty(self):
        return self.snapshot() != self.saved

    # ----- D-Bus-Pfade ---------------------------------------------------

    def _register(self):
        add = self.b.add
        add('/Status', '')
        add('/Dirty', 0)
        add('/Apply', 0, True)
        add('/Discard', 0, True)
        add('/Settings/PollIntervalMs', self.interval, True)
        add('/Upload/Enabled', 0, True)
        add('/Upload/Customer', '', True)
        add('/Upload/Url', '', True)
        add('/Upload/IntervalMin', 5, True)
        add('/Upload/SendNow', 0, True)
        add('/Upload/StatusText', '')
        add('/Upload/Summary', '')
        add('/Upload/PairingCode', '')
        add('/Upload/DeviceId', '')
        add('/MeterSlots', METER_SLOTS)
        add('/Bus/Count', 0)
        add('/Bus/List', '')
        add('/Bus/Rescan', 0, True)
        add('/VirtualSlots', VIRTUAL_SLOTS)
        for i in range(METER_SLOTS):
            p = '/Meters/%d/' % i
            for name, writeable in (('Used', False), ('Summary', False), ('StatusText', False),
                                    ('PasswordState', False), ('TestResult', False),
                                    ('Name', True), ('Host', True), ('Password', True), ('ClearPassword', True),
                                    ('Username', True), ('Mode', True), ('Channel', True), ('Phase', True),
                                    ('Invert', True), ('Enabled', True), ('Role', True), ('Instance', True),
                                    ('Report', True),
                                    ('Source', True), ('BusPick', True), ('BusText', False),
                                    ('Position', True), ('Test', True), ('Delete', True)):
                add(p + name, '' if name in ('Summary', 'StatusText', 'PasswordState', 'TestResult', 'Name',
                                              'Host', 'Password', 'Username', 'BusText') else 0, writeable)
        for j in range(VIRTUAL_SLOTS):
            p = '/Virtuals/%d/' % j
            for name, writeable in (('Used', False), ('Summary', False), ('StatusText', False),
                                    ('EnergyText', False), ('Name', True), ('Role', True), ('Instance', True),
                                    ('Position', True), ('OnFail', True), ('Enabled', True), ('Delete', True)):
                add(p + name, '' if name in ('Summary', 'StatusText', 'EnergyText', 'Name') else 0, writeable)
            for i in range(METER_SLOTS):
                add(p + 'Members/%d' % i, 0, True)

    def refresh(self):
        """Alle Pfade aus der Arbeitskopie und den Live-Werten neu setzen."""
        b = self.b
        saved_m = {m['slot']: m for m in self.saved['meters'] if m.get('slot') is not None}
        saved_v = {v['slot']: v for v in self.saved['virtuals'] if v.get('slot') is not None}
        now = self.snapshot()
        now_m = {m['slot']: m for m in now['meters'] if m.get('slot') is not None}
        now_v = {v['slot']: v for v in now['virtuals'] if v.get('slot') is not None}
        dirty = now != self.saved
        b['/Dirty'] = 1 if dirty else 0
        b['/Status'] = self.status or ('Noch nicht gespeichert: „Änderungen übernehmen“ drücken' if dirty else 'Bereit')
        b['/Settings/PollIntervalMs'] = self.interval
        b['/Apply'] = 0
        b['/Discard'] = 0
        info = self.app.upload_info()
        up = self.upload
        b['/Upload/Enabled'] = 1 if up['upload_enabled'] else 0
        b['/Upload/Customer'] = up['upload_customer']
        b['/Upload/Url'] = up['upload_url']
        b['/Upload/IntervalMin'] = max(1, up['upload_interval_s'] // 60)
        b['/Upload/SendNow'] = 0
        b['/Upload/PairingCode'] = info['code']
        b['/Upload/DeviceId'] = info['device']
        if {k: now['settings'].get(k) for k in up} != {k: self.saved['settings'].get(k) for k in up}:
            b['/Upload/Summary'] = 'geändert'
            b['/Upload/StatusText'] = 'Wird nach „Änderungen übernehmen“ aktiv'
        else:
            b['/Upload/Summary'] = 'aus' if not info['active'] else (
                'Fehler' if self.app.uploader.error else 'aktiv')
            b['/Upload/StatusText'] = info['status']
        self._scan_age += 1
        if self._scan_age >= 10:       # etwa alle zehn Sekunden neu suchen
            self._scan_age = 0
            self.rescan()
        b['/Bus/Count'] = len(self.bus_meters)
        b['/Bus/Rescan'] = 0
        b['/Bus/List'] = '\n'.join('%d: %s' % (n + 1, self.app.describe_dbus_meter(d))
                                   for n, d in enumerate(self.bus_meters)) or 'Kein Energiezähler am GX-Gerät gefunden'
        for i, m in enumerate(self.meters):
            p = '/Meters/%d/' % i
            used = self.meter_used(i)
            b[p + 'Used'] = 1 if used else 0
            is_bus = m.get('source') == 'dbus'
            pick = self._pick_of(m) if is_bus else 0
            b[p + 'Source'] = 1 if is_bus else 0
            b[p + 'BusPick'] = pick
            b[p + 'BusText'] = '' if not is_bus else (
                self.app.describe_dbus_meter(self.bus_meters[pick - 1]) if pick else (
                    'Gespeicherter Zähler ist gerade nicht angemeldet' if m.get('service')
                    else 'Noch keiner gewählt – unten die Nummer einstellen'))
            b[p + 'Name'] = m['name']
            b[p + 'Host'] = m['host']
            b[p + 'Username'] = m['username']
            b[p + 'Password'] = ''
            b[p + 'PasswordState'] = 'gesetzt' if m['password'] else 'keins'
            b[p + 'Mode'] = MODES.index(m['mode'])
            b[p + 'Channel'] = m['channel']
            b[p + 'Phase'] = m['phase']
            b[p + 'Invert'] = 1 if m['invert'] else 0
            b[p + 'Enabled'] = 1 if m['enabled'] else 0
            b[p + 'Role'] = METER_ROLES.index(m['publish']['role'])
            b[p + 'Report'] = REPORT_ROLES.index(m.get('report', 'none'))
            b[p + 'Instance'] = m['publish']['instance']
            b[p + 'Position'] = m['publish']['position']
            b[p + 'TestResult'] = self.test_result[i]
            for trigger in ('ClearPassword', 'Test', 'Delete'):
                b[p + trigger] = 0
            summary, text = 'frei', ''
            if used:
                rt = self.app.meters.get(m['id'])
                if now_m.get(i) != saved_m.get(i):
                    summary, text = 'geändert', 'Wird nach „Änderungen übernehmen“ aktiv'
                elif not m['enabled']:
                    summary, text = 'aus', 'Deaktiviert'
                elif rt is None:
                    summary, text = '--', ''
                else:
                    live = rt.live()
                    if live['online']:
                        summary = _watts(live['total'])
                        text = '%s: %s' % (live['model'] or 'Shelly', ', '.join(
                            'L%s %s' % (k, _watts(d['p'])) for k, d in sorted(live['phases'].items())))
                    else:
                        summary, text = 'offline', live['error'] or 'Keine Daten'
            b[p + 'Summary'] = summary
            b[p + 'StatusText'] = text
        for j, v in enumerate(self.virtuals):
            p = '/Virtuals/%d/' % j
            used = self.virtual_used(j)
            b[p + 'Used'] = 1 if used else 0
            b[p + 'Name'] = v['name']
            b[p + 'Role'] = VIRTUAL_ROLES.index(v['role'])
            b[p + 'Instance'] = v['instance']
            b[p + 'Position'] = v['position']
            b[p + 'OnFail'] = FAIL.index(v['on_fail'])
            b[p + 'Enabled'] = 1 if v['enabled'] else 0
            b[p + 'Delete'] = 0
            for i in range(METER_SLOTS):
                f = v['members'].get(i, 0)
                b[p + 'Members/%d' % i] = 0 if not f else (1 if f > 0 else 2)
            summary, text, energy = 'frei', '', ''
            if used:
                rt = self.app.virtuals.get(v['id'])
                if now_v.get(j) != saved_v.get(j):
                    summary, text = 'geändert', 'Wird nach „Änderungen übernehmen“ aktiv'
                elif not v['enabled']:
                    summary, text = 'aus', 'Deaktiviert'
                elif rt is not None:
                    live = rt.live()
                    energy = 'Bezug %.2f kWh, Einspeisung %.2f kWh' % (live['ef'], live['er'])
                    if live['valid']:
                        summary = _watts(live['total'])
                        text = ', '.join('L%s %s' % (k, _watts(d['p'])) for k, d in sorted(live['phases'].items()))
                        if live['missing']:
                            text += ' (ohne %s)' % ', '.join(live['missing'])
                    else:
                        summary = 'abgemeldet'
                        text = 'Keine Werte von: %s' % (', '.join(live['missing']) or '?')
            b[p + 'Summary'] = summary
            b[p + 'StatusText'] = text
            b[p + 'EnergyText'] = energy

    # ----- Schreibzugriffe aus dem Menue -------------------------------

    def on_write(self, path, value):
        """Wird vom D-Bus-Dienst bei SetValue gerufen. True = Wert annehmen.
        refresh() setzt danach alle Pfade auf den bereinigten Stand; Ausloeser
        wie /Apply fallen dabei auf 0 zurueck. Ein Passwort wird nie auf dem
        Bus abgelegt, deshalb wird dieser Schreibzugriff formal abgelehnt."""
        parts = path.strip('/').split('/')
        ok = True
        try:
            self._write(parts, value)
        except (ValueError, IndexError, KeyError, TypeError) as e:
            self.status = 'Eingabe abgelehnt: %s' % e
            ok = False
        self.defer(self.refresh)
        return ok and parts[-1] != 'Password'

    @staticmethod
    def _num(value, lo, hi):
        v = int(value)
        if not lo <= v <= hi:
            raise ValueError('Wert muss zwischen %d und %d liegen' % (lo, hi))
        return v

    def _write(self, parts, value):
        if parts[0] not in ('Apply',):
            self.status = ''
        if parts == ['Apply']:
            if int(value):
                self.apply()
        elif parts == ['Discard']:
            if int(value):
                self._load()
                self.test_result = [''] * METER_SLOTS
        elif parts == ['Bus', 'Rescan']:
            if int(value):
                self.rescan()
        elif parts == ['Settings', 'PollIntervalMs']:
            self.interval = self._num(value, 250, 60000)
        elif parts[0] == 'Upload':
            self._write_upload(parts[1], value)
        elif parts[0] == 'Meters':
            self._write_meter(int(parts[1]), parts[2], value)
        elif parts[0] == 'Virtuals':
            self._write_virtual(int(parts[1]), parts[2:], value)
        else:
            raise ValueError('unbekannter Pfad')

    def _write_upload(self, field, value):
        up = self.upload
        if field == 'Enabled':
            up['upload_enabled'] = bool(int(value))
        elif field == 'Customer':
            up['upload_customer'] = upload.check_customer(value)
        elif field == 'Url':
            up['upload_url'] = upload.check_url(value) or upload.DEFAULT_URL
        elif field == 'IntervalMin':
            up['upload_interval_s'] = self._num(value, 1, 60) * 60
        elif field == 'SendNow':
            if int(value):
                if self.app.uploader is None:
                    raise ValueError('Übertragung ist noch nicht aktiv (erst einschalten und speichern)')
                self.app.uploader.trigger()
                self.status = 'Übertragung angestoßen'
        else:
            raise ValueError('unbekanntes Feld')

    def _write_meter(self, i, field, value):
        m = self.meters[i]
        if field == 'Name':
            m['name'] = str(value)[:40]
        elif field == 'Host':
            m['host'] = str(value).strip()[:255]
        elif field == 'Source':
            m['source'] = 'dbus' if self._num(value, 0, 1) else 'shelly'
            if m['source'] == 'dbus':
                m['publish']['role'] = 'none'
                self.rescan()
                # gibt es nur einen freien Zaehler, ist die Wahl klar
                taken = {x.get('service') for x in self.meters if x is not m and x.get('source') == 'dbus'}
                free = [d for d in self.bus_meters if d['service'] not in taken]
                if not m.get('service') and len(free) == 1:
                    self._take(m, free[0])
        elif field == 'BusPick':
            n = self._num(value, 0, max(1, len(self.bus_meters)))
            if n == 0 or n > len(self.bus_meters):
                m['service'], m['serial'] = '', ''
            else:
                self._take(m, self.bus_meters[n - 1])
        elif field == 'Username':
            m['username'] = str(value).strip()[:64]
        elif field == 'Password':
            if str(value):
                m['password'] = str(value)[:128]
        elif field == 'ClearPassword':
            if int(value):
                m['password'] = ''
        elif field == 'Mode':
            m['mode'] = MODES[self._num(value, 0, 1)]
        elif field == 'Channel':
            m['channel'] = self._num(value, 0, 7)
        elif field == 'Phase':
            m['phase'] = self._num(value, 1, 3)
        elif field == 'Invert':
            m['invert'] = bool(int(value))
        elif field == 'Enabled':
            m['enabled'] = bool(int(value))
        elif field == 'Role':
            m['publish']['role'] = 'none' if m.get('source') == 'dbus' else METER_ROLES[self._num(value, 0, 3)]
        elif field == 'Report':
            m['report'] = REPORT_ROLES[self._num(value, 0, 3)]
        elif field == 'Instance':
            m['publish']['instance'] = self._num(value, 1, 255)
        elif field == 'Position':
            m['publish']['position'] = self._num(value, 0, 2)
        elif field == 'Delete':
            if int(value):
                self.meters[i] = empty_meter(i)
                self.test_result[i] = ''
                for v in self.virtuals:
                    v['members'].pop(i, None)
        elif field == 'Test':
            if int(value):
                self._test(i)
        else:
            raise ValueError('unbekanntes Feld')

    def _write_virtual(self, j, rest, value):
        v = self.virtuals[j]
        field = rest[0]
        if field == 'Name':
            fresh = not self.virtual_used(j)
            v['name'] = str(value)[:40]
            if fresh and v['name'].strip() and not v['members']:
                # neuer virtueller Zaehler: zunaechst alle eingetragenen Shellys addieren,
                # damit er nicht leer ist; auf der Seite laesst sich das aendern
                v['members'] = {i: 1 for i in range(METER_SLOTS) if self.meter_used(i)}
        elif field == 'Role':
            v['role'] = VIRTUAL_ROLES[self._num(value, 0, 2)]
        elif field == 'Instance':
            v['instance'] = self._num(value, 1, 255)
        elif field == 'Position':
            v['position'] = self._num(value, 0, 2)
        elif field == 'OnFail':
            v['on_fail'] = FAIL[self._num(value, 0, 1)]
        elif field == 'Enabled':
            v['enabled'] = bool(int(value))
        elif field == 'Members':
            i = self._num(rest[1], 0, METER_SLOTS - 1)
            choice = self._num(value, 0, 2)
            if choice == 0:
                v['members'].pop(i, None)
            else:
                v['members'][i] = 1 if choice == 1 else -1
        elif field == 'Delete':
            if int(value):
                self.virtuals[j] = empty_virtual(j)
        else:
            raise ValueError('unbekanntes Feld')

    def _take(self, m, d):
        m['service'], m['serial'] = d['service'], d['serial']
        if not m['name'].strip():
            m['name'] = (d['name'] or d['product'])[:40]
        if m.get('report', 'none') == 'none' and d['kind'] == 'grid':
            m['report'] = 'grid'

    def _test(self, i):
        m = self.meters[i]
        is_bus = m.get('source') == 'dbus'
        if not self.meter_used(i):
            self.test_result[i] = 'Zuerst einen Zähler wählen' if is_bus else 'Zuerst die IP-Adresse eintragen'
            return
        self.test_result[i] = 'Frage Zähler ab ...'
        data = {'host': m['host'].strip(), 'username': m['username'], 'password': m['password']}
        service = m.get('service')

        def run():
            try:
                if is_bus:
                    r = self.app.probe_dbus(service)
                    text = '%s: %s' % (r['model'], ', '.join('L%d %s' % (n, _watts(p)) for n, p in r['phases'].items()))
                    if r['forward_kwh'] is not None:
                        text += ', Zählerstand %.2f kWh' % r['forward_kwh']
                else:
                    r = self.app.probe(data)
                    text = '%s (Gen%s): %s' % (r['model'], r['gen'], ', '.join(
                        'Kanal %d %s' % (c['id'], _watts(c['p'])) for c in r['channels']))
            except Exception as e:
                text = 'Fehlgeschlagen: %s' % e

            def done():
                self.test_result[i] = text
                self.refresh()
            self.defer(done)

        threading.Thread(target=run, daemon=True, name='probe').start()

    def apply(self):
        if not self.dirty:
            self.status = 'Keine Änderungen'
            return
        try:
            self.app.apply_config(self.snapshot())
            self.status = 'Gespeichert, Dienst startet neu ...'
        except ValueError as e:
            self.status = 'Nicht gespeichert: %s' % e
            log.warning('Menü: %s', self.status)
