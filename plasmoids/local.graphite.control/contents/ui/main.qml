import QtQuick
import QtQuick.Controls.Basic as C
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.plasma5support as Support
import org.kde.kirigami as K
import org.kde.plasma.private.volume as Audio
import org.kde.plasma.private.batterymonitor
import org.kde.plasma.private.battery
import org.kde.plasma.private.brightnesscontrolplugin
import org.kde.bluezqt as BT
import org.kde.plasma.networkmanagement as NM
import org.kde.kcmutils as KCM

PlasmoidItem {
    id: root
    preferredRepresentation: compactRepresentation
    readonly property color accent: Plasmoid.configuration.accent || "#c3d7d0"
    readonly property real glass: Math.max(.98,(Plasmoid.configuration.glass || 85)/100)
    readonly property var sink: Audio.PreferredDevice.sink
    readonly property var mic: Audio.PreferredDevice.source
    toolTipMainText: "Центр управления"
    toolTipSubText: "Сеть, экран, звук и питание"
    NM.EnabledConnections {id: radio}
    NM.AvailableDevices {id: devices}
    NM.Handler {id: nm}
    PowerProfilesControl {id: profiles; isSilent:true}
    BatteryControlModel {id: battery}
    ScreenBrightnessControl {id: screenLight; isSilent:true}
    Support.DataSource {
        id: launch
        engine:"executable"; connectedSources:[]
        onNewData:(source,data)=>disconnectSource(source)
    }
    function settings() {
        launch.connectSource("/usr/bin/gtk-launch local.graphite.settings")
        root.expanded=false
    }
    function details(page) {
        KCM.KCMLauncher.openSystemSettings(page)
        root.expanded=false
    }
    compactRepresentation: Item {
        implicitWidth:34;implicitHeight:30
        Layout.preferredWidth:34;Layout.minimumWidth:30;Layout.maximumWidth:38
        Rectangle {
            anchors.centerIn:parent;width:29;height:25;radius:9
            color:hot.containsMouse||root.expanded?"#33c7e7db":"transparent"
            Repeater {
                model:2
                Rectangle {
                    required property int index
                    x:6;y:index?15:7;width:17;height:2;radius:1;color:root.accent
                    Rectangle {x:parent.index?9:2;y:-2;width:6;height:6;radius:3;color:root.accent;border.color:"#273533"}
                }
            }
        }
        MouseArea {
            id:hot; anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor
            property bool wasOpen
            onPressed:wasOpen=root.expanded
            onClicked:root.expanded=!wasOpen
        }
    }
    component Caption: Text {
        font.family:"Noto Sans";font.pixelSize:14;color:"#ecf2ef";textFormat:Text.PlainText
        verticalAlignment:Text.AlignVCenter;elide:Text.ElideRight
    }
    component Button: C.AbstractButton {
        id:b
        property bool lit:false
        property string symbol:""
        property color ink:lit?"#192825":"#e6eeea"
        property color base:lit?root.accent:"#1cffffff"
        hoverEnabled:true
        background:Rectangle {
            radius:Math.min(16,height/2)
            color:b.down?Qt.darker(b.base,1.3):b.hovered?Qt.lighter(b.base,1.2):b.base
            border.color:b.activeFocus?"#fafffa":"#20effffc"
            Behavior on color {ColorAnimation{duration:120}}
        }
        opacity:enabled?1:.4
        contentItem:Item {
            K.Icon {anchors.centerIn:parent;visible:b.symbol!=="";source:b.symbol;width:20;height:20;color:b.ink;isMask:true}
            Caption {anchors.centerIn:parent;visible:b.symbol==="";text:b.text;color:b.ink;font.weight:Font.Medium;font.pixelSize:13}
        }
        Accessible.name:text
        C.ToolTip.visible:hovered && symbol!=="";C.ToolTip.text:text;C.ToolTip.delay:550
    }
    component Tile: Rectangle {
        id:tile
        required property string name
        required property string page
        required property string symbol
        required property bool on
        required property bool available
        signal toggle()
        width:182;height:78;radius:20
        color:on?root.accent:"#1affffff"
        border.color:"#25e6f4f0"
        Button {
            width:135;height:78;base:"transparent";text:tile.name
            enabled:tile.available
            background:Rectangle{radius:20;color:parent.hovered?"#20ffffff":"transparent";border.color:parent.activeFocus?"#ffffff":"transparent"}
            contentItem:Item {
                K.Icon{x:14;y:27;width:23;height:23;source:tile.symbol;isMask:true;color:tile.on?"#203731":root.accent}
                Caption{x:46;y:15;height:24;text:tile.name;font.weight:Font.DemiBold;color:tile.on?"#132622":"#edf4ef"}
                Caption{x:46;y:39;height:22;text:!tile.available?"Недоступно":tile.on?"Включён":"Выключен";font.pixelSize:12;color:tile.on?"#344d47":"#bac9c4"}
            }
            onClicked:tile.toggle()
        }
        Button {
            x:138;y:22;width:34;height:34;symbol:"go-next-symbolic"
            text:"Настройки · "+tile.name
            base:tile.on?"#15152221":"#17ffffff";ink:tile.on?"#1b2826":"#ecf3f1"
            onClicked:root.details(tile.page)
        }
    }
    component Level: Item {
        id:level
        required property string title
        required property string symbol
        required property real fraction
        property bool muted:false
        signal setLevel(real amount)
        signal action()
        width:374;height:62
        Button {x:0;y:9;width:43;height:43;symbol:level.symbol;text:level.title;lit:!level.muted;onClicked:level.action()}
        Caption {x:58;y:4;height:22;text:level.title;width:210}
        Caption {anchors.right:parent.right;y:4;height:22;text:level.muted?"Без звука":Math.round(level.fraction*100)+"%";color:root.accent;font.pixelSize:13}
        C.Slider {
            id:slider;x:57;y:25;width:317;height:30;padding:0
            value:level.fraction;stepSize:.01;Accessible.name:level.title
            onMoved:level.setLevel(value)
            background:Rectangle {
                x:0;y:11;width:slider.availableWidth;height:8;radius:4;color:"#30ffffff"
                Rectangle {width:parent.width*slider.visualPosition;height:8;radius:4;color:root.accent;opacity:level.muted ? .4 : 1}
            }
            handle:Rectangle {x:slider.visualPosition*(slider.availableWidth-width);y:7;width:16;height:16;radius:8;color:slider.pressed||slider.activeFocus?"white":root.accent;border.color:"#600b1411"}
        }
    }
    fullRepresentation: Item {
        id:frame
        implicitWidth:414;implicitHeight:panel.height
        Layout.preferredWidth:414; Layout.preferredHeight:panel.height
        Layout.minimumWidth:380; Layout.minimumHeight:panel.height
        Rectangle {
            id:panel;width:414;height:stack.height+40;radius:26
            anchors.centerIn:parent;scale:Math.min(1,frame.width/width,frame.height/height)
            gradient:Gradient{GradientStop{position:0;color:Qt.rgba(.19,.225,.225,root.glass)}GradientStop{position:1;color:Qt.rgba(.065,.085,.09,root.glass)}}
            border.color:"#35f2fdf6"
            Column {
                id:stack;x:20;y:20;spacing:16
                Item {
                    width:374;height:38
                    Caption {y:3;text:"Управление";font.pixelSize:22;font.weight:Font.Medium}
                    Caption {anchors.right:settingsButton.left;anchors.rightMargin:14;height:38;text:battery.hasInternalBatteries?(battery.pluggedIn?"Сеть  ·  ":"")+battery.percent+"%":"";color:root.accent}
                    Button {id:settingsButton;anchors.right:parent.right;width:38;height:38;symbol:"configure-symbolic";text:"WayneGraphite Settings";onClicked:root.settings()}
                }
                Row {
                    spacing:10
                    Tile {name:"Wi-Fi";symbol:"network-wireless-signal-excellent-symbolic";page:"kcm_networkmanagement"
                        available:radio.wirelessHwEnabled && devices.wirelessDeviceAvailable
                        on:radio.wirelessEnabled && available
                        onToggle:nm.enableWireless(!on)}
                    Tile {name:"Bluetooth";symbol:"network-bluetooth-symbolic";page:"kcm_bluetooth"
                        available:BT.Manager.bluetoothBlocked || BT.Manager.adapters.length>0
                        on:BT.Manager.bluetoothOperational
                        onToggle:{
                            const enable=!on
                            BT.Manager.bluetoothBlocked=!enable
                            BT.Manager.adapters.forEach(a=>a.powered=enable)
                        }}
                }
                Column {
                    Repeater {
                        model:screenLight.displays
                        Level {
                            required property string displayName
                            required property int brightness
                            required property int maxBrightness
                            title:"Яркость";symbol:"video-display-brightness"
                            fraction:brightness/Math.max(1,maxBrightness)
                            onSetLevel:amount=>screenLight.setBrightness(displayName,Math.round(Math.max(.02,amount)*maxBrightness))
                            onAction:root.details("kcm_kscreen")
                        }
                    }
                    Repeater {
                        model:[root.sink,root.mic]
                        Level {
                            required property int index
                            required property var modelData
                            title:index?"Микрофон":"Громкость"
                            enabled:!!modelData
                            muted:modelData?.muted??true
                            fraction:(modelData?.volume??0)/Audio.PulseAudio.NormalVolume
                            symbol:index?(muted?"microphone-sensitivity-muted":"microphone-sensitivity-high"):(muted?"audio-volume-muted":"audio-volume-high")
                            onAction:modelData.muted=!modelData.muted
                            onSetLevel:amount=>{modelData.volume=Math.round(amount*Audio.PulseAudio.NormalVolume)}
                        }
                    }
                }
                Rectangle {width:374;height:1;color:"#24ffffff"}
                Column {
                    spacing:12
                    Caption{text:"Режим питания";font.weight:Font.Medium}
                    Row {
                        spacing:7
                        Repeater {
                            model:["power-saver","balanced","performance"]
                            Button {
                                required property int index
                                required property string modelData
                                width:[108,102,150][index];height:41
                                text:["Экономия","Баланс","Максимум"][index]
                                lit:profiles.activeProfile===modelData
                                enabled:profiles.profiles.includes(modelData)
                                onClicked:profiles.setProfile(modelData)
                            }
                        }
                    }
                    Caption{visible:profiles.profileError!=="";text:profiles.profileError;width:374;color:"#efc39e"}
                }
                Row {
                    spacing:10
                    Button {text:"Звук и устройства";width:182;height:38;onClicked:root.details("kcm_pulseaudio")}
                    Button {text:"Параметры питания";width:182;height:38;onClicked:root.details("kcm_powerdevilprofilesconfig")}
                }
            }
        }
    }
}
