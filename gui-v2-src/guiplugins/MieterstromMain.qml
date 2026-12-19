import QtQuick
import Victron.GuiPlugins

PluginPage {
	id: root

	title: "Mieterstrom"

	PluginDataItem { id: statusItem; serviceType: "voelkmieterstrom"; path: "/Status" }
	PluginDataItem { id: dirtyItem; serviceType: "voelkmieterstrom"; path: "/Dirty" }
	PluginDataItem { id: applyItem; serviceType: "voelkmieterstrom"; path: "/Apply" }
	PluginDataItem { id: discardItem; serviceType: "voelkmieterstrom"; path: "/Discard" }
	PluginDataItem { id: vName0; serviceType: "voelkmieterstrom"; path: "/Virtuals/0/Name" }
	PluginDataItem { id: vSum0; serviceType: "voelkmieterstrom"; path: "/Virtuals/0/Summary" }
	PluginDataItem { id: vName1; serviceType: "voelkmieterstrom"; path: "/Virtuals/1/Name" }
	PluginDataItem { id: vSum1; serviceType: "voelkmieterstrom"; path: "/Virtuals/1/Summary" }
	PluginDataItem { id: vName2; serviceType: "voelkmieterstrom"; path: "/Virtuals/2/Name" }
	PluginDataItem { id: vSum2; serviceType: "voelkmieterstrom"; path: "/Virtuals/2/Summary" }
	PluginDataItem { id: vName3; serviceType: "voelkmieterstrom"; path: "/Virtuals/3/Name" }
	PluginDataItem { id: vSum3; serviceType: "voelkmieterstrom"; path: "/Virtuals/3/Summary" }
	PluginDataItem { id: mName0; serviceType: "voelkmieterstrom"; path: "/Meters/0/Name" }
	PluginDataItem { id: mSum0; serviceType: "voelkmieterstrom"; path: "/Meters/0/Summary" }
	PluginDataItem { id: mName1; serviceType: "voelkmieterstrom"; path: "/Meters/1/Name" }
	PluginDataItem { id: mSum1; serviceType: "voelkmieterstrom"; path: "/Meters/1/Summary" }
	PluginDataItem { id: mName2; serviceType: "voelkmieterstrom"; path: "/Meters/2/Name" }
	PluginDataItem { id: mSum2; serviceType: "voelkmieterstrom"; path: "/Meters/2/Summary" }
	PluginDataItem { id: mName3; serviceType: "voelkmieterstrom"; path: "/Meters/3/Name" }
	PluginDataItem { id: mSum3; serviceType: "voelkmieterstrom"; path: "/Meters/3/Summary" }
	PluginDataItem { id: mName4; serviceType: "voelkmieterstrom"; path: "/Meters/4/Name" }
	PluginDataItem { id: mSum4; serviceType: "voelkmieterstrom"; path: "/Meters/4/Summary" }
	PluginDataItem { id: mName5; serviceType: "voelkmieterstrom"; path: "/Meters/5/Name" }
	PluginDataItem { id: mSum5; serviceType: "voelkmieterstrom"; path: "/Meters/5/Summary" }
	PluginDataItem { id: mName6; serviceType: "voelkmieterstrom"; path: "/Meters/6/Name" }
	PluginDataItem { id: mSum6; serviceType: "voelkmieterstrom"; path: "/Meters/6/Summary" }
	PluginDataItem { id: mName7; serviceType: "voelkmieterstrom"; path: "/Meters/7/Name" }
	PluginDataItem { id: mSum7; serviceType: "voelkmieterstrom"; path: "/Meters/7/Summary" }

	PluginDataItem { id: uploadSum; serviceType: "voelkmieterstrom"; path: "/Upload/Summary" }

	readonly property bool running: statusItem.valid
	readonly property bool dirty: dirtyItem.valid && dirtyItem.value === 1

	PluginItemListView {
		PluginPrimaryListLabel {
			text: root.running ? statusItem.value : "Der Dienst dbus-voelk-mieterstrom läuft nicht."
		}

		PluginListButton {
			text: "Änderungen übernehmen"
			secondaryText: "Speichern"
			onClicked: applyItem.setValue(1)
			preferredVisible: root.dirty
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListButton {
			text: "Änderungen verwerfen"
			secondaryText: "Verwerfen"
			onClicked: discardItem.setValue(1)
			preferredVisible: root.dirty
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginSettingsListHeader {
			text: "Virtuelle Zähler (Summe mehrerer Zähler)"
			preferredVisible: root.running
		}

		PluginListNavigation {
			text: vName0.valid && vName0.value !== "" ? vName0.value : "Virtueller Zähler 1"
			secondaryText: vSum0.valid ? vSum0.value : ""
			pageUrl: Qt.resolvedUrl("MieterstromVirtual.qml")
			pageProperties: ({ slotIndex: 0 })
			preferredVisible: root.running
		}

		PluginListNavigation {
			text: vName1.valid && vName1.value !== "" ? vName1.value : "Virtueller Zähler 2"
			secondaryText: vSum1.valid ? vSum1.value : ""
			pageUrl: Qt.resolvedUrl("MieterstromVirtual.qml")
			pageProperties: ({ slotIndex: 1 })
			preferredVisible: root.running
		}

		PluginListNavigation {
			text: vName2.valid && vName2.value !== "" ? vName2.value : "Virtueller Zähler 3"
			secondaryText: vSum2.valid ? vSum2.value : ""
			pageUrl: Qt.resolvedUrl("MieterstromVirtual.qml")
			pageProperties: ({ slotIndex: 2 })
			preferredVisible: root.running
		}

		PluginListNavigation {
			text: vName3.valid && vName3.value !== "" ? vName3.value : "Virtueller Zähler 4"
			secondaryText: vSum3.valid ? vSum3.value : ""
			pageUrl: Qt.resolvedUrl("MieterstromVirtual.qml")
			pageProperties: ({ slotIndex: 3 })
			preferredVisible: root.running
		}

		PluginSettingsListHeader {
			text: "Zähler (Shelly oder Victron)"
			preferredVisible: root.running
		}

		PluginListNavigation {
			text: mName0.valid && mName0.value !== "" ? mName0.value : "Zähler 1"
			secondaryText: mSum0.valid ? mSum0.value : ""
			pageUrl: Qt.resolvedUrl("MieterstromMeter.qml")
			pageProperties: ({ slotIndex: 0 })
			preferredVisible: root.running
		}

		PluginListNavigation {
			text: mName1.valid && mName1.value !== "" ? mName1.value : "Zähler 2"
			secondaryText: mSum1.valid ? mSum1.value : ""
			pageUrl: Qt.resolvedUrl("MieterstromMeter.qml")
			pageProperties: ({ slotIndex: 1 })
			preferredVisible: root.running
		}

		PluginListNavigation {
			text: mName2.valid && mName2.value !== "" ? mName2.value : "Zähler 3"
			secondaryText: mSum2.valid ? mSum2.value : ""
			pageUrl: Qt.resolvedUrl("MieterstromMeter.qml")
			pageProperties: ({ slotIndex: 2 })
			preferredVisible: root.running
		}

		PluginListNavigation {
			text: mName3.valid && mName3.value !== "" ? mName3.value : "Zähler 4"
			secondaryText: mSum3.valid ? mSum3.value : ""
			pageUrl: Qt.resolvedUrl("MieterstromMeter.qml")
			pageProperties: ({ slotIndex: 3 })
			preferredVisible: root.running
		}

		PluginListNavigation {
			text: mName4.valid && mName4.value !== "" ? mName4.value : "Zähler 5"
			secondaryText: mSum4.valid ? mSum4.value : ""
			pageUrl: Qt.resolvedUrl("MieterstromMeter.qml")
			pageProperties: ({ slotIndex: 4 })
			preferredVisible: root.running
		}

		PluginListNavigation {
			text: mName5.valid && mName5.value !== "" ? mName5.value : "Zähler 6"
			secondaryText: mSum5.valid ? mSum5.value : ""
			pageUrl: Qt.resolvedUrl("MieterstromMeter.qml")
			pageProperties: ({ slotIndex: 5 })
			preferredVisible: root.running
		}

		PluginListNavigation {
			text: mName6.valid && mName6.value !== "" ? mName6.value : "Zähler 7"
			secondaryText: mSum6.valid ? mSum6.value : ""
			pageUrl: Qt.resolvedUrl("MieterstromMeter.qml")
			pageProperties: ({ slotIndex: 6 })
			preferredVisible: root.running
		}

		PluginListNavigation {
			text: mName7.valid && mName7.value !== "" ? mName7.value : "Zähler 8"
			secondaryText: mSum7.valid ? mSum7.value : ""
			pageUrl: Qt.resolvedUrl("MieterstromMeter.qml")
			pageProperties: ({ slotIndex: 7 })
			preferredVisible: root.running
		}

		PluginSettingsListHeader {
			text: "Abrechnung"
			preferredVisible: root.running
		}

		PluginListNavigation {
			text: "Übertragung an Portal"
			secondaryText: uploadSum.valid ? uploadSum.value : ""
			pageUrl: Qt.resolvedUrl("MieterstromUpload.qml")
			preferredVisible: root.running
		}

		PluginListSpinBox {
			text: "Abfrageintervall"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: "/Settings/PollIntervalMs"
			from: 250
			to: 10000
			stepSize: 250
			suffix: " ms"
			preferredVisible: root.running
			writeAccessLevel: PluginAccessLevel.User
		}

	}
}
