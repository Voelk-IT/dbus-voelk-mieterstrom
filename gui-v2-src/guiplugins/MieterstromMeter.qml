import QtQuick
import Victron.GuiPlugins

PluginPage {
	id: root

	property int slotIndex: 0
	readonly property string prefix: "/Meters/" + slotIndex
	PluginDataItem { id: nameItem; serviceType: "voelkmieterstrom"; path: root.prefix + "/Name" }
	PluginDataItem { id: statusItem; serviceType: "voelkmieterstrom"; path: root.prefix + "/StatusText" }
	PluginDataItem { id: modeItem; serviceType: "voelkmieterstrom"; path: root.prefix + "/Mode" }
	PluginDataItem { id: roleItem; serviceType: "voelkmieterstrom"; path: root.prefix + "/Role" }
	PluginDataItem { id: pwStateItem; serviceType: "voelkmieterstrom"; path: root.prefix + "/PasswordState" }
	PluginDataItem { id: clearPwItem; serviceType: "voelkmieterstrom"; path: root.prefix + "/ClearPassword" }
	PluginDataItem { id: testItem; serviceType: "voelkmieterstrom"; path: root.prefix + "/Test" }
	PluginDataItem { id: testResultItem; serviceType: "voelkmieterstrom"; path: root.prefix + "/TestResult" }
	PluginDataItem { id: deleteItem; serviceType: "voelkmieterstrom"; path: root.prefix + "/Delete" }
	PluginDataItem { id: sourceItem; serviceType: "voelkmieterstrom"; path: root.prefix + "/Source" }
	PluginDataItem { id: busTextItem; serviceType: "voelkmieterstrom"; path: root.prefix + "/BusText" }
	PluginDataItem { id: busCountItem; serviceType: "voelkmieterstrom"; path: "/Bus/Count" }
	PluginDataItem { id: busListItem; serviceType: "voelkmieterstrom"; path: "/Bus/List" }
	readonly property bool isBus: sourceItem.valid && sourceItem.value === 1
	PluginDataItem { id: usedItem; serviceType: "voelkmieterstrom"; path: root.prefix + "/Used" }

	title: nameItem.valid && nameItem.value !== "" ? nameItem.value : "Zähler " + (slotIndex + 1)

	PluginItemListView {
		PluginPrimaryListLabel {
			text: statusItem.valid ? statusItem.value : ""
			preferredVisible: statusItem.valid && statusItem.value !== ""
		}

		PluginListTextField {
			text: "Name"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: root.prefix + "/Name"
			maximumLength: 40
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListRadioButtonGroup {
			text: "Zählerart"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: root.prefix + "/Source"
			optionModel: [ { display: "Shelly (über das Netzwerk)", value: 0 }, { display: "Victron-Energiezähler (am GX-Gerät)", value: 1 } ]
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginPrimaryListLabel {
			text: "Gewählt: " + (busTextItem.valid ? busTextItem.value : "")
			preferredVisible: root.isBus
		}

		PluginListSpinBox {
			text: "Nummer des Zählers (siehe Liste)"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: root.prefix + "/BusPick"
			from: 0
			to: busCountItem.valid ? Math.max(1, busCountItem.value) : 1
			preferredVisible: root.isBus
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginPrimaryListLabel {
			text: "Gefundene Zähler:\n" + (busListItem.valid ? busListItem.value : "")
			preferredVisible: root.isBus
		}

		PluginListTextField {
			text: "IP-Adresse oder Hostname"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: root.prefix + "/Host"
			maximumLength: 60
			placeholderText: "192.168.1.50"
			preferredVisible: !root.isBus
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListButton {
			text: "Verbindung testen"
			secondaryText: "Testen"
			onClicked: testItem.setValue(1)
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginPrimaryListLabel {
			text: testResultItem.valid ? testResultItem.value : ""
			preferredVisible: testResultItem.valid && testResultItem.value !== ""
		}

		PluginListRadioButtonGroup {
			text: "Messart"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: root.prefix + "/Mode"
			optionModel: [ { display: "Dreiphasig (A, B, C = L1, L2, L3)", value: 0 }, { display: "Einzelner Kanal", value: 1 } ]
			preferredVisible: !root.isBus
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListRadioButtonGroup {
			text: "Kanal am Shelly"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: root.prefix + "/Channel"
			optionModel: [ { display: "Kanal 0 / A", value: 0 }, { display: "Kanal 1 / B", value: 1 }, { display: "Kanal 2 / C", value: 2 }, { display: "Kanal 3", value: 3 } ]
			preferredVisible: !root.isBus && modeItem.value === 1
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListRadioButtonGroup {
			text: "Liegt auf Phase"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: root.prefix + "/Phase"
			optionModel: [ { display: "L1", value: 1 }, { display: "L2", value: 2 }, { display: "L3", value: 3 } ]
			preferredVisible: !root.isBus && modeItem.value === 1
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListSwitch {
			text: "Vorzeichen umkehren"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: root.prefix + "/Invert"
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListSwitch {
			text: "Aktiv"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: root.prefix + "/Enabled"
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListRadioButtonGroup {
			text: "Als eigenes Gerät anzeigen"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: root.prefix + "/Role"
			optionModel: [ { display: "Nein", value: 0 }, { display: "AC-Last", value: 1 }, { display: "PV-Wechselrichter", value: 2 }, { display: "Netzzähler", value: 3 } ]
			preferredVisible: !root.isBus
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListSpinBox {
			text: "Geräte-Instanz"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: root.prefix + "/Instance"
			from: 1
			to: 255
			preferredVisible: !root.isBus && roleItem.valid && roleItem.value !== 0
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListRadioButtonGroup {
			text: "Abrechnungsrolle (Portal)"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: root.prefix + "/Report"
			optionModel: [ { display: "Keine", value: 0 }, { display: "Netzzähler", value: 1 }, { display: "Wechselrichter-Ausgang", value: 2 }, { display: "Verbraucher", value: 3 } ]
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListTextField {
			text: "Passwort (" + (pwStateItem.valid ? pwStateItem.value : "") + ")"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: root.prefix + "/Password"
			maximumLength: 64
			preferredVisible: !root.isBus
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListButton {
			text: "Gespeichertes Passwort"
			secondaryText: "Löschen"
			onClicked: clearPwItem.setValue(1)
			preferredVisible: !root.isBus && pwStateItem.valid && pwStateItem.value === "gesetzt"
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListTextField {
			text: "Benutzer (nur ältere Gen1-Shellys)"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: root.prefix + "/Username"
			maximumLength: 40
			preferredVisible: !root.isBus
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListButton {
			text: "Diesen Zähler entfernen"
			secondaryText: "Entfernen"
			onClicked: deleteItem.setValue(1)
			preferredVisible: usedItem.valid && usedItem.value === 1
			writeAccessLevel: PluginAccessLevel.User
		}

	}
}
