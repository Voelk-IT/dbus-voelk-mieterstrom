# Anleitung: Mieterstrom-Plugin am Victron GX-Gerät einrichten

> Die Bildschirmfotos stammen vom Shelly-Plugin, aus dem die Zählerfunktionen übernommen
> sind. Der Menüpunkt heißt hier **Mieterstrom**.

Diese Anleitung führt Schritt für Schritt von der Installation bis zum fertigen
virtuellen Zähler in der Geräteliste. Sie gilt für `dbus-voelk-mieterstrom` ab Version 1.3.3
auf einem Cerbo GX, Ekrano GX oder einem anderen Gerät mit Venus OS.

Die Bedienung ist für die klassische Oberfläche beschrieben (Touch-Display, Remote Console,
VRM). Abweichungen der neuen Oberfläche stehen in [Abschnitt 8](#8-neue-oberfläche-gui-v2).

## Inhalt

1. [Was du brauchst](#1-was-du-brauchst)
2. [SSH-Zugang am GX-Gerät einschalten](#2-ssh-zugang-am-gx-gerät-einschalten)
3. [Installieren](#3-installieren)
4. [Shelly eintragen](#4-shelly-eintragen)
5. [Virtuellen Zähler anlegen](#5-virtuellen-zähler-anlegen)
6. [Speichern und prüfen](#6-speichern-und-prüfen)
7. [Typische Aufbauten](#7-typische-aufbauten)
8. [Neue Oberfläche (gui-v2)](#8-neue-oberfläche-gui-v2)
9. [Verwendung mit ESS](#9-verwendung-mit-ess)
10. [Update und Deinstallation](#10-update-und-deinstallation)
11. [Fehlersuche](#11-fehlersuche)

## 1. Was du brauchst

- Ein GX-Gerät mit Venus OS, das im Netzwerk erreichbar ist und Internetzugang hat
  (für den Download von GitHub).
- Einen oder mehrere Shelly-Energiezähler im selben Netzwerk:
  - Gen2/Gen3 dreiphasig: Shelly Pro 3EM, Shelly 3EM-63
  - Gen2/Gen3 mit Einzelkanälen: Shelly Pro EM, Pro 3EM im Monophase-Profil
  - Gen1: Shelly 3EM, Shelly EM
- Für jeden Shelly eine **feste IP-Adresse**. Stelle sie im Shelly selbst ein oder reserviere
  sie im Router (DHCP-Reservierung). Wechselt die Adresse später, findet der Treiber den
  Shelly nicht mehr.
- Einen Rechner mit SSH-Programm: unter Windows 10/11, macOS und Linux reicht das Terminal
  mit dem Befehl `ssh`, alternativ PuTTY.

## 2. SSH-Zugang am GX-Gerät einschalten

Die Installation läuft per SSH als Benutzer `root`. Der Zugang ist ab Werk ausgeschaltet.
Victron beschreibt das Einschalten hier:
<https://www.victronenergy.com/live/ccgx:root_access>

Kurzfassung für die klassische Oberfläche (die Bezeichnungen können je nach Firmware und
Sprache leicht abweichen, maßgeblich ist Victrons Anleitung):

1. **Einstellungen → Allgemein → Zugriffsebene** auf „Benutzer & Installateur" stellen
   (Passwort laut Victron-Anleitung).
2. Die Zeile „Zugriffsebene" markieren und die Pfeiltaste nach rechts etwa fünf Sekunden
   gedrückt halten, bis „Superuser" erscheint.
3. **Root-Passwort festlegen** wählen und ein eigenes, sicheres Passwort vergeben.
4. **SSH im LAN** einschalten.

Die IP-Adresse des GX-Geräts steht unter **Einstellungen → Ethernet** bzw. **WLAN**.

## 3. Installieren

Am Rechner ein Terminal öffnen und verbinden (IP-Adresse anpassen):

```
ssh root@192.168.1.10
```

Dann auf dem GX-Gerät diese Befehle ausführen:

```
wget https://github.com/Voelk-IT/dbus-voelk-mieterstrom/archive/refs/heads/main.zip -O /tmp/dbus-voelk-mieterstrom.zip
unzip -o /tmp/dbus-voelk-mieterstrom.zip -d /tmp
mkdir -p /data/dbus-voelk-mieterstrom
cp -r /tmp/dbus-voelk-mieterstrom-main/* /data/dbus-voelk-mieterstrom/
bash /data/dbus-voelk-mieterstrom/install.sh
rm -r /tmp/dbus-voelk-mieterstrom.zip /tmp/dbus-voelk-mieterstrom-main
```

`install.sh` meldet am Ende:

```
Klassische Oberflaeche: Einstellungen -> Shelly-Zaehler (ganz unten)
Neue Oberflaeche: Einstellungen -> Integrationen -> UI Plugins -> Shelly-Zaehler
Installiert.
```

Die Oberfläche des GX-Geräts startet dabei einmal neu; das Display ist dafür einige Sekunden
dunkel oder zeigt das Startbild.

**Prüfen, ob der Dienst läuft:**

```
svstat /service/dbus-voelk-mieterstrom
dbus -y com.victronenergy.voelkmieterstrom /Status GetValue
```

Erwartet wird `up (pid ...)` und `'Bereit'`.

Was die Installation auf dem Gerät anlegt:

| Was | Wo |
|---|---|
| Treiber, Konfiguration (`config.json`), Zählerstände (`state.json`) | `/data/dbus-voelk-mieterstrom/` |
| Dienst | `/service/dbus-voelk-mieterstrom` |
| Protokoll | `/var/log/dbus-voelk-mieterstrom/current` |
| Menüseiten der klassischen Oberfläche | `/opt/victronenergy/gui/qml/Page*Shelly*.qml`, ein Eintrag in `PageSettings.qml` |
| Plugin der neuen Oberfläche | `/data/apps/enabled/dbus-voelk-mieterstrom` |
| Autostart nach Firmware-Updates | eine Zeile in `/data/rc.local` |

## 4. Shelly eintragen

1. Am GX-Gerät **Einstellungen** öffnen und ganz nach unten scrollen.
2. Den Eintrag **Mieterstrom** markieren und **Öffnen** drücken.

   ![Einstellungsmenü mit dem Eintrag Shelly-Zähler](docs/gx-einstellungen.png)

   In der klassischen Oberfläche markiert das erste Antippen eine Zeile, das zweite löst
   sie aus. Das gilt für alle Schaltflächen und Einträge in diesem Menü.
3. Unter der Überschrift „Shelly-Zähler" den ersten freien Platz öffnen, z. B. **Shelly 1**.
   Es gibt acht Plätze.
4. Auf der Shelly-Seite einstellen:

| Feld | Bedeutung |
|---|---|
| **Name** | Frei wählbar, z. B. „Hausanschluss". Erscheint im Menü und, falls gewünscht, in der Geräteliste. |
| **IP-Adresse oder Hostname** | Die feste Adresse des Shelly, z. B. `192.168.1.50`. |
| **Verbindung testen** | Fragt den Shelly sofort ab. Darunter erscheinen Modell und aktuelle Leistung je Kanal, z. B. `SHEM-3 (Gen1): Kanal 0 113 W, Kanal 1 -128 W, Kanal 2 168 W`. |
| **Messart** | „Dreiphasig": Kanäle A, B, C werden zu L1, L2, L3. „Einzelner Kanal": nur ein Kanal wird verwendet und einer Phase zugeordnet. |
| **Kanal am Shelly** / **Liegt auf Phase** | Nur bei „Einzelner Kanal". Für jeden weiteren Kanal desselben Shelly einen eigenen Platz anlegen. |
| **Vorzeichen umkehren** | Einschalten, wenn der Stromwandler verkehrt herum sitzt und Bezug als negative Leistung erscheint. |
| **Aktiv** | Ausschalten, um den Shelly vorübergehend nicht abzufragen. |
| **Als eigenes Gerät anzeigen** | „Nein": Der Shelly liefert nur Werte für virtuelle Zähler. Sonst erscheint er zusätzlich selbst als AC-Last, PV-Wechselrichter oder Netzzähler in der Geräteliste. |
| **Geräte-Instanz** | Nur bei eigenem Gerät. Muss im System eindeutig sein. |
| **Passwort** | Nur ausfüllen, wenn am Shelly ein Passwort gesetzt ist. Das Feld zeigt das Passwort nie an; in Klammern steht „gesetzt" oder „keins". |
| **Benutzer** | Nur bei älteren Gen1-Shellys mit eigenem Benutzernamen. |
| **Diesen Shelly entfernen** | Leert den Platz und nimmt den Shelly aus allen virtuellen Zählern. |

5. **Verbindung testen** drücken. Erst weitermachen, wenn dort Werte stehen.

   ![Shelly-Seite mit Ergebnis des Verbindungstests](docs/gx-shelly-seite.png)

**Vorzeichen prüfen:** Schalte einen größeren Verbraucher ein. Steigt die angezeigte Leistung,
ist die Richtung richtig (positiv = Bezug). Fällt sie, „Vorzeichen umkehren" einschalten.

Der Shelly ist jetzt eingetragen, aber noch nicht aktiv. In der Übersicht steht `geändert`
dahinter, bis gespeichert wurde ([Abschnitt 6](#6-speichern-und-prüfen)).

## 5. Virtuellen Zähler anlegen

Ein virtueller Zähler ist das, was das GX-Gerät am Ende als Gerät sieht: die Summe aus einem
oder mehreren Shellys.

1. Zurück zur Seite „Mieterstrom" und unter „Virtuelle Zähler" den ersten freien Platz
   öffnen, z. B. **Virtueller Zähler 1**. Es gibt vier Plätze.
2. Einstellen:

| Feld | Bedeutung |
|---|---|
| **Name** | Z. B. „Netz gesamt". Mit der Namensvergabe werden alle eingetragenen Shellys zunächst auf „+ addieren" gestellt. |
| **Erscheint im GX als** | „Netzzähler" für den Netzanschluss, „PV-Wechselrichter" für eine PV-Erzeugung, „AC-Last" für einen Verbraucher. |
| **Je Shelly eine Zeile** | „+ addieren": geht in die Summe ein. „- abziehen": wird von der Summe abgezogen. „Nicht enthalten": bleibt außen vor. |
| **Geräte-Instanz** | Vorbelegt mit 40 bis 43. Nur ändern, wenn die Nummer im System schon vergeben ist. |
| **Position** | Nur bei „PV-Wechselrichter": an welchem Anschluss des Wechselrichters die PV-Anlage hängt. |
| **Wenn ein Shelly ausfällt** | „Zähler abmelden (für ESS)": Der virtuelle Zähler verschwindet, bis alle Shellys wieder antworten. „Mit den übrigen weiterrechnen": Die Summe wird ohne den ausgefallenen Shelly gebildet. |
| **Aktiv** | Ausschalten, um den Zähler vorübergehend abzumelden. |

Gerechnet wird je Phase. Eine positive Summe bedeutet Bezug, eine negative Einspeisung.
Ein virtueller Zähler braucht mindestens einen Shelly, sonst lässt er sich nicht speichern.

## 6. Speichern und prüfen

1. Zurück auf die erste Seite „Mieterstrom". Ganz oben steht jetzt
   `Noch nicht gespeichert: „Änderungen übernehmen" drücken`.
2. **Änderungen übernehmen → Speichern** drücken.
3. Der Dienst startet neu. Nach etwa zwei Sekunden steht in der Statuszeile wieder `Bereit`.

Stimmt etwas nicht, bleibt alles ungespeichert und die Statuszeile nennt den Grund,
z. B. `Nicht gespeichert: „Netz gesamt" hat keinen Shelly ...` oder
`Geräte-Instanz 40 ist doppelt vergeben`.

Mit **Änderungen verwerfen** setzt du alle noch nicht gespeicherten Eingaben zurück.

**Was hinter den Einträgen steht:**

| Anzeige | Bedeutung |
|---|---|
| `-13 W` (eine Zahl) | Aktuelle Summenleistung. Alles in Ordnung. |
| `frei` | Platz ist nicht belegt. |
| `geändert` | Eingetragen oder geändert, aber noch nicht gespeichert. |
| `aus` | „Aktiv" ist ausgeschaltet. |
| `offline` | Der Shelly antwortet nicht. Auf seiner Seite steht der Grund. |
| `abgemeldet` | Virtueller Zähler ohne gültige Werte, weil ein Shelly fehlt. |

**In der Geräteliste prüfen:** Zurück zur Startseite der Oberfläche (Device List). Dort steht
der virtuelle Zähler mit seinem Namen und der aktuellen Leistung. Ein Netzzähler erscheint
in der Regel außerdem in der Übersicht als Netz-Kachel.

![Geräteliste mit dem virtuellen Zähler „Zaehler" und -13 W](docs/gx-geraeteliste.png)

## 7. Typische Aufbauten

> **Mieterstrom / Abrechnung:** Soll das GX-Gerät Zählerstände an ein Portal senden,
> bekommt jeder betroffene Shelly eine „Abrechnungsrolle (Portal)", und unter
> „Übertragung an Portal" wird die Kunden-ID eingetragen. Alles dazu steht in
> [docs/UEBERTRAGUNG.md](docs/UEBERTRAGUNG.md).

**Ein Shelly als Netzzähler**

- Shelly 1: IP eintragen, Messart „Dreiphasig".
- Virtueller Zähler 1: Rolle „Netzzähler", Shelly 1 „+ addieren".

Alternativ ohne virtuellen Zähler: auf der Shelly-Seite „Als eigenes Gerät anzeigen" auf
„Netzzähler" stellen.

**Zwei Messpunkte bilden zusammen den Netzanschluss** (Haus und Nebengebäude)

- Shelly 1 „Hausanschluss", Shelly 2 „Nebengebäude".
- Virtueller Zähler 1 „Netz gesamt": Rolle „Netzzähler", beide „+ addieren".

**Einen Messpunkt herausrechnen** (Nebengebäude ohne dessen PV-Anlage)

- Shelly 2 „Nebengebäude", Shelly 3 „PV Garage".
- Virtueller Zähler 2: Rolle „AC-Last", Shelly 2 „+ addieren", Shelly 3 „- abziehen".

**Drei einphasige Messungen ergeben einen dreiphasigen Zähler** (Shelly Pro EM oder drei Shelly EM)

- Je Kanal ein Platz: Messart „Einzelner Kanal", passenden Kanal wählen und L1, L2 oder L3
  zuordnen.
- Virtueller Zähler: alle drei „+ addieren".

## 8. Neue Oberfläche (gui-v2)

In der neuen Oberfläche liegt das Menü unter
**Einstellungen → Integrationen → UI Plugins**. Die Seiten haben dieselben Felder.

- Bis gui-v2 1.4.0 (z. B. Venus OS v3.80) lädt Victron Plugins nur am Touch-Display des
  Geräts, nicht in der Remote Console im Browser und nicht über VRM.
- Ab gui-v2 1.4.1 sollen Plugins laut Victron auch im Browser erscheinen.
- Sehr neue Firmware verwaltet Plugins über Victrons App-Verwaltung. Dafür liegt das Paket
  `dist/VoelkMieterstrom.gxa` bei:

  ```
  vam add /data/dbus-voelk-mieterstrom/dist/VoelkMieterstrom.gxa
  vam enable VoelkMieterstrom
  ```

Das Plugin der neuen Oberfläche ist bisher nur mit Victrons Compiler übersetzt und noch nicht
auf einem Gerät gelaufen. Wer das Menü dort nicht findet, kann die klassische Oberfläche
oder die optionale Weboberfläche verwenden (siehe README).

## 9. Verwendung mit ESS

Ein virtueller Zähler mit Rolle „Netzzähler" kann als externer Zähler für ESS dienen:
in den ESS-Einstellungen die Netzmessung auf „Externer Zähler" stellen.

Vorher beachten:

- **Phasen:** L1, L2 und L3 des virtuellen Zählers müssen zu den Phasen der Wechselrichter passen.
- **Ausfall:** „Wenn ein Shelly ausfällt" auf „Zähler abmelden (für ESS)" lassen. Antwortet ein
  Shelly länger als fünf Sekunden nicht, verschwindet der Zähler wie ein abgesteckter
  Victron-Zähler. Mit „weiterrechnen" würde ESS auf eine falsche Summe regeln.
- **Geschwindigkeit:** Abfrageintervall auf 500 ms stellen (erste Seite, ganz unten) und die
  Shellys möglichst per LAN anbinden. Die Regelung ist träger als mit einem verkabelten
  Victron-Zähler.
- **Testen:** Vor dem Dauerbetrieb einen Shelly vom Netz trennen und beobachten, wie die
  Anlage reagiert.
- **Speichern im Betrieb:** Jedes „Änderungen übernehmen" nimmt den Zähler für rund zwei
  Sekunden weg.

Dies ist kein offiziell von Victron unterstützter Zähler und keine geeichte Messung. Das
Zusammenspiel mit ESS ist bisher nicht an einer Anlage getestet.

## 10. Update und Deinstallation

**Update:** dieselben Befehle wie bei der Installation, danach den Dienst neu starten:

```
wget https://github.com/Voelk-IT/dbus-voelk-mieterstrom/archive/refs/heads/main.zip -O /tmp/dbus-voelk-mieterstrom.zip
unzip -o /tmp/dbus-voelk-mieterstrom.zip -d /tmp
cp -r /tmp/dbus-voelk-mieterstrom-main/* /data/dbus-voelk-mieterstrom/
bash /data/dbus-voelk-mieterstrom/install.sh
/data/dbus-voelk-mieterstrom/restart.sh
rm -r /tmp/dbus-voelk-mieterstrom.zip /tmp/dbus-voelk-mieterstrom-main
```

Eingetragene Shellys, virtuelle Zähler und Zählerstände bleiben erhalten.

**Firmware-Update des GX-Geräts:** Es überschreibt den Menüeintrag. Beim nächsten Start
trägt `install.sh` ihn über `/data/rc.local` von selbst wieder ein.

**Deinstallation:**

```
/data/dbus-voelk-mieterstrom/uninstall.sh
rm -r /data/dbus-voelk-mieterstrom
```

`uninstall.sh` stoppt den Dienst, entfernt den Menüeintrag und stellt das Einstellungsmenü
wieder her. Der zweite Befehl löscht auch Konfiguration und Zählerstände.

## 11. Fehlersuche

**Protokoll des Treibers ansehen:**

```
tail -n 40 /var/log/dbus-voelk-mieterstrom/current | tai64nlocal
```

**Protokoll der Oberfläche ansehen:**

```
tail -n 40 /var/log/start-gui/current | tai64nlocal
```

| Problem | Ursache und Lösung |
|---|---|
| Der Eintrag „Mieterstrom" fehlt in den Einstellungen | `bash /data/dbus-voelk-mieterstrom/install.sh` erneut ausführen. Bei der neuen Oberfläche unter Integrationen → UI Plugins nachsehen. |
| „Öffnen" bewirkt nichts | Die Oberfläche lehnt die Seite ab. Im Protokoll der Oberfläche steht die Datei mit Zeilennummer. Auf den aktuellen Stand aktualisieren ([Abschnitt 10](#10-update-und-deinstallation)); bleibt es dabei, die Meldung als Issue melden. |
| Statuszeile: „Der Dienst dbus-voelk-mieterstrom läuft nicht." | `svstat /service/dbus-voelk-mieterstrom` prüfen, Protokoll des Treibers ansehen, `/data/dbus-voelk-mieterstrom/restart.sh` ausführen. |
| Hinter dem Shelly steht dauerhaft `geändert` | Es wurde noch nicht gespeichert oder das Speichern wurde abgelehnt. Statuszeile auf der ersten Seite lesen. |
| „... hat keinen Shelly" beim Speichern | Den genannten virtuellen Zähler öffnen und bei mindestens einem Shelly „+ addieren" wählen, oder den Zähler entfernen. |
| „Geräte-Instanz ... ist doppelt vergeben" | Bei einem der beiden genannten Einträge eine andere Instanz wählen. |
| Verbindungstest: „Nicht erreichbar" oder „Keine Antwort" | IP-Adresse prüfen. Vom GX-Gerät aus testen: `ping -c 3 192.168.1.50`. Shelly und GX müssen im selben Netz liegen. |
| Verbindungstest: „Anmeldung abgelehnt" | Am Shelly ist ein Passwort gesetzt. Passwort (und bei Gen1 den Benutzer) eintragen. |
| Verbindungstest: „... hat keine Energiemessung" | Das Gerät ist kein Energiezähler (z. B. ein reiner Schalter). |
| Shelly zeigt Werte, die Geräteliste aber kein Gerät | Es fehlt ein virtueller Zähler, oder „Als eigenes Gerät anzeigen" steht auf „Nein". |
| Virtueller Zähler `abgemeldet` | Ein enthaltener Shelly ist offline. Auf der Seite des Zählers steht, welcher. |
| Leistung hat das falsche Vorzeichen | Auf der Shelly-Seite „Vorzeichen umkehren" einschalten und speichern. |
| Nach einem Firmware-Update ist das Menü weg | Gerät einmal neu starten oder `bash /data/dbus-voelk-mieterstrom/install.sh` ausführen. |

**Einzelne Werte direkt abfragen** (Platz 1 hat die Nummer 0):

```
dbus -y com.victronenergy.voelkmieterstrom /Status GetValue
dbus -y com.victronenergy.voelkmieterstrom /Meters/0/Summary GetValue
dbus -y com.victronenergy.voelkmieterstrom /Meters/0/StatusText GetValue
dbus -y com.victronenergy.voelkmieterstrom /Virtuals/0/StatusText GetValue
```

Hilft das alles nicht, bitte ein Issue im Repository anlegen und die Ausgabe der beiden
Protokolle sowie die Venus-OS-Version (**Einstellungen → Allgemein → Firmware**) beilegen:
<https://github.com/Voelk-IT/dbus-voelk-mieterstrom/issues>
