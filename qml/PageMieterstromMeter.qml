// dbus-voelk-mieterstrom: Menue fuer die klassische Oberflaeche (gui-v1) des GX-Geraets.
// Diese Datei wird von install.sh nach /opt/victronenergy/gui/qml kopiert.
import QtQuick 1.1
import com.victron.velib 1.0
import "utils.js" as Utils

MbPage {
	id: root

	property int slotIndex: 0
	property string prefix: Utils.path("com.victronenergy.voelkmieterstrom", "/Meters/", slotIndex)
	property VBusItem nameItem: VBusItem { bind: Utils.path(prefix, "/Name") }
	property VBusItem statusItem: VBusItem { bind: Utils.path(prefix, "/StatusText") }
	property VBusItem modeItem: VBusItem { bind: Utils.path(prefix, "/Mode") }
	property VBusItem roleItem: VBusItem { bind: Utils.path(prefix, "/Role") }
	property VBusItem pwStateItem: VBusItem { bind: Utils.path(prefix, "/PasswordState") }
	property VBusItem clearPwItem: VBusItem { bind: Utils.path(prefix, "/ClearPassword") }
	property VBusItem testItem: VBusItem { bind: Utils.path(prefix, "/Test") }
	property VBusItem testResultItem: VBusItem { bind: Utils.path(prefix, "/TestResult") }
	property VBusItem deleteItem: VBusItem { bind: Utils.path(prefix, "/Delete") }
	property VBusItem usedItem: VBusItem { bind: Utils.path(prefix, "/Used") }

	title: nameItem.valid && nameItem.value !== "" ? nameItem.value : "Shelly " + (slotIndex + 1)

	model: VisibleItemModel {
		MbItemText {
			text: statusItem.valid ? statusItem.value : ""
			wrapMode: Text.WordWrap
			horizontalAlignment: Text.AlignHCenter
			show: statusItem.valid && statusItem.value !== ""
		}

		MbEditBox {
			description: "Name"
			item.bind: Utils.path(root.prefix, "/Name")
			maximumLength: 40
			enableSpaceBar: true
			writeAccessLevel: User.AccessUser
		}

		MbEditBox {
			description: "IP-Adresse oder Hostname"
			item.bind: Utils.path(root.prefix, "/Host")
			maximumLength: 60
			writeAccessLevel: User.AccessUser
		}

		MbOK {
			description: "Verbindung testen"
			value: "Testen"
			writeAccessLevel: User.AccessUser
			onClicked: testItem.setValue(1)
		}

		MbItemText {
			text: testResultItem.valid ? testResultItem.value : ""
			wrapMode: Text.WordWrap
			horizontalAlignment: Text.AlignHCenter
			show: testResultItem.valid && testResultItem.value !== ""
		}

		MbItemOptions {
			description: "Messart"
			bind: Utils.path(root.prefix, "/Mode")
			writeAccessLevel: User.AccessUser
			possibleValues: [
				MbOption { description: "Dreiphasig (A, B, C = L1, L2, L3)"; value: 0 },
				MbOption { description: "Einzelner Kanal"; value: 1 }
			]
		}

		MbItemOptions {
			description: "Kanal am Shelly"
			bind: Utils.path(root.prefix, "/Channel")
			show: modeItem.value === 1
			writeAccessLevel: User.AccessUser
			possibleValues: [
				MbOption { description: "Kanal 0 / A"; value: 0 },
				MbOption { description: "Kanal 1 / B"; value: 1 },
				MbOption { description: "Kanal 2 / C"; value: 2 },
				MbOption { description: "Kanal 3"; value: 3 }
			]
		}

		MbItemOptions {
			description: "Liegt auf Phase"
			bind: Utils.path(root.prefix, "/Phase")
			show: modeItem.value === 1
			writeAccessLevel: User.AccessUser
			possibleValues: [
				MbOption { description: "L1"; value: 1 },
				MbOption { description: "L2"; value: 2 },
				MbOption { description: "L3"; value: 3 }
			]
		}

		MbSwitch {
			name: "Vorzeichen umkehren"
			bind: Utils.path(root.prefix, "/Invert")
			writeAccessLevel: User.AccessUser
		}

		MbSwitch {
			name: "Aktiv"
			bind: Utils.path(root.prefix, "/Enabled")
			writeAccessLevel: User.AccessUser
		}

		MbItemOptions {
			description: "Als eigenes Gerät anzeigen"
			bind: Utils.path(root.prefix, "/Role")
			writeAccessLevel: User.AccessUser
			possibleValues: [
				MbOption { description: "Nein"; value: 0 },
				MbOption { description: "AC-Last"; value: 1 },
				MbOption { description: "PV-Wechselrichter"; value: 2 },
				MbOption { description: "Netzzähler"; value: 3 }
			]
		}

		MbSpinBox {
			description: "Geräte-Instanz"
			show: roleItem.valid && roleItem.value !== 0
			writeAccessLevel: User.AccessUser
			item {
				bind: Utils.path(root.prefix, "/Instance")
				decimals: 0
				step: 1
				min: 1
				max: 255
			}
		}

		MbItemOptions {
			description: "Abrechnungsrolle (Portal)"
			bind: Utils.path(root.prefix, "/Report")
			writeAccessLevel: User.AccessUser
			possibleValues: [
				MbOption { description: "Keine"; value: 0 },
				MbOption { description: "Netzzähler"; value: 1 },
				MbOption { description: "Wechselrichter-Ausgang"; value: 2 },
				MbOption { description: "Verbraucher"; value: 3 }
			]
		}

		MbEditBox {
			description: "Passwort (" + (pwStateItem.valid ? pwStateItem.value : "") + ")"
			item.bind: Utils.path(root.prefix, "/Password")
			maximumLength: 64
			writeAccessLevel: User.AccessUser
		}

		MbOK {
			description: "Gespeichertes Passwort"
			value: "Löschen"
			show: pwStateItem.valid && pwStateItem.value === "gesetzt"
			writeAccessLevel: User.AccessUser
			onClicked: clearPwItem.setValue(1)
		}

		MbEditBox {
			description: "Benutzer (nur ältere Gen1-Shellys)"
			item.bind: Utils.path(root.prefix, "/Username")
			maximumLength: 40
			writeAccessLevel: User.AccessUser
		}

		MbOK {
			description: "Diesen Shelly entfernen"
			value: "Entfernen"
			show: usedItem.valid && usedItem.value === 1
			writeAccessLevel: User.AccessUser
			onClicked: {
				deleteItem.setValue(1)
				pageStack.pop()
			}
		}
	}
}
