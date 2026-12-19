import QtQuick
import Victron.VenusOS

Page {
	id: root

	property int slotIndex: 0
	readonly property string prefix: "/Meters/" + slotIndex
	readonly property string svc: BackendConnection.serviceUidForType("voelkmieterstrom")
	VeQuickItem { id: nameItem; uid: root.svc + root.prefix + "/Name" }
	VeQuickItem { id: statusItem; uid: root.svc + root.prefix + "/StatusText" }
	VeQuickItem { id: modeItem; uid: root.svc + root.prefix + "/Mode" }
	VeQuickItem { id: roleItem; uid: root.svc + root.prefix + "/Role" }
	VeQuickItem { id: pwStateItem; uid: root.svc + root.prefix + "/PasswordState" }
	VeQuickItem { id: clearPwItem; uid: root.svc + root.prefix + "/ClearPassword" }
	VeQuickItem { id: testItem; uid: root.svc + root.prefix + "/Test" }
	VeQuickItem { id: testResultItem; uid: root.svc + root.prefix + "/TestResult" }
	VeQuickItem { id: deleteItem; uid: root.svc + root.prefix + "/Delete" }
	VeQuickItem { id: sourceItem; uid: root.svc + root.prefix + "/Source" }
	VeQuickItem { id: busTextItem; uid: root.svc + root.prefix + "/BusText" }
	VeQuickItem { id: busCountItem; uid: root.svc + "/Bus/Count" }
	VeQuickItem { id: busListItem; uid: root.svc + "/Bus/List" }
	readonly property bool isBus: sourceItem.valid && sourceItem.value === 1
	VeQuickItem { id: usedItem; uid: root.svc + root.prefix + "/Used" }

	title: nameItem.valid && nameItem.value !== "" ? nameItem.value : "Zähler " + (slotIndex + 1)

	GradientListView {
		model: VisibleItemModel {
			PrimaryListLabel {
				text: statusItem.valid ? statusItem.value : ""
				preferredVisible: statusItem.valid && statusItem.value !== ""
			}

			ListTextField {
				text: "Name"
				dataItem.uid: root.svc + root.prefix + "/Name"
				maximumLength: 40
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListRadioButtonGroup {
				text: "Zählerart"
				dataItem.uid: root.svc + root.prefix + "/Source"
				optionModel: [ { display: "Shelly (über das Netzwerk)", value: 0 }, { display: "Victron-Energiezähler (am GX-Gerät)", value: 1 } ]
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			PrimaryListLabel {
				text: "Gewählt: " + (busTextItem.valid ? busTextItem.value : "")
				preferredVisible: root.isBus
			}

			ListSpinBox {
				text: "Nummer des Zählers (siehe Liste)"
				dataItem.uid: root.svc + root.prefix + "/BusPick"
				from: 0
				to: busCountItem.valid ? Math.max(1, busCountItem.value) : 1
				preferredVisible: root.isBus
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			PrimaryListLabel {
				text: "Gefundene Zähler:\n" + (busListItem.valid ? busListItem.value : "")
				preferredVisible: root.isBus
			}

			ListTextField {
				text: "IP-Adresse oder Hostname"
				dataItem.uid: root.svc + root.prefix + "/Host"
				preferredVisible: !root.isBus
				maximumLength: 60
				placeholderText: "192.168.1.50"
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListButton {
				text: "Verbindung testen"
				secondaryText: "Testen"
				onClicked: testItem.setValue(1)
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			PrimaryListLabel {
				text: testResultItem.valid ? testResultItem.value : ""
				preferredVisible: testResultItem.valid && testResultItem.value !== ""
			}

			ListRadioButtonGroup {
				text: "Messart"
				dataItem.uid: root.svc + root.prefix + "/Mode"
				optionModel: [ { display: "Dreiphasig (A, B, C = L1, L2, L3)", value: 0 }, { display: "Einzelner Kanal", value: 1 } ]
				preferredVisible: !root.isBus
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListRadioButtonGroup {
				text: "Kanal am Shelly"
				dataItem.uid: root.svc + root.prefix + "/Channel"
				optionModel: [ { display: "Kanal 0 / A", value: 0 }, { display: "Kanal 1 / B", value: 1 }, { display: "Kanal 2 / C", value: 2 }, { display: "Kanal 3", value: 3 } ]
				preferredVisible: !root.isBus && modeItem.value === 1
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListRadioButtonGroup {
				text: "Liegt auf Phase"
				dataItem.uid: root.svc + root.prefix + "/Phase"
				optionModel: [ { display: "L1", value: 1 }, { display: "L2", value: 2 }, { display: "L3", value: 3 } ]
				preferredVisible: !root.isBus && modeItem.value === 1
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListSwitch {
				text: "Vorzeichen umkehren"
				dataItem.uid: root.svc + root.prefix + "/Invert"
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListSwitch {
				text: "Aktiv"
				dataItem.uid: root.svc + root.prefix + "/Enabled"
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListRadioButtonGroup {
				text: "Als eigenes Gerät anzeigen"
				dataItem.uid: root.svc + root.prefix + "/Role"
				optionModel: [ { display: "Nein", value: 0 }, { display: "AC-Last", value: 1 }, { display: "PV-Wechselrichter", value: 2 }, { display: "Netzzähler", value: 3 } ]
				preferredVisible: !root.isBus
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListSpinBox {
				text: "Geräte-Instanz"
				dataItem.uid: root.svc + root.prefix + "/Instance"
				from: 1
				to: 255
				preferredVisible: !root.isBus && roleItem.valid && roleItem.value !== 0
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListRadioButtonGroup {
				text: "Abrechnungsrolle (Portal)"
				dataItem.uid: root.svc + root.prefix + "/Report"
				optionModel: [ { display: "Keine", value: 0 }, { display: "Netzzähler", value: 1 }, { display: "Wechselrichter-Ausgang", value: 2 }, { display: "Verbraucher", value: 3 } ]
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListTextField {
				text: "Passwort (" + (pwStateItem.valid ? pwStateItem.value : "") + ")"
				dataItem.uid: root.svc + root.prefix + "/Password"
				preferredVisible: !root.isBus
				maximumLength: 64
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListButton {
				text: "Gespeichertes Passwort"
				secondaryText: "Löschen"
				onClicked: clearPwItem.setValue(1)
				preferredVisible: !root.isBus && pwStateItem.valid && pwStateItem.value === "gesetzt"
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListTextField {
				text: "Benutzer (nur ältere Gen1-Shellys)"
				dataItem.uid: root.svc + root.prefix + "/Username"
				preferredVisible: !root.isBus
				maximumLength: 40
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListButton {
				text: "Diesen Zähler entfernen"
				secondaryText: "Entfernen"
				onClicked: deleteItem.setValue(1)
				preferredVisible: usedItem.valid && usedItem.value === 1
				writeAccessLevel: VenusOS.User_AccessType_User
			}

		}
	}
}
