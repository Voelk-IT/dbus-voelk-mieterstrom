import QtQuick
import Victron.VenusOS

Page {
	id: root

	property int slotIndex: 0
	readonly property string prefix: "/Virtuals/" + slotIndex
	readonly property string svc: BackendConnection.serviceUidForType("voelkmieterstrom")
	VeQuickItem { id: nameItem; uid: root.svc + root.prefix + "/Name" }
	VeQuickItem { id: statusItem; uid: root.svc + root.prefix + "/StatusText" }
	VeQuickItem { id: energyItem; uid: root.svc + root.prefix + "/EnergyText" }
	VeQuickItem { id: roleItem; uid: root.svc + root.prefix + "/Role" }
	VeQuickItem { id: deleteItem; uid: root.svc + root.prefix + "/Delete" }
	VeQuickItem { id: usedItem; uid: root.svc + root.prefix + "/Used" }
	VeQuickItem { id: used0; uid: root.svc + "/Meters/0/Used" }
	VeQuickItem { id: name0; uid: root.svc + "/Meters/0/Name" }
	VeQuickItem { id: used1; uid: root.svc + "/Meters/1/Used" }
	VeQuickItem { id: name1; uid: root.svc + "/Meters/1/Name" }
	VeQuickItem { id: used2; uid: root.svc + "/Meters/2/Used" }
	VeQuickItem { id: name2; uid: root.svc + "/Meters/2/Name" }
	VeQuickItem { id: used3; uid: root.svc + "/Meters/3/Used" }
	VeQuickItem { id: name3; uid: root.svc + "/Meters/3/Name" }
	VeQuickItem { id: used4; uid: root.svc + "/Meters/4/Used" }
	VeQuickItem { id: name4; uid: root.svc + "/Meters/4/Name" }
	VeQuickItem { id: used5; uid: root.svc + "/Meters/5/Used" }
	VeQuickItem { id: name5; uid: root.svc + "/Meters/5/Name" }
	VeQuickItem { id: used6; uid: root.svc + "/Meters/6/Used" }
	VeQuickItem { id: name6; uid: root.svc + "/Meters/6/Name" }
	VeQuickItem { id: used7; uid: root.svc + "/Meters/7/Used" }
	VeQuickItem { id: name7; uid: root.svc + "/Meters/7/Name" }

	title: nameItem.valid && nameItem.value !== "" ? nameItem.value : "Virtueller Zähler " + (slotIndex + 1)

	GradientListView {
		model: VisibleItemModel {
			PrimaryListLabel {
				text: statusItem.valid ? statusItem.value : ""
				preferredVisible: statusItem.valid && statusItem.value !== ""
			}

			PrimaryListLabel {
				text: energyItem.valid ? energyItem.value : ""
				preferredVisible: energyItem.valid && energyItem.value !== ""
			}

			ListTextField {
				text: "Name"
				dataItem.uid: root.svc + root.prefix + "/Name"
				maximumLength: 40
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListRadioButtonGroup {
				text: "Erscheint im GX als"
				dataItem.uid: root.svc + root.prefix + "/Role"
				optionModel: [ { display: "Netzzähler", value: 0 }, { display: "PV-Wechselrichter", value: 1 }, { display: "AC-Last", value: 2 } ]
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			SettingsListHeader {
				text: "Shellys in der Summe (positiv = Bezug, negativ = Einspeisung)"
			}

			ListRadioButtonGroup {
				text: name0.valid && name0.value !== "" ? name0.value : "Shelly 1"
				dataItem.uid: root.svc + root.prefix + "/Members/0"
				optionModel: [ { display: "Nicht enthalten", value: 0 }, { display: "+ addieren", value: 1 }, { display: "- abziehen", value: 2 } ]
				preferredVisible: used0.valid && used0.value === 1
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListRadioButtonGroup {
				text: name1.valid && name1.value !== "" ? name1.value : "Shelly 2"
				dataItem.uid: root.svc + root.prefix + "/Members/1"
				optionModel: [ { display: "Nicht enthalten", value: 0 }, { display: "+ addieren", value: 1 }, { display: "- abziehen", value: 2 } ]
				preferredVisible: used1.valid && used1.value === 1
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListRadioButtonGroup {
				text: name2.valid && name2.value !== "" ? name2.value : "Shelly 3"
				dataItem.uid: root.svc + root.prefix + "/Members/2"
				optionModel: [ { display: "Nicht enthalten", value: 0 }, { display: "+ addieren", value: 1 }, { display: "- abziehen", value: 2 } ]
				preferredVisible: used2.valid && used2.value === 1
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListRadioButtonGroup {
				text: name3.valid && name3.value !== "" ? name3.value : "Shelly 4"
				dataItem.uid: root.svc + root.prefix + "/Members/3"
				optionModel: [ { display: "Nicht enthalten", value: 0 }, { display: "+ addieren", value: 1 }, { display: "- abziehen", value: 2 } ]
				preferredVisible: used3.valid && used3.value === 1
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListRadioButtonGroup {
				text: name4.valid && name4.value !== "" ? name4.value : "Shelly 5"
				dataItem.uid: root.svc + root.prefix + "/Members/4"
				optionModel: [ { display: "Nicht enthalten", value: 0 }, { display: "+ addieren", value: 1 }, { display: "- abziehen", value: 2 } ]
				preferredVisible: used4.valid && used4.value === 1
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListRadioButtonGroup {
				text: name5.valid && name5.value !== "" ? name5.value : "Shelly 6"
				dataItem.uid: root.svc + root.prefix + "/Members/5"
				optionModel: [ { display: "Nicht enthalten", value: 0 }, { display: "+ addieren", value: 1 }, { display: "- abziehen", value: 2 } ]
				preferredVisible: used5.valid && used5.value === 1
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListRadioButtonGroup {
				text: name6.valid && name6.value !== "" ? name6.value : "Shelly 7"
				dataItem.uid: root.svc + root.prefix + "/Members/6"
				optionModel: [ { display: "Nicht enthalten", value: 0 }, { display: "+ addieren", value: 1 }, { display: "- abziehen", value: 2 } ]
				preferredVisible: used6.valid && used6.value === 1
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListRadioButtonGroup {
				text: name7.valid && name7.value !== "" ? name7.value : "Shelly 8"
				dataItem.uid: root.svc + root.prefix + "/Members/7"
				optionModel: [ { display: "Nicht enthalten", value: 0 }, { display: "+ addieren", value: 1 }, { display: "- abziehen", value: 2 } ]
				preferredVisible: used7.valid && used7.value === 1
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListSpinBox {
				text: "Geräte-Instanz"
				dataItem.uid: root.svc + root.prefix + "/Instance"
				from: 1
				to: 255
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListRadioButtonGroup {
				text: "Position"
				dataItem.uid: root.svc + root.prefix + "/Position"
				optionModel: [ { display: "AC-Eingang 1", value: 0 }, { display: "AC-Ausgang", value: 1 }, { display: "AC-Eingang 2", value: 2 } ]
				preferredVisible: roleItem.value === 1
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListRadioButtonGroup {
				text: "Wenn ein Shelly ausfällt"
				dataItem.uid: root.svc + root.prefix + "/OnFail"
				optionModel: [ { display: "Zähler abmelden (für ESS)", value: 0 }, { display: "Mit den übrigen weiterrechnen", value: 1 } ]
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListSwitch {
				text: "Aktiv"
				dataItem.uid: root.svc + root.prefix + "/Enabled"
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListButton {
				text: "Diesen virtuellen Zähler entfernen"
				secondaryText: "Entfernen"
				onClicked: deleteItem.setValue(1)
				preferredVisible: usedItem.valid && usedItem.value === 1
				writeAccessLevel: VenusOS.User_AccessType_User
			}

		}
	}
}
