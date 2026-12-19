// dbus-voelk-mieterstrom: Menue fuer die klassische Oberflaeche (gui-v1) des GX-Geraets.
// Diese Datei wird von install.sh nach /opt/victronenergy/gui/qml kopiert.
import QtQuick 1.1
import com.victron.velib 1.0
import "utils.js" as Utils

MbPage {
	id: root
	title: "Mieterstrom"

	property string svc: "com.victronenergy.voelkmieterstrom"
	property string qmlDir: "/opt/victronenergy/gui/qml/"
	property VBusItem statusItem: VBusItem { bind: Utils.path(svc, "/Status") }
	property VBusItem dirtyItem: VBusItem { bind: Utils.path(svc, "/Dirty") }
	property VBusItem applyItem: VBusItem { bind: Utils.path(svc, "/Apply") }
	property VBusItem discardItem: VBusItem { bind: Utils.path(svc, "/Discard") }
	property bool running: statusItem.valid
	property bool dirty: dirtyItem.valid && dirtyItem.value === 1

	model: VisibleItemModel {
		MbItemText {
			text: root.running ? statusItem.value : "Der Dienst dbus-voelk-mieterstrom läuft nicht."
			wrapMode: Text.WordWrap
			horizontalAlignment: Text.AlignHCenter
		}

		MbOK {
			description: "Änderungen übernehmen"
			value: "Speichern"
			show: root.dirty
			writeAccessLevel: User.AccessUser
			onClicked: applyItem.setValue(1)
		}

		MbOK {
			description: "Änderungen verwerfen"
			value: "Verwerfen"
			show: root.dirty
			writeAccessLevel: User.AccessUser
			onClicked: discardItem.setValue(1)
		}

		MbItemText {
			text: "Virtuelle Zähler (Summen)"
			show: root.running
		}

		MbSubMenu {
			property VBusItem nameItem: VBusItem { bind: Utils.path(root.svc, "/Virtuals/0/Name") }
			description: nameItem.valid && nameItem.value !== "" ? nameItem.value : "Virtueller Zähler 1"
			item.bind: Utils.path(root.svc, "/Virtuals/0/Summary")
			show: root.running
			writeAccessLevel: User.AccessUser
			onClicked: pageStack.push(root.qmlDir + "PageMieterstromVirtual.qml", { slotIndex: 0 })
		}

		MbSubMenu {
			property VBusItem nameItem: VBusItem { bind: Utils.path(root.svc, "/Virtuals/1/Name") }
			description: nameItem.valid && nameItem.value !== "" ? nameItem.value : "Virtueller Zähler 2"
			item.bind: Utils.path(root.svc, "/Virtuals/1/Summary")
			show: root.running
			writeAccessLevel: User.AccessUser
			onClicked: pageStack.push(root.qmlDir + "PageMieterstromVirtual.qml", { slotIndex: 1 })
		}

		MbSubMenu {
			property VBusItem nameItem: VBusItem { bind: Utils.path(root.svc, "/Virtuals/2/Name") }
			description: nameItem.valid && nameItem.value !== "" ? nameItem.value : "Virtueller Zähler 3"
			item.bind: Utils.path(root.svc, "/Virtuals/2/Summary")
			show: root.running
			writeAccessLevel: User.AccessUser
			onClicked: pageStack.push(root.qmlDir + "PageMieterstromVirtual.qml", { slotIndex: 2 })
		}

		MbSubMenu {
			property VBusItem nameItem: VBusItem { bind: Utils.path(root.svc, "/Virtuals/3/Name") }
			description: nameItem.valid && nameItem.value !== "" ? nameItem.value : "Virtueller Zähler 4"
			item.bind: Utils.path(root.svc, "/Virtuals/3/Summary")
			show: root.running
			writeAccessLevel: User.AccessUser
			onClicked: pageStack.push(root.qmlDir + "PageMieterstromVirtual.qml", { slotIndex: 3 })
		}

		MbItemText {
			text: "Zähler (Shelly oder Victron)"
			show: root.running
		}

		MbSubMenu {
			property VBusItem nameItem: VBusItem { bind: Utils.path(root.svc, "/Meters/0/Name") }
			description: nameItem.valid && nameItem.value !== "" ? nameItem.value : "Zähler 1"
			item.bind: Utils.path(root.svc, "/Meters/0/Summary")
			show: root.running
			writeAccessLevel: User.AccessUser
			onClicked: pageStack.push(root.qmlDir + "PageMieterstromMeter.qml", { slotIndex: 0 })
		}

		MbSubMenu {
			property VBusItem nameItem: VBusItem { bind: Utils.path(root.svc, "/Meters/1/Name") }
			description: nameItem.valid && nameItem.value !== "" ? nameItem.value : "Zähler 2"
			item.bind: Utils.path(root.svc, "/Meters/1/Summary")
			show: root.running
			writeAccessLevel: User.AccessUser
			onClicked: pageStack.push(root.qmlDir + "PageMieterstromMeter.qml", { slotIndex: 1 })
		}

		MbSubMenu {
			property VBusItem nameItem: VBusItem { bind: Utils.path(root.svc, "/Meters/2/Name") }
			description: nameItem.valid && nameItem.value !== "" ? nameItem.value : "Zähler 3"
			item.bind: Utils.path(root.svc, "/Meters/2/Summary")
			show: root.running
			writeAccessLevel: User.AccessUser
			onClicked: pageStack.push(root.qmlDir + "PageMieterstromMeter.qml", { slotIndex: 2 })
		}

		MbSubMenu {
			property VBusItem nameItem: VBusItem { bind: Utils.path(root.svc, "/Meters/3/Name") }
			description: nameItem.valid && nameItem.value !== "" ? nameItem.value : "Zähler 4"
			item.bind: Utils.path(root.svc, "/Meters/3/Summary")
			show: root.running
			writeAccessLevel: User.AccessUser
			onClicked: pageStack.push(root.qmlDir + "PageMieterstromMeter.qml", { slotIndex: 3 })
		}

		MbSubMenu {
			property VBusItem nameItem: VBusItem { bind: Utils.path(root.svc, "/Meters/4/Name") }
			description: nameItem.valid && nameItem.value !== "" ? nameItem.value : "Zähler 5"
			item.bind: Utils.path(root.svc, "/Meters/4/Summary")
			show: root.running
			writeAccessLevel: User.AccessUser
			onClicked: pageStack.push(root.qmlDir + "PageMieterstromMeter.qml", { slotIndex: 4 })
		}

		MbSubMenu {
			property VBusItem nameItem: VBusItem { bind: Utils.path(root.svc, "/Meters/5/Name") }
			description: nameItem.valid && nameItem.value !== "" ? nameItem.value : "Zähler 6"
			item.bind: Utils.path(root.svc, "/Meters/5/Summary")
			show: root.running
			writeAccessLevel: User.AccessUser
			onClicked: pageStack.push(root.qmlDir + "PageMieterstromMeter.qml", { slotIndex: 5 })
		}

		MbSubMenu {
			property VBusItem nameItem: VBusItem { bind: Utils.path(root.svc, "/Meters/6/Name") }
			description: nameItem.valid && nameItem.value !== "" ? nameItem.value : "Zähler 7"
			item.bind: Utils.path(root.svc, "/Meters/6/Summary")
			show: root.running
			writeAccessLevel: User.AccessUser
			onClicked: pageStack.push(root.qmlDir + "PageMieterstromMeter.qml", { slotIndex: 6 })
		}

		MbSubMenu {
			property VBusItem nameItem: VBusItem { bind: Utils.path(root.svc, "/Meters/7/Name") }
			description: nameItem.valid && nameItem.value !== "" ? nameItem.value : "Zähler 8"
			item.bind: Utils.path(root.svc, "/Meters/7/Summary")
			show: root.running
			writeAccessLevel: User.AccessUser
			onClicked: pageStack.push(root.qmlDir + "PageMieterstromMeter.qml", { slotIndex: 7 })
		}

		MbItemText {
			text: "Abrechnung"
			show: root.running
		}

		MbSubMenu {
			description: "Übertragung an Portal"
			item.bind: Utils.path(root.svc, "/Upload/Summary")
			show: root.running
			writeAccessLevel: User.AccessUser
			onClicked: pageStack.push(root.qmlDir + "PageMieterstromUpload.qml")
		}

		MbSpinBox {
			description: "Abfrageintervall"
			show: root.running
			writeAccessLevel: User.AccessUser
			item {
				bind: Utils.path(root.svc, "/Settings/PollIntervalMs")
				unit: "ms"
				decimals: 0
				step: 250
				min: 250
				max: 10000
			}
		}
	}
}
