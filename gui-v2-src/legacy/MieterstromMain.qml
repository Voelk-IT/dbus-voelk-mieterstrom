import QtQuick
import Victron.VenusOS

Page {
	id: root

	title: "Mieterstrom"

	readonly property string svc: BackendConnection.serviceUidForType("voelkmieterstrom")
	VeQuickItem { id: statusItem; uid: root.svc + "/Status" }
	VeQuickItem { id: dirtyItem; uid: root.svc + "/Dirty" }
	VeQuickItem { id: applyItem; uid: root.svc + "/Apply" }
	VeQuickItem { id: discardItem; uid: root.svc + "/Discard" }
	VeQuickItem { id: vName0; uid: root.svc + "/Virtuals/0/Name" }
	VeQuickItem { id: vSum0; uid: root.svc + "/Virtuals/0/Summary" }
	VeQuickItem { id: vName1; uid: root.svc + "/Virtuals/1/Name" }
	VeQuickItem { id: vSum1; uid: root.svc + "/Virtuals/1/Summary" }
	VeQuickItem { id: vName2; uid: root.svc + "/Virtuals/2/Name" }
	VeQuickItem { id: vSum2; uid: root.svc + "/Virtuals/2/Summary" }
	VeQuickItem { id: vName3; uid: root.svc + "/Virtuals/3/Name" }
	VeQuickItem { id: vSum3; uid: root.svc + "/Virtuals/3/Summary" }
	VeQuickItem { id: mName0; uid: root.svc + "/Meters/0/Name" }
	VeQuickItem { id: mSum0; uid: root.svc + "/Meters/0/Summary" }
	VeQuickItem { id: mName1; uid: root.svc + "/Meters/1/Name" }
	VeQuickItem { id: mSum1; uid: root.svc + "/Meters/1/Summary" }
	VeQuickItem { id: mName2; uid: root.svc + "/Meters/2/Name" }
	VeQuickItem { id: mSum2; uid: root.svc + "/Meters/2/Summary" }
	VeQuickItem { id: mName3; uid: root.svc + "/Meters/3/Name" }
	VeQuickItem { id: mSum3; uid: root.svc + "/Meters/3/Summary" }
	VeQuickItem { id: mName4; uid: root.svc + "/Meters/4/Name" }
	VeQuickItem { id: mSum4; uid: root.svc + "/Meters/4/Summary" }
	VeQuickItem { id: mName5; uid: root.svc + "/Meters/5/Name" }
	VeQuickItem { id: mSum5; uid: root.svc + "/Meters/5/Summary" }
	VeQuickItem { id: mName6; uid: root.svc + "/Meters/6/Name" }
	VeQuickItem { id: mSum6; uid: root.svc + "/Meters/6/Summary" }
	VeQuickItem { id: mName7; uid: root.svc + "/Meters/7/Name" }
	VeQuickItem { id: mSum7; uid: root.svc + "/Meters/7/Summary" }
	VeQuickItem { id: uploadSum; uid: root.svc + "/Upload/Summary" }

	readonly property bool running: statusItem.valid
	readonly property bool dirty: dirtyItem.valid && dirtyItem.value === 1

	GradientListView {
		model: VisibleItemModel {
			PrimaryListLabel {
				text: root.running ? statusItem.value : "Der Dienst dbus-voelk-mieterstrom läuft nicht."
			}

			ListButton {
				text: "Änderungen übernehmen"
				secondaryText: "Speichern"
				onClicked: applyItem.setValue(1)
				preferredVisible: root.dirty
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListButton {
				text: "Änderungen verwerfen"
				secondaryText: "Verwerfen"
				onClicked: discardItem.setValue(1)
				preferredVisible: root.dirty
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			SettingsListHeader {
				text: "Virtuelle Zähler (Summe mehrerer Zähler)"
				preferredVisible: root.running
			}

			ListNavigation {
				text: vName0.valid && vName0.value !== "" ? vName0.value : "Virtueller Zähler 1"
				secondaryText: vSum0.valid ? vSum0.value : ""
				onClicked: Global.pageManager.pushPage("qrc:/Mieterstrom/MieterstromVirtual.qml", { slotIndex: 0 })
				preferredVisible: root.running
			}

			ListNavigation {
				text: vName1.valid && vName1.value !== "" ? vName1.value : "Virtueller Zähler 2"
				secondaryText: vSum1.valid ? vSum1.value : ""
				onClicked: Global.pageManager.pushPage("qrc:/Mieterstrom/MieterstromVirtual.qml", { slotIndex: 1 })
				preferredVisible: root.running
			}

			ListNavigation {
				text: vName2.valid && vName2.value !== "" ? vName2.value : "Virtueller Zähler 3"
				secondaryText: vSum2.valid ? vSum2.value : ""
				onClicked: Global.pageManager.pushPage("qrc:/Mieterstrom/MieterstromVirtual.qml", { slotIndex: 2 })
				preferredVisible: root.running
			}

			ListNavigation {
				text: vName3.valid && vName3.value !== "" ? vName3.value : "Virtueller Zähler 4"
				secondaryText: vSum3.valid ? vSum3.value : ""
				onClicked: Global.pageManager.pushPage("qrc:/Mieterstrom/MieterstromVirtual.qml", { slotIndex: 3 })
				preferredVisible: root.running
			}

			SettingsListHeader {
				text: "Zähler (Shelly oder Victron)"
				preferredVisible: root.running
			}

			ListNavigation {
				text: mName0.valid && mName0.value !== "" ? mName0.value : "Zähler 1"
				secondaryText: mSum0.valid ? mSum0.value : ""
				onClicked: Global.pageManager.pushPage("qrc:/Mieterstrom/MieterstromMeter.qml", { slotIndex: 0 })
				preferredVisible: root.running
			}

			ListNavigation {
				text: mName1.valid && mName1.value !== "" ? mName1.value : "Zähler 2"
				secondaryText: mSum1.valid ? mSum1.value : ""
				onClicked: Global.pageManager.pushPage("qrc:/Mieterstrom/MieterstromMeter.qml", { slotIndex: 1 })
				preferredVisible: root.running
			}

			ListNavigation {
				text: mName2.valid && mName2.value !== "" ? mName2.value : "Zähler 3"
				secondaryText: mSum2.valid ? mSum2.value : ""
				onClicked: Global.pageManager.pushPage("qrc:/Mieterstrom/MieterstromMeter.qml", { slotIndex: 2 })
				preferredVisible: root.running
			}

			ListNavigation {
				text: mName3.valid && mName3.value !== "" ? mName3.value : "Zähler 4"
				secondaryText: mSum3.valid ? mSum3.value : ""
				onClicked: Global.pageManager.pushPage("qrc:/Mieterstrom/MieterstromMeter.qml", { slotIndex: 3 })
				preferredVisible: root.running
			}

			ListNavigation {
				text: mName4.valid && mName4.value !== "" ? mName4.value : "Zähler 5"
				secondaryText: mSum4.valid ? mSum4.value : ""
				onClicked: Global.pageManager.pushPage("qrc:/Mieterstrom/MieterstromMeter.qml", { slotIndex: 4 })
				preferredVisible: root.running
			}

			ListNavigation {
				text: mName5.valid && mName5.value !== "" ? mName5.value : "Zähler 6"
				secondaryText: mSum5.valid ? mSum5.value : ""
				onClicked: Global.pageManager.pushPage("qrc:/Mieterstrom/MieterstromMeter.qml", { slotIndex: 5 })
				preferredVisible: root.running
			}

			ListNavigation {
				text: mName6.valid && mName6.value !== "" ? mName6.value : "Zähler 7"
				secondaryText: mSum6.valid ? mSum6.value : ""
				onClicked: Global.pageManager.pushPage("qrc:/Mieterstrom/MieterstromMeter.qml", { slotIndex: 6 })
				preferredVisible: root.running
			}

			ListNavigation {
				text: mName7.valid && mName7.value !== "" ? mName7.value : "Zähler 8"
				secondaryText: mSum7.valid ? mSum7.value : ""
				onClicked: Global.pageManager.pushPage("qrc:/Mieterstrom/MieterstromMeter.qml", { slotIndex: 7 })
				preferredVisible: root.running
			}

			SettingsListHeader {
				text: "Abrechnung"
				preferredVisible: root.running
			}

			ListNavigation {
				text: "Übertragung an Portal"
				secondaryText: uploadSum.valid ? uploadSum.value : ""
				onClicked: Global.pageManager.pushPage("qrc:/Mieterstrom/MieterstromUpload.qml", {})
				preferredVisible: root.running
			}

			ListSpinBox {
				text: "Abfrageintervall"
				dataItem.uid: root.svc + "/Settings/PollIntervalMs"
				from: 250
				to: 10000
				stepSize: 250
				suffix: " ms"
				preferredVisible: root.running
				writeAccessLevel: VenusOS.User_AccessType_User
			}

		}
	}
}
