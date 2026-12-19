import QtQuick
import Victron.GuiPlugins

PluginPage {
	id: root

	title: "Übertragung an Portal"

	PluginDataItem { id: statusItem; serviceType: "voelkmieterstrom"; path: "/Upload/StatusText" }
	PluginDataItem { id: enabledItem; serviceType: "voelkmieterstrom"; path: "/Upload/Enabled" }
	PluginDataItem { id: codeItem; serviceType: "voelkmieterstrom"; path: "/Upload/PairingCode" }
	PluginDataItem { id: sendItem; serviceType: "voelkmieterstrom"; path: "/Upload/SendNow" }

	PluginItemListView {
		PluginPrimaryListLabel {
			text: statusItem.valid ? statusItem.value : ""
			preferredVisible: statusItem.valid && statusItem.value !== ""
		}

		PluginListSwitch {
			text: "Zählerstände übertragen"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: "/Upload/Enabled"
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListTextField {
			text: "Kunden-ID"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: "/Upload/Customer"
			maximumLength: 24
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginPrimaryListLabel {
			text: "Geräte-Code zur Freigabe im Portal: " + (codeItem.valid ? codeItem.value : "")
			preferredVisible: codeItem.valid && codeItem.value !== ""
		}

		PluginListRadioButtonGroup {
			text: "Abstand der Messpunkte"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: "/Upload/IntervalMin"
			optionModel: [ { display: "1 Minute", value: 1 }, { display: "5 Minuten", value: 5 }, { display: "15 Minuten", value: 15 }, { display: "60 Minuten", value: 60 } ]
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListButton {
			text: "Jetzt übertragen"
			secondaryText: "Senden"
			onClicked: sendItem.setValue(1)
			preferredVisible: enabledItem.valid && enabledItem.value === 1
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListTextField {
			text: "Portal-Adresse"
			dataItem.serviceType: "voelkmieterstrom"
			dataItem.path: "/Upload/Url"
			maximumLength: 200
			writeAccessLevel: PluginAccessLevel.User
		}

	}
}
