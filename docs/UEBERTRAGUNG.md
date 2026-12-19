# Übertragung der Zählerstände an ein Portal

Für Mieterstrom und ähnliche Abrechnungen kann das GX-Gerät die Zählerstände einzelner
Shellys an ein Portal senden. Das GX-Gerät baut die Verbindung selbst nach außen auf.
Es braucht dafür nur Internet, keine Portfreigabe und kein VPN, und es darf in einem
fremden Netzwerk stehen.

## Einrichtung am GX-Gerät

1. Bei jedem Shelly, der abgerechnet werden soll, die **Abrechnungsrolle** wählen:

   | Rolle | Gemeint ist | Wert in den Daten |
   |---|---|---|
   | Netzzähler | der Shelly am Netzanschluss | `grid` |
   | Wechselrichter-Ausgang | der Shelly hinter dem Wechselrichter, z. B. am AC-Ausgang des MultiPlus | `inverter` |
   | Verbraucher | ein einzelner Abnehmer, z. B. die Wohnung eines Mieters | `load` |

   Die Abrechnungsrolle ist unabhängig davon, ob der Shelly im GX als Gerät erscheint.
   Ein Shelly, der nur für die Abrechnung misst, bleibt bei „Als eigenes Gerät anzeigen"
   auf „Nein" und geht in keinen virtuellen Zähler ein. So beeinflusst er die Regelung
   (ESS) nicht.
2. **Mieterstrom → Übertragung an Portal** öffnen, die **Kunden-ID** aus dem Portal
   eintragen und „Zählerstände übertragen" einschalten. Die Portal-Adresse ist vorbelegt.
3. **Änderungen übernehmen**.
4. Die Seite zeigt den **Geräte-Code** an (z. B. `4083-7330`). Diesen Code im
   Portal eintragen. Erst danach nimmt das Portal Daten von diesem Gerät an.
   Bis dahin steht in der Statuszeile `Noch nicht gekoppelt ...`, die Messpunkte
   werden gesammelt und anschließend nachgeliefert.

## Was übertragen wird

Im eingestellten Abstand (1, 5, 15 oder 60 Minuten, auf volle Zeitschritte gerundet)
bildet das Gerät einen Messpunkt. Er enthält je Shelly die Leistung und die
**Zählerstände des Shelly selbst** in kWh. Diese Zählerstände laufen fortlaufend hoch.
Der Verbrauch eines Zeitraums ist die Differenz zweier Zählerstände, deshalb geht bei
einer Lücke in der Übertragung keine Energie verloren.

Kann ein Messpunkt nicht übertragen werden, bleibt er auf dem GX-Gerät in
`upload-queue.jsonl` liegen und wird nachgeliefert, die ältesten zuerst. Der Puffer fasst
10.000 Messpunkte, das sind bei 5 Minuten Abstand etwa fünf Wochen.

## Schnittstelle für das Portal

`POST` an die Portal-Adresse, `Content-Type: application/json`.

```
Authorization: Bearer <Schlüssel des Geräts>
```

```json
{
  "schema": 1,
  "customer": "104233",
  "device": "c0619ab4d2f1",
  "plugin": "1.0.0",
  "sent": 1797695400,
  "records": [
    {
      "ts": 1797695400,
      "meters": [
        {
          "id": "ms0", "name": "Netz", "role": "grid", "online": true,
          "power_w": 600.0, "forward_kwh": 1000.0, "reverse_kwh": 90.0,
          "phases": {
            "L1": {"power_w": 100.0, "voltage_v": 230.0, "current_a": 0.43,
                   "forward_kwh": 333.333, "reverse_kwh": 30.0}
          }
        },
        {"id": "ms1", "name": "MultiPlus", "role": "inverter", "online": false}
      ]
    }
  ]
}
```

| Feld | Bedeutung |
|---|---|
| `customer` | Kunden-ID, die am GX-Gerät eingetippt wurde |
| `device` | Kennung des GX-Geräts (VRM-Portal-ID) |
| `ts`, `sent` | Unix-Zeit in Sekunden (UTC) |
| `role` | Abrechnungsrolle: `grid`, `inverter` oder `load` |
| `forward_kwh` | Zählerstand in Zählrichtung (Bezug bzw. abgegebene Energie) |
| `reverse_kwh` | Zählerstand in Gegenrichtung (Einspeisung) |
| `online` | `false`: Der Shelly hat nicht geantwortet, es gibt keine Werte |

Zählerstände können `null` sein, solange der Shelly noch keine geliefert hat. Eine
Anfrage enthält bis zu 200 Messpunkte.

**Antwort des Portals**

| Antwort | Folge am GX-Gerät |
|---|---|
| `2xx` | Die Messpunkte gelten als angenommen und werden aus dem Puffer entfernt. |
| `401`, `403` | „Noch nicht gekoppelt". Die Messpunkte bleiben liegen, nächster Versuch nach einer Minute. |
| alles andere, keine Antwort | Die Messpunkte bleiben liegen, nächster Versuch nach einer Minute. |

**Was das Portal beachten muss**

- Die Kunden-ID ist kein Geheimnis. Das Gerät weist sich mit seinem Schlüssel aus, den
  es bei der ersten Inbetriebnahme selbst erzeugt. Das Portal nimmt ein unbekanntes
  Gerät nur an, wenn der Kunde vorher genau dessen Geräte-Code im Portal eingetragen
  hat, und speichert vom Schlüssel nur den Hash.
- Der Geräte-Code lässt sich aus dem Schlüssel nachrechnen: SHA-256 über den Schlüssel
  (als Text), die Zahl modulo 100.000.000, achtstellig mit führenden Nullen, in der
  Mitte ein Bindestrich. Das Portal rechnet ihn selbst aus dem Schlüssel aus.
- Abgelehnte Anfragen sollten alle gleich aussehen und nichts anlegen, damit sich von
  außen weder Kunden-IDs noch Geräte-Codes ausprobieren lassen.
- Ein Messpunkt kann doppelt ankommen, wenn die Bestätigung verloren ging. Das Portal
  sollte je Gerät, Shelly (`id`) und `ts` nur einen Eintrag führen.
- Shelly-Zähler sind nicht geeicht. Ob die Werte als Grundlage einer Abrechnung
  genügen, hängt vom Einzelfall ab (Mess- und Eichrecht).

## Sicherheit am GX-Gerät

Der Quelltext ist öffentlich; darin steht kein Geheimnis.

- Für die Übertragung wird kein Port geöffnet. Das Plugin sendet nur und nimmt vom
  Portal keine Befehle entgegen: Von der Antwort wird allein der Statuscode ausgewertet.
- Nur HTTPS, das Zertifikat des Portals wird immer geprüft, Weiterleitungen werden nicht
  verfolgt. Der Schlüssel geht also nur an die eingestellte Adresse.
- Der Schlüssel (192 Bit Zufall) entsteht auf dem Gerät, steht nur in `config.json` und
  wird weder im Menü noch in der Weboberfläche angezeigt.
- Die optionale Weboberfläche ist ab Werk aus. Wer sie einschaltet, sollte dort ein
  Passwort setzen; sie ist nur im lokalen Netz erreichbar.
