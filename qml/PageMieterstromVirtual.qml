// dbus-voelk-mieterstrom: Menue fuer die klassische Oberflaeche (gui-v1) des GX-Geraets.
// Diese Datei wird von install.sh nach /opt/victronenergy/gui/qml kopiert.
import QtQuick 1.1
import com.victron.velib 1.0
import "utils.js" as Utils

MbPage {
	id: root

	property int slotIndex: 0
	property string prefix: Utils.path("com.victronenergy.voelkmieterstrom", "/Virtuals/", slotIndex)
	property VBusItem nameItem: VBusItem { bind: Utils.path(prefix, "/Name") }
	property VBusItem statusItem: VBusItem { bind: Utils.path(prefix, "/StatusText") }
	property VBusItem energyItem: VBusItem { bind: Utils.path(prefix, "/EnergyText") }
	property VBusItem roleItem: VBusItem { bind: Utils.path(prefix, "/Role") }
	property VBusItem deleteItem: VBusItem { bind: Utils.path(prefix, "/Delete") }
	property VBusItem usedItem: VBusItem { bind: Utils.path(prefix, "/Used") }
	property VBusItem used0: VBusItem { bind: "com.victronenergy.voelkmieterstrom/Meters/0/Used" }
	property VBusItem name0: VBusItem { bind: "com.victronenergy.voelkmieterstrom/Meters/0/Name" }
	property VBusItem used1: VBusItem { bind: "com.victronenergy.voelkmieterstrom/Meters/1/Used" }
	property VBusItem name1: VBusItem { bind: "com.victronenergy.voelkmieterstrom/Meters/1/Name" }
	property VBusItem used2: VBusItem { bind: "com.victronenergy.voelkmieterstrom/Meters/2/Used" }
	property VBusItem name2: VBusItem { bind: "com.victronenergy.voelkmieterstrom/Meters/2/Name" }
	property VBusItem used3: VBusItem { bind: "com.victronenergy.voelkmieterstrom/Meters/3/Used" }
	property VBusItem name3: VBusItem { bind: "com.victronenergy.voelkmieterstrom/Meters/3/Name" }
	property VBusItem used4: VBusItem { bind: "com.victronenergy.voelkmieterstrom/Meters/4/Used" }
	property VBusItem name4: VBusItem { bind: "com.victronenergy.voelkmieterstrom/Meters/4/Name" }
	property VBusItem used5: VBusItem { bind: "com.victronenergy.voelkmieterstrom/Meters/5/Used" }
	property VBusItem name5: VBusItem { bind: "com.victronenergy.voelkmieterstrom/Meters/5/Name" }
	property VBusItem used6: VBusItem { bind: "com.victronenergy.voelkmieterstrom/Meters/6/Used" }
	property VBusItem name6: VBusItem { bind: "com.victronenergy.voelkmieterstrom/Meters/6/Name" }
	property VBusItem used7: VBusItem { bind: "com.victronenergy.voelkmieterstrom/Meters/7/Used" }
	property VBusItem name7: VBusItem { bind: "com.victronenergy.voelkmieterstrom/Meters/7/Name" }

	title: nameItem.valid && nameItem.value !== "" ? nameItem.value : "Virtueller Zähler " + (slotIndex + 1)

	model: VisibleItemModel {
		MbItemText {
			text: statusItem.valid ? statusItem.value : ""
			wrapMode: Text.WordWrap
			horizontalAlignment: Text.AlignHCenter
			show: statusItem.valid && statusItem.value !== ""
		}

		MbItemText {
			text: energyItem.valid ? energyItem.value : ""
			wrapMode: Text.WordWrap
			horizontalAlignment: Text.AlignHCenter
			show: energyItem.valid && energyItem.value !== ""
		}

		MbEditBox {
			description: "Name"
			item.bind: Utils.path(root.prefix, "/Name")
			maximumLength: 40
			enableSpaceBar: true
			writeAccessLevel: User.AccessUser
		}

		MbItemOptions {
			description: "Erscheint im GX als"
			bind: Utils.path(root.prefix, "/Role")
			writeAccessLevel: User.AccessUser
			possibleValues: [
				MbOption { description: "Netzzähler"; value: 0 },
				MbOption { description: "PV-Wechselrichter"; value: 1 },
				MbOption { description: "AC-Last"; value: 2 }
			]
		}

		MbItemText {
			text: "Welche Shellys gehen in die Summe ein? Positiv = Bezug, negativ = Einspeisung."
			wrapMode: Text.WordWrap
			horizontalAlignment: Text.AlignHCenter
		}

		MbItemOptions {
			description: name0.valid && name0.value !== "" ? name0.value : "Shelly 1"
			bind: Utils.path(root.prefix, "/Members/0")
			show: used0.valid && used0.value === 1
			writeAccessLevel: User.AccessUser
			possibleValues: [
				MbOption { description: "Nicht enthalten"; value: 0 },
				MbOption { description: "+ addieren"; value: 1 },
				MbOption { description: "- abziehen"; value: 2 }
			]
		}

		MbItemOptions {
			description: name1.valid && name1.value !== "" ? name1.value : "Shelly 2"
			bind: Utils.path(root.prefix, "/Members/1")
			show: used1.valid && used1.value === 1
			writeAccessLevel: User.AccessUser
			possibleValues: [
				MbOption { description: "Nicht enthalten"; value: 0 },
				MbOption { description: "+ addieren"; value: 1 },
				MbOption { description: "- abziehen"; value: 2 }
			]
		}

		MbItemOptions {
			description: name2.valid && name2.value !== "" ? name2.value : "Shelly 3"
			bind: Utils.path(root.prefix, "/Members/2")
			show: used2.valid && used2.value === 1
			writeAccessLevel: User.AccessUser
			possibleValues: [
				MbOption { description: "Nicht enthalten"; value: 0 },
				MbOption { description: "+ addieren"; value: 1 },
				MbOption { description: "- abziehen"; value: 2 }
			]
		}

		MbItemOptions {
			description: name3.valid && name3.value !== "" ? name3.value : "Shelly 4"
			bind: Utils.path(root.prefix, "/Members/3")
			show: used3.valid && used3.value === 1
			writeAccessLevel: User.AccessUser
			possibleValues: [
				MbOption { description: "Nicht enthalten"; value: 0 },
				MbOption { description: "+ addieren"; value: 1 },
				MbOption { description: "- abziehen"; value: 2 }
			]
		}

		MbItemOptions {
			description: name4.valid && name4.value !== "" ? name4.value : "Shelly 5"
			bind: Utils.path(root.prefix, "/Members/4")
			show: used4.valid && used4.value === 1
			writeAccessLevel: User.AccessUser
			possibleValues: [
				MbOption { description: "Nicht enthalten"; value: 0 },
				MbOption { description: "+ addieren"; value: 1 },
				MbOption { description: "- abziehen"; value: 2 }
			]
		}

		MbItemOptions {
			description: name5.valid && name5.value !== "" ? name5.value : "Shelly 6"
			bind: Utils.path(root.prefix, "/Members/5")
			show: used5.valid && used5.value === 1
			writeAccessLevel: User.AccessUser
			possibleValues: [
				MbOption { description: "Nicht enthalten"; value: 0 },
				MbOption { description: "+ addieren"; value: 1 },
				MbOption { description: "- abziehen"; value: 2 }
			]
		}

		MbItemOptions {
			description: name6.valid && name6.value !== "" ? name6.value : "Shelly 7"
			bind: Utils.path(root.prefix, "/Members/6")
			show: used6.valid && used6.value === 1
			writeAccessLevel: User.AccessUser
			possibleValues: [
				MbOption { description: "Nicht enthalten"; value: 0 },
				MbOption { description: "+ addieren"; value: 1 },
				MbOption { description: "- abziehen"; value: 2 }
			]
		}

		MbItemOptions {
			description: name7.valid && name7.value !== "" ? name7.value : "Shelly 8"
			bind: Utils.path(root.prefix, "/Members/7")
			show: used7.valid && used7.value === 1
			writeAccessLevel: User.AccessUser
			possibleValues: [
				MbOption { description: "Nicht enthalten"; value: 0 },
				MbOption { description: "+ addieren"; value: 1 },
				MbOption { description: "- abziehen"; value: 2 }
			]
		}

		MbSpinBox {
			description: "Geräte-Instanz"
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
			description: "Position"
			bind: Utils.path(root.prefix, "/Position")
			show: roleItem.value === 1
			writeAccessLevel: User.AccessUser
			possibleValues: [
				MbOption { description: "AC-Eingang 1"; value: 0 },
				MbOption { description: "AC-Ausgang"; value: 1 },
				MbOption { description: "AC-Eingang 2"; value: 2 }
			]
		}

		MbItemOptions {
			description: "Wenn ein Shelly ausfällt"
			bind: Utils.path(root.prefix, "/OnFail")
			writeAccessLevel: User.AccessUser
			possibleValues: [
				MbOption { description: "Zähler abmelden (für ESS)"; value: 0 },
				MbOption { description: "Mit den übrigen weiterrechnen"; value: 1 }
			]
		}

		MbSwitch {
			name: "Aktiv"
			bind: Utils.path(root.prefix, "/Enabled")
			writeAccessLevel: User.AccessUser
		}

		MbOK {
			description: "Diesen virtuellen Zähler entfernen"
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
