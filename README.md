# dbus-voelk-mieterstrom

**Mieterstrom mit Victron Venus OS (Cerbo GX, Ekrano GX, Raspberry Pi): Shelly-Zähler
auslesen und die Zählerstände an das Mieterstrom-Portal von
[Völk-Solar](https://voelk-solar.de) übertragen.**

Der Treiber liest Shelly-Energiezähler im Netzwerk aus, gibt jedem eine
**Abrechnungsrolle** (Netzzähler, Wechselrichter-Ausgang, Verbraucher) und sendet die
Zählerstände verschlüsselt an das Portal, das daraus den Live-Verbrauch der Mieter und die
Abrechnung bildet. Das GX-Gerät baut die Verbindung selbst nach außen auf: keine
Portfreigabe, kein VPN. Gekoppelt wird mit einer Kunden-ID und einem Geräte-Code, siehe
[docs/UEBERTRAGUNG.md](docs/UEBERTRAGUNG.md).

Zusätzlich kann der Treiber die Shellys zu **virtuellen Zählern** zusammenrechnen, die im
GX-Gerät als Netzzähler, PV-Wechselrichter oder AC-Last erscheinen, damit das ESS regeln
kann.

> **Verhältnis zu `dbus-shelly-multi-smartmeter`:** Dieses Plugin enthält dessen
> Zählerfunktionen und zusätzlich die Übertragung an das Portal. Es hat eigene Namen
> (Dienst, Menüpunkt „Mieterstrom", Dateien) und stört eine vorhandene Installation des
> anderen Plugins nicht. Denselben Shelly sollte aber nur eines der beiden als Gerät im GX
> anmelden.
>
> Die Bildschirmfotos unten stammen vom Shelly-Plugin; der Menüpunkt heißt hier
> „Mieterstrom".

Der Treiber Eingerichtet wird alles direkt im Menü des GX-Geräts, in der
klassischen wie in der neuen Oberfläche. Es muss keine Datei von Hand bearbeitet werden,
IP-Adressen und Zuordnungen sind nirgends fest im Code hinterlegt.

![Geräteliste eines Cerbo GX mit dem virtuellen Shelly-Zähler](docs/gx-geraeteliste.png)

**Ausführliche Schritt-für-Schritt-Anleitung: [ANLEITUNG.md](ANLEITUNG.md)**

## Wofür ist das gut?

- Der Hausanschluss wird nicht an einer Stelle gemessen, sondern an mehreren
  (z. B. Haus und Nebengebäude, getrennte Unterverteilungen). Der virtuelle Zähler bildet
  daraus eine Summe je Phase: positiv bedeutet Bezug, negativ Einspeisung.
- Ein Messpunkt soll abgezogen statt addiert werden. Jeder Shelly geht mit `+` oder `−`
  in die Summe ein.
- Mehrere einphasige Shellys sollen zusammen einen dreiphasigen Zähler ergeben.
- Für Mieterstrom: Ein Shelly misst am Netzanschluss, ein zweiter hinter dem Wechselrichter.
  Das GX-Gerät sendet die Zählerstände an ein Portal, das daraus abrechnet.

## Funktionen

- Bis zu 8 Shellys und 4 virtuelle Zähler, einstellbar im GX-Menü
- „Verbindung testen“ zeigt Modell und Messkanäle des Shelly
- Abrechnungsrolle je Shelly und Übertragung der Zählerstände an ein Portal, mit Puffer
  und Nachlieferung bei Ausfall der Verbindung: [docs/UEBERTRAGUNG.md](docs/UEBERTRAGUNG.md)
- Unterstützte Geräte:
  - Gen2/Gen3 dreiphasig: Shelly Pro 3EM, Shelly 3EM-63
  - Gen2/Gen3 mit Einzelkanälen: Shelly Pro EM, Pro 3EM im Monophase-Profil
  - Gen1: Shelly 3EM, Shelly EM
- Virtuelle Zähler mit Rolle Netzzähler, PV-Wechselrichter oder AC-Last
- Vorzeichen je Shelly umkehrbar (Stromwandler verkehrt herum montiert)
- Jeder Shelly kann zusätzlich als eigenes Gerät im GX erscheinen
- Eigene kWh-Zählung der virtuellen Zähler (saldierend), übersteht Neustarts
- Passwortgeschützte Shellys (Digest bei Gen2/Gen3, Basic bei Gen1)
- Übersteht Firmware-Updates des GX-Geräts (`/data/rc.local`)

## Voraussetzungen

- Root-Zugang per SSH.
- Wo das Menü erscheint, hängt von Oberfläche und Firmware ab:

| Oberfläche | Menü | Touch-Display | Remote Console / VRM |
|---|---|---|---|
| Klassisch (gui-v1) | Einstellungen → Mieterstrom | ja | ja |
| Neu (gui-v2 bis 1.4.0, ab Venus OS v3.70~45) | Einstellungen → Integrationen → UI Plugins | ja | nein, Victron lädt Plugins dort nur am Gerät |
| Neu (gui-v2 ab 1.4.1) | Einstellungen → Integrationen → UI Plugins | ja | laut Victron ja |

Victron hat den Plugin-Weg der neuen Oberfläche mehrfach umgebaut und bezeichnet ihn noch
nicht als offiziell freigegeben. Deshalb liegen zwei Fassungen des Plugins bei; die
Oberfläche lädt die zu ihrer Version passende. Unabhängig von jeder Oberfläche und
Firmware funktioniert nur die optionale Weboberfläche weiter unten.

## Installation

Per SSH als `root` auf dem GX-Gerät:

```
wget https://github.com/Voelk-IT/dbus-voelk-mieterstrom/archive/refs/heads/main.zip -O /tmp/dbus-voelk-mieterstrom.zip
unzip -o /tmp/dbus-voelk-mieterstrom.zip -d /tmp
mkdir -p /data/dbus-voelk-mieterstrom
cp -r /tmp/dbus-voelk-mieterstrom-main/* /data/dbus-voelk-mieterstrom/
bash /data/dbus-voelk-mieterstrom/install.sh
rm -r /tmp/dbus-voelk-mieterstrom.zip /tmp/dbus-voelk-mieterstrom-main
```

Die Oberfläche des GX-Geräts startet dabei einmal neu. Danach gibt es in der klassischen
Oberfläche ganz unten in den Einstellungen den Punkt **Mieterstrom**, in der neuen
Oberfläche den Eintrag unter **Einstellungen → Integrationen → UI Plugins**.

Sehr neue Firmware verwaltet Plugins über Victrons App-Verwaltung (`vam`). Dafür liegt
das fertige Paket `dist/VoelkMieterstrom.gxa` bei: `vam add /data/dbus-voelk-mieterstrom/dist/VoelkMieterstrom.gxa`,
danach `vam enable VoelkMieterstrom`. Der Treiber selbst wird weiterhin mit `install.sh` eingerichtet.

Ein Update läuft genauso; die eigene Konfiguration (`config.json`, `state.json`) und noch
nicht übertragene Messpunkte (`upload-queue.jsonl`) bleiben erhalten. Anschließend `/data/dbus-voelk-mieterstrom/restart.sh` ausführen.

## Einrichtung im GX-Menü

Die klassische Oberfläche wählt einen Eintrag mit dem ersten Antippen aus und öffnet ihn
mit dem zweiten. In der neuen Oberfläche sind die Seiten gleich aufgebaut.

1. **Mieterstrom → Shelly 1**: IP-Adresse eintragen, „Verbindung testen“
   drücken, bei Bedarf Name, Messart und Vorzeichen einstellen.
2. **Virtueller Zähler 1**: Rolle wählen und für jeden Shelly festlegen, ob er addiert,
   abgezogen oder nicht berücksichtigt wird.
3. Zurück auf der ersten Seite **Änderungen übernehmen** drücken. Erst dann wird gespeichert;
   der Dienst startet neu und liefert rund zwei Sekunden keine Werte.

| Eintrag in den Einstellungen | Shelly-Seite mit Verbindungstest | Virtueller Zähler in der Geräteliste |
|---|---|---|
| ![Einstellungsmenü des GX-Geräts mit dem Eintrag Shelly-Zähler](docs/gx-einstellungen.png) | ![Seite eines Shelly mit Name, IP-Adresse und Ergebnis des Verbindungstests](docs/gx-shelly-seite.png) | ![Geräteliste mit dem virtuellen Zähler und seiner aktuellen Leistung](docs/gx-geraeteliste.png) |

*Aufnahmen aus der Remote Console eines Cerbo GX mit Venus OS v3.80~39 und einem Shelly 3EM.*

| Übersicht | Virtuellen Zähler zusammenstellen |
|---|---|
| ![Menü Shelly-Zähler mit virtuellen Zählern und Shellys](docs/gx-menue-uebersicht.png) | ![Menüseite eines virtuellen Zählers mit Auswahl der Shellys](docs/gx-menue-virtueller-zaehler.png) |

*Diese beiden Bilder sind Schemadarstellungen mit Beispieldaten, gekürzt und keine Aufnahmen
vom Gerät. Auf dem GX-Gerät wird die Liste gescrollt.*

Hinter jedem Eintrag steht der aktuelle Zustand: die Leistung in Watt, `frei`, `geändert`
(noch nicht übernommen), `aus`, `offline` oder `abgemeldet`.

## Verwendung mit ESS

Ein virtueller Zähler mit Rolle „Netzzähler“ kann als externer Zähler für ESS dienen
(ESS → Netzmessung → Externer Zähler). Dabei beachten:

- Antwortet ein Shelly länger als 5 Sekunden nicht, meldet sich der virtuelle Zähler vom
  D-Bus ab, so wie ein abgesteckter Victron-Zähler. Sobald alle Shellys wieder antworten,
  meldet er sich von selbst wieder an. Für ESS die Einstellung „Zähler abmelden“ beibehalten.
- Die Werte kommen per HTTP-Abfrage und sind langsamer als ein verkabelter Victron-Zähler.
  Für ESS ein Abfrageintervall von 500 ms einstellen und die Shellys möglichst per LAN anbinden.
- Das Verhalten der eigenen Anlage bei Zählerausfall vor dem Dauerbetrieb testen.
- Dies ist kein offiziell von Victron unterstützter Zähler und keine geeichte Messung.

## Betrieb

| Aufgabe | Befehl |
|---|---|
| Protokoll ansehen | `tail -f /var/log/dbus-voelk-mieterstrom/current \| tai64nlocal` |
| Dienst neu starten | `/data/dbus-voelk-mieterstrom/restart.sh` |
| Entfernen (stellt das Menü wieder her) | `/data/dbus-voelk-mieterstrom/uninstall.sh` |

Weitere Hinweise:

- Jede Geräte-Instanz darf im System nur einmal vorkommen. Vorbelegt sind 40 bis 43 für die
  virtuellen Zähler und 50 bis 57 für Shellys als eigenes Gerät.
- Der Menüpunkt wird in `PageSettings.qml` der Oberfläche eingetragen. Nach einem
  Firmware-Update trägt `install.sh` ihn beim nächsten Start von selbst wieder ein.
  Der Eintrag lädt die Seiten erst beim Öffnen, das übrige Einstellungsmenü hängt nicht
  von den Dateien dieses Treibers ab.
- Der Treiber stellt für das Menü den D-Bus-Dienst `com.victronenergy.voelkmieterstrom` bereit.
- Das Plugin der neuen Oberfläche wird über `/data/apps/enabled/dbus-voelk-mieterstrom` eingebunden.
  Die Quelltexte der Seiten liegen in `gui-v2-src/`. `python3 tools/pack-gui-v2.py <Version>`
  packt sie nach `gx-app/gui-v2/` und baut `dist/VoelkMieterstrom.gxa` neu (gleiches Format wie
  Victrons `gui-v2-plugin-compiler.py`, aber ohne Qt-Werkzeuge).
- Testbetrieb ohne Venus OS: `python3 dbus-voelk-mieterstrom.py --no-dbus`

## Optionale Weboberfläche

Zusätzlich zum GX-Menü gibt es eine Weboberfläche. Sie ist ab Werk ausgeschaltet und
funktioniert unabhängig von Oberfläche und Firmware-Version.
Zum Einschalten in `/data/dbus-voelk-mieterstrom/config.json` unter `settings` den Wert
`"http_port": 8088` setzen und den Dienst neu starten, dann `http://<IP des GX-Geräts>:8088`
öffnen. Ohne dort gesetztes Passwort kann jeder im Netzwerk die Seite bedienen.

![Weboberfläche mit zwei virtuellen Zählern und drei Shellys](docs/uebersicht.png)

*Weboberfläche mit Beispieldaten.*

| Shelly hinzufügen | Virtuellen Zähler zusammenstellen |
|---|---|
| ![Dialog zum Hinzufügen eines Shelly mit Verbindungstest](docs/shelly-hinzufuegen.png) | ![Dialog für einen virtuellen Zähler mit Auswahl der Shellys und Vorzeichen](docs/virtueller-zaehler.png) |

## Victron-Energiezähler und geeichte Zähler (MID)

Ab Version 1.1 kann ein Zähler statt eines Shelly auch ein Energiezähler sein, den das GX-Gerät
schon selbst führt: Victron VM-3P75CT, Carlo Gavazzi EM24, ET340 und EM540, ABB und Eastron über
Modbus und alles andere, das als Netzzähler, AC-Last oder PV-Wechselrichter in der Geräteliste steht.

Auf der Seite eines Zählers „Zählerart“ auf „Victron-Energiezähler“ stellen und die Nummer aus der
Liste „Gefundene Zähler“ einstellen. Das Plugin liest diesen Zähler nur – es ändert nichts an ihm und
meldet ihn nicht ein zweites Mal an. Übertragen wird das Summenregister des Zählers (saldierend, wie
es der Zähler selbst anzeigt). Wechselt der Zähler den Anschluss, findet ihn das Plugin über die
Seriennummer wieder.

Zum Ausprobieren ohne Zähler: `python3 tools/dbus-meter-simulator.py --watt 600` meldet einen
simulierten Zähler am GX-Gerät an, bis das Programm beendet wird.

Geprüft am Cerbo GX (Venus OS 3.80) mit diesem simulierten Zähler; mit einem echten VM-3P75CT oder
EM24 noch nicht.

## Anlagenwerte

Ab Version 1.2 überträgt das Plugin mit jedem Messpunkt auch, was das GX-Gerät über seine Anlage weiß:
Ladezustand, Leistung und Spannung des Akkus, PV-Leistung, Netzleistung und Verbrauch. Die Werte werden
nur gelesen (`com.victronenergy.system`). Was eine Anlage nicht hat, wird nicht gesendet. Eine
VRM-Verbindung braucht das Portal dafür nicht.

## Wallbox

Eine Victron EV Charging Station am GX-Gerät lässt sich wie ein Victron-Zähler auswählen
(Zählerart „Victron-Zähler am GX“, sie erscheint in der Liste als „Wallbox“). Ihr eingebauter Zähler
liefert Leistung und geladene Kilowattstunden. Für Wallboxen anderer Hersteller reicht ein Shelly in
der Zuleitung. Im Portal wird der Zähler dem Mieter zugeordnet und als „Wallbox / Unterzähler“
markiert; abgerechnet wird dann alles, was er misst, zum Wallbox-Preis der Anlage.

## PV-Ertrag je Quelle

Ab Version 1.3 meldet das Plugin jede Erzeugungsquelle am GX-Gerät einzeln: jeden MPPT-Laderegler
und jeden PV-Wechselrichter, mit Name, aktueller Leistung und Ertragszähler. Das Portal bildet
daraus den Ertrag je Tag und Quelle. Bei Ladereglern mit mehreren Eingängen wird zusätzlich die
Leistung je Eingang gemeldet; der Ertragszähler gilt für das ganze Gerät.

## Testen ohne zweiten Shelly

`tools/shelly-simulator.py` spielt auf dem GX-Gerät einen Shelly Pro 3EM nach, mit dem
Verbrauch einer Wohnung und einem Zählerstand, der wie bei einem echten Zähler hochläuft.
Damit lässt sich zum Beispiel der Zähler eines Mieters simulieren:

```
setsid nohup python3 /data/dbus-voelk-mieterstrom/tools/shelly-simulator.py >/var/log/shelly-simulator.log 2>&1 &
```

Im Menü als Shelly mit der Adresse `127.0.0.1:8930` eintragen. Eine feste Leistung setzt
`wget -qO- "http://127.0.0.1:8930/sim?power=2000"`, zurück auf automatisch geht es mit
`power=auto`. Nach einem Neustart des GX-Geräts muss der Simulator neu gestartet werden.
Die Werte sind erfunden und nur zum Testen gedacht.

## Stand

- **Auf einem GX-Gerät gelaufen (als Shelly-Plugin, vor der Umbenennung):** Venus OS v3.80~39 mit der klassischen Oberfläche und einem
  Shelly 3EM (Gen1). Menü, Verbindungstest, Speichern und der virtuelle Zähler in der
  Geräteliste funktionieren dort.
- **Mit simulierten Shellys geprüft:** Gen2/Gen3-Geräte (Pro 3EM, Pro EM), Ausfall und Rückkehr
  eines Shelly, kWh-Zählung, mit Victrons `velib_python` auf einem Test-D-Bus.
- **Gegen das Mieterstrom-Portal geprüft (1.0.0):** Kopplung, Übertragung, Ablehnung durch das Portal,
  Ausfall der Verbindung, Puffer, Neustart des Dienstes und Nachlieferung.
- **Auf einem Cerbo GX gelaufen (Venus OS v3.80~39, 19.12.2026):** Installation neben dem
  Shelly-Plugin, Dienst und Menüeintrag, Auslesen eines Shelly, Einschalten der Übertragung
  über die Menüwerte, HTTPS-Verbindung zum Portal und Puffern der Messpunkte. Die Seiten
  selbst hat dabei noch niemand am Bildschirm durchgeklickt.
- **Noch nicht auf einem Gerät gelaufen:** das Plugin der neuen Oberfläche (gui-v2) und das
  Verhalten zusammen mit ESS.

Rückmeldungen aus echten Anlagen sind willkommen, am besten als Issue.

## Lizenz und Haftung

[MIT-Lizenz](LICENSE): Jeder darf die Software kostenlos nutzen, verändern und weitergeben,
auch gewerblich. Einzige Bedingung ist, dass der Lizenz- und Urheberhinweis erhalten bleibt.

Die Nutzung erfolgt auf eigene Verantwortung, ohne Gewährleistung. Arbeiten an elektrischen
Anlagen gehören in die Hände einer Elektrofachkraft.

Dieses Projekt steht in keiner Verbindung zu Victron Energy oder Shelly. Die Idee geht auf
[dbus-shelly-pro-3em-smartmeter](https://github.com/funkmaster86/dbus-shelly-pro-3em-smartmeter)
und [dbus-shelly-3em-smartmeter](https://github.com/fabian-lauer/dbus-shelly-3em-smartmeter) zurück.
