import QtQuick
import Victron.GuiPlugins

PluginPage {
	id: root

	property int slotIndex: 0
	readonly property string prefix: "/Virtuals/" + slotIndex
	PluginDataItem { id: nameItem; serviceType: "voelkmieterstrom"; path: root.prefix + "/Name" }
	PluginDataItem { id: statusItem; serviceType: "voelkmieterstrom"; path: root.prefix + "/StatusText" }
	PluginDataItem { id: energyItem; serviceType: "voelkmieterstrom"; path: root.prefix + "/EnergyText" }
	PluginDataItem { id: roleItem; serviceType: "voelkmieterstrom"; path: root.prefix + "/Role" }
	PluginDataItem { id: deleteItem; serviceType: "voelkmieterstrom"; path: root.prefix + "/Delete" }
	PluginDataItem { id: usedItem; serviceType: "voelkmieterstrom"; path: root.prefix + "/Used" }
	PluginDataItem { id: used0; serviceType: "voelkmieterstrom"; path: "/Meters/0/Used" }
	PluginDataItem { id: name0; serviceType: "voelkmieterstrom"; path: "/Meters/0/Name" }
	PluginDataItem { id: used1; serviceType: "voelkmieterstrom"; path: "/Meters/1/Used" }
	PluginDataItem { id: name1; serviceType: "voelkmieterstrom"; path: "/Meters/1/Name" }
	PluginDataItem { id: used2; serviceType: "voelkmieterstrom"; path: "/Meters/2/Used" }
	PluginDataItem { id: name2; serviceType: "voelkmieterstrom"; path: "/Meters/2/Name" }
	PluginDataItem { id: used3; serviceType: "voelkmieterstrom"; path: "/Meters/3/Used" }
	PluginDataItem { id: name3; serviceType: "voelkmieterstrom"; path: "/Meters/3/Name" }
	PluginDataItem { id: used4; serviceType: "voelkmieterstrom"; path: "/Meters/4/Used" }
	PluginDataItem { id: name4; serviceType: "voelkmieterstrom"; path: "/Meters/4/Name" }
	PluginDataItem { id: used5; serviceType: "voelkmieterstrom"; path: "/Meters/5/Used" }
	PluginDataItem { id: name5; serviceType: "voelkmieterstrom"; path: "/Meters/5/Name" }
	PluginDataItem { id: used6; serviceType: "voelkmieterstrom"; path: "/Meters/6/Used" }
	PluginDataItem { id: name6; serviceType: "voelkmieterstrom"; path: "/Meters/6/Name" }
	PluginDataItem { id: used7; serviceType: "voelkmieterstrom"; path: "/Meters/7/Used" }
	PluginDataItem { id: name7; serviceType: "voelkmieterstrom"; path: "/Meters/7/Name" }

	title: nameItem.valid && nameItem.value !== "" ? nameItem.value : "Virtueller Zähler " + (slotIndex + 1)

	PluginItemListView {
		PluginPrimaryListLabel {
			text: statusItem.valid ? statusItem.value : ""
			preferredVisible: statusItem.valid && statusItem.value !== ""
		}

		PluginPrimaryListLabel {
			text: energyItem.valid ? energyItem.value : ""
			preferredVisible: energyItem.valid && energyItem.value !== ""
		}

		PluginListTextField {
			text: "Name"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: root.prefix + "/Name"
			maximumLength: 40
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListRadioButtonGroup {
			text: "Erscheint im GX als"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: root.prefix + "/Role"
			optionModel: [ { display: "Netzzähler", value: 0 }, { display: "PV-Wechselrichter", value: 1 }, { display: "AC-Last", value: 2 } ]
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginSettingsListHeader {
			text: "Shellys in der Summe (positiv = Bezug, negativ = Einspeisung)"
		}

		PluginListRadioButtonGroup {
			text: name0.valid && name0.value !== "" ? name0.value : "Shelly 1"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: root.prefix + "/Members/0"
			optionModel: [ { display: "Nicht enthalten", value: 0 }, { display: "+ addieren", value: 1 }, { display: "- abziehen", value: 2 } ]
			preferredVisible: used0.valid && used0.value === 1
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListRadioButtonGroup {
			text: name1.valid && name1.value !== "" ? name1.value : "Shelly 2"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: root.prefix + "/Members/1"
			optionModel: [ { display: "Nicht enthalten", value: 0 }, { display: "+ addieren", value: 1 }, { display: "- abziehen", value: 2 } ]
			preferredVisible: used1.valid && used1.value === 1
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListRadioButtonGroup {
			text: name2.valid && name2.value !== "" ? name2.value : "Shelly 3"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: root.prefix + "/Members/2"
			optionModel: [ { display: "Nicht enthalten", value: 0 }, { display: "+ addieren", value: 1 }, { display: "- abziehen", value: 2 } ]
			preferredVisible: used2.valid && used2.value === 1
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListRadioButtonGroup {
			text: name3.valid && name3.value !== "" ? name3.value : "Shelly 4"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: root.prefix + "/Members/3"
			optionModel: [ { display: "Nicht enthalten", value: 0 }, { display: "+ addieren", value: 1 }, { display: "- abziehen", value: 2 } ]
			preferredVisible: used3.valid && used3.value === 1
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListRadioButtonGroup {
			text: name4.valid && name4.value !== "" ? name4.value : "Shelly 5"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: root.prefix + "/Members/4"
			optionModel: [ { display: "Nicht enthalten", value: 0 }, { display: "+ addieren", value: 1 }, { display: "- abziehen", value: 2 } ]
			preferredVisible: used4.valid && used4.value === 1
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListRadioButtonGroup {
			text: name5.valid && name5.value !== "" ? name5.value : "Shelly 6"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: root.prefix + "/Members/5"
			optionModel: [ { display: "Nicht enthalten", value: 0 }, { display: "+ addieren", value: 1 }, { display: "- abziehen", value: 2 } ]
			preferredVisible: used5.valid && used5.value === 1
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListRadioButtonGroup {
			text: name6.valid && name6.value !== "" ? name6.value : "Shelly 7"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: root.prefix + "/Members/6"
			optionModel: [ { display: "Nicht enthalten", value: 0 }, { display: "+ addieren", value: 1 }, { display: "- abziehen", value: 2 } ]
			preferredVisible: used6.valid && used6.value === 1
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListRadioButtonGroup {
			text: name7.valid && name7.value !== "" ? name7.value : "Shelly 8"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: root.prefix + "/Members/7"
			optionModel: [ { display: "Nicht enthalten", value: 0 }, { display: "+ addieren", value: 1 }, { display: "- abziehen", value: 2 } ]
			preferredVisible: used7.valid && used7.value === 1
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListSpinBox {
			text: "Geräte-Instanz"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: root.prefix + "/Instance"
			from: 1
			to: 255
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListRadioButtonGroup {
			text: "Position"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: root.prefix + "/Position"
			optionModel: [ { display: "AC-Eingang 1", value: 0 }, { display: "AC-Ausgang", value: 1 }, { display: "AC-Eingang 2", value: 2 } ]
			preferredVisible: roleItem.value === 1
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListRadioButtonGroup {
			text: "Wenn ein Shelly ausfällt"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: root.prefix + "/OnFail"
			optionModel: [ { display: "Zähler abmelden (für ESS)", value: 0 }, { display: "Mit den übrigen weiterrechnen", value: 1 } ]
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListSwitch {
			text: "Aktiv"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: root.prefix + "/Enabled"
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListButton {
			text: "Diesen virtuellen Zähler entfernen"
			secondaryText: "Entfernen"
			onClicked: deleteItem.setValue(1)
			preferredVisible: usedItem.valid && usedItem.value === 1
			writeAccessLevel: PluginAccessLevel.User
		}

	}
}
