import QtQuick
import Victron.VenusOS

Page {
	id: root

	readonly property string svc: BackendConnection.serviceUidForType("voelkmieterstrom")
	VeQuickItem { id: statusItem; uid: root.svc + "/Upload/StatusText" }
	VeQuickItem { id: enabledItem; uid: root.svc + "/Upload/Enabled" }
	VeQuickItem { id: codeItem; uid: root.svc + "/Upload/PairingCode" }
	VeQuickItem { id: sendItem; uid: root.svc + "/Upload/SendNow" }

	title: "Übertragung an Portal"

	GradientListView {
		model: VisibleItemModel {
			PrimaryListLabel {
				text: statusItem.valid ? statusItem.value : ""
				preferredVisible: statusItem.valid && statusItem.value !== ""
			}

			ListSwitch {
				text: "Zählerstände übertragen"
				dataItem.uid: root.svc + "/Upload/Enabled"
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListTextField {
				text: "Kunden-ID"
				dataItem.uid: root.svc + "/Upload/Customer"
				maximumLength: 24
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			PrimaryListLabel {
				text: "Geräte-Code zur Freigabe im Portal: " + (codeItem.valid ? codeItem.value : "")
				preferredVisible: codeItem.valid && codeItem.value !== ""
			}

			ListRadioButtonGroup {
				text: "Abstand der Messpunkte"
				dataItem.uid: root.svc + "/Upload/IntervalMin"
				optionModel: [ { display: "1 Minute", value: 1 }, { display: "5 Minuten", value: 5 }, { display: "15 Minuten", value: 15 }, { display: "60 Minuten", value: 60 } ]
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListButton {
				text: "Jetzt übertragen"
				secondaryText: "Senden"
				onClicked: sendItem.setValue(1)
				preferredVisible: enabledItem.valid && enabledItem.value === 1
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListTextField {
				text: "Portal-Adresse"
				dataItem.uid: root.svc + "/Upload/Url"
				maximumLength: 200
				writeAccessLevel: VenusOS.User_AccessType_User
			}

		}
	}
}
