// dbus-voelk-mieterstrom: Menue fuer die klassische Oberflaeche (gui-v1) des GX-Geraets.
// Diese Datei wird von install.sh nach /opt/victronenergy/gui/qml kopiert.
import QtQuick 1.1
import com.victron.velib 1.0
import "utils.js" as Utils

MbPage {
	id: root
	title: "Übertragung an Portal"

	property string prefix: "com.victronenergy.voelkmieterstrom/Upload"
	property VBusItem statusItem: VBusItem { bind: Utils.path(prefix, "/StatusText") }
	property VBusItem enabledItem: VBusItem { bind: Utils.path(prefix, "/Enabled") }
	property VBusItem codeItem: VBusItem { bind: Utils.path(prefix, "/PairingCode") }
	property VBusItem sendItem: VBusItem { bind: Utils.path(prefix, "/SendNow") }
	property bool on: enabledItem.valid && enabledItem.value === 1

	model: VisibleItemModel {
		MbItemText {
			text: statusItem.valid ? statusItem.value : ""
			wrapMode: Text.WordWrap
			horizontalAlignment: Text.AlignHCenter
			show: statusItem.valid && statusItem.value !== ""
		}

		MbSwitch {
			name: "Zählerstände übertragen"
			bind: Utils.path(root.prefix, "/Enabled")
			writeAccessLevel: User.AccessUser
		}

		MbEditBox {
			description: "Kunden-ID"
			item.bind: Utils.path(root.prefix, "/Customer")
			maximumLength: 24
			writeAccessLevel: User.AccessUser
		}

		MbItemText {
			text: "Geräte-Code zur Freigabe im Portal: " + (codeItem.valid ? codeItem.value : "")
			wrapMode: Text.WordWrap
			horizontalAlignment: Text.AlignHCenter
			show: codeItem.valid && codeItem.value !== ""
		}

		MbItemOptions {
			description: "Abstand der Messpunkte"
			bind: Utils.path(root.prefix, "/IntervalMin")
			writeAccessLevel: User.AccessUser
			possibleValues: [
				MbOption { description: "1 Minute"; value: 1 },
				MbOption { description: "5 Minuten"; value: 5 },
				MbOption { description: "15 Minuten"; value: 15 },
				MbOption { description: "60 Minuten"; value: 60 }
			]
		}

		MbOK {
			description: "Jetzt übertragen"
			value: "Senden"
			show: root.on
			writeAccessLevel: User.AccessUser
			onClicked: sendItem.setValue(1)
		}

		MbEditBox {
			description: "Portal-Adresse"
			item.bind: Utils.path(root.prefix, "/Url")
			maximumLength: 200
			writeAccessLevel: User.AccessUser
		}
	}
}
