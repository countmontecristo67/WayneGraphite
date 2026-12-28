import org.kde.plasma.private.volume as Audio
import org.kde.plasma.private.brightnesscontrolplugin
import org.kde.plasma.workspace.keyboardlayout 1.0
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.private.mpris as Mpris
import org.kde.plasma.private.battery
import org.kde.notificationmanager as N
import org.kde.taskmanager as Tasks
import org.kde.activities as Activities
import org.kde.plasma.plasma5support as Support
import org.kde.kirigami as K
PlasmoidItem {
    readonly property color accent: Plasmoid.configuration.accent || "#c3d7d0"
    readonly property real glass: (Plasmoid.configuration.glass || 85)/100

    id:root
    readonly property bool motion: Plasmoid.configuration.motion
    property string signalName: ""
    property string signalIcon: ""
    property int level: -1
    property bool observing: false
    Timer { interval: 1800; running: true; onTriggered: root.observing=true }
    Timer { id: linger; interval: 1700 }
    function report(icon, name, percentage) {
        if (!observing) return
        signalName=name
        signalIcon=icon
        level=percentage
        linger.restart()
    }
    property int leftSec:0
    readonly property double end: Number(Plasmoid.configuration.deadline)
    function tick() { leftSec=Math.max(0,Math.ceil((end-Date.now())/1000)) }
    onEndChanged:tick()
    Timer {interval:1000;repeat:true;running:root.leftSec>0;onTriggered:root.tick()}
    readonly property string countdown: (Plasmoid.configuration.minutes===5?"Перерыв  ":"Фокус  ")+Math.floor(leftSec/60)+":"+("0"+leftSec%60).slice(-2)
    function audioEvent(device,isMic) {
        if (!device) return
        const v=Math.round(device.volume*100/Audio.PulseAudio.NormalVolume)
        const label=isMic?"Микрофон":"Звук"
        report(isMic?(device.muted?"microphone-sensitivity-muted":"microphone-sensitivity-high"):(device.muted?"audio-volume-muted":"audio-volume-high"),device.muted?label+" выключен":label+"  "+v+"%",device.muted?0:v)
    }
    Connections {
        target:Audio.PreferredDevice.sink
        function onVolumeChanged(){root.audioEvent(target,false)}
        function onMutedChanged(){root.audioEvent(target,false)}
    }
    Connections {
        target:Audio.PreferredDevice.source
        function onVolumeChanged(){root.audioEvent(target,true)}
        function onMutedChanged(){root.audioEvent(target,true)}
    }
    KeyboardLayout {
        id:layoutInfo
        onLayoutChanged:{
            const lang=layoutsList[layout]
            if(lang) root.report("input-keyboard-symbolic","Раскладка  ·  "+(lang.displayName||lang.shortName).toUpperCase(),-1)
        }
    }
    ScreenBrightnessControl { id: displays }
    Instantiator {
        model:displays.displays
        delegate:QtObject {
            required property int brightness
            required property int maxBrightness
            onBrightnessChanged:if(maxBrightness>0) {
                const v=Math.round(100*brightness/maxBrightness)
                root.report("video-display-brightness","Яркость  "+v+"%",v)
            }
        }
    }
    Mpris.Mpris2Model {id:media}
    BatteryControlModel {id:power;onPluggedInChanged:flash.restart()}
    readonly property var roomIds: [
        "@ROOM_1@",
        "@ROOM_2@",
        "@ROOM_3@",
        "@ROOM_4@"
    ]
    Activities.ActivityModel { id: switcher; shownStates: "Running" }
    Tasks.ActivityInfo {
        id: rooms
        onCurrentActivityChanged: {
            if (rooms.currentActivity === root.roomIds[0]) folderRefresh.restart()
            if (root.expanded) root.expanded = false
            roomFlash.restart()
        }
    }
    Timer { id: roomFlash; interval: 1800 }
    // KDE recreates the Folder View on activity changes. Wait for KIO to list it.
    Timer {
        id: folderRefresh
        interval: 1100
        onTriggered: if (rooms.currentActivity === root.roomIds[0])
            refresh.connectSource("/usr/bin/python3 -I @HOME@/.local/share/WayneGraphite/tools/refresh.py")
    }
    Support.DataSource {
        id: refresh
        engine: "executable"
        connectedSources: []
        onNewData: (source, data) => disconnectSource(source)
    }
    N.Notifications {id:alerts;showExpired:true;showDismissed:true;showJobs:true;onUnreadNotificationsCountChanged:if(unreadNotificationsCount>0)ping.restart()}
    Timer {id:flash;interval:3500}
    Timer {id:ping;interval:3200}
    readonly property var p:media.currentPlayer
    readonly property bool playing:p?.playbackStatus===Mpris.PlaybackStatus.Playing
    readonly property string room:rooms.activityName(rooms.currentActivity)||"Работа"
    readonly property int n:alerts.unreadNotificationsCount
    readonly property bool job:alerts.activeJobsCount>0
    readonly property bool trackShown:playing && !(linger.running||flash.running||roomFlash.running||ping.running||job||leftSec>0)
    readonly property string label: {
        if(linger.running) return signalName
        if(flash.running) return power.pluggedIn?"Питание подключено":"От батареи"
        if(roomFlash.running) return room
        if(ping.running && n>0) return "Уведомления  ·  "+n
        if(job) return "Задачи  ·  "+alerts.jobsPercentage+"%"
        if(leftSec>0) return countdown
        return playing?(p.track||p.identity):room
    }
    readonly property int progress: linger.running?level:job?alerts.jobsPercentage:-1
    readonly property string glyph: {
        if(linger.running) return signalIcon
        if(flash.running) return "battery-symbolic"
        if(roomFlash.running) return "view-grid-symbolic"
        if(ping.running && n>0) return "notifications-symbolic"
        if(job) return "download-symbolic"
        if(leftSec>0) return "chronometer"
        return n?"notifications-symbolic":"view-grid-symbolic"
    }
    preferredRepresentation:compactRepresentation
    toolTipMainText:playing?(p.track||room):room
    toolTipSubText: room + "  ·  Комнаты и музыка" + (p ? "\nСредняя кнопка — пуск или пауза" : "")
    toolTipTextFormat:Text.PlainText
    compactRepresentation:Item {
        id:compact
        readonly property real desired:Math.min(348,Math.max(root.progress>=0?230:152,title.implicitWidth+103))
        Layout.preferredWidth:desired
        Layout.minimumWidth:122
        Layout.maximumWidth:360
        implicitWidth:desired;implicitHeight:30
        Rectangle {
            anchors.centerIn:parent;height:Math.max(24,Math.min(parent.height,30));width:Math.min(compact.desired,parent.width)
            radius:height/2;color:pointer.containsMouse||root.expanded?"#0e1515":"#080b0c"
            border.color:pointer.containsMouse?"#73929792":"#334a5452"
            Behavior on width {NumberAnimation{duration:root.motion?230:0;easing.type:Easing.OutCubic}}
            Item {
                x:12;width:19;height:parent.height
                Row {
                    anchors.centerIn:parent;spacing:2;visible:root.trackShown
                    Repeater {
                        model:4
                        Rectangle {
                            required property int index
                            width:2;radius:1;color:root.accent;height:5+index%3*3
                            anchors.verticalCenter:parent.verticalCenter
                            SequentialAnimation on height {
                                running:root.trackShown && root.motion;loops:Animation.Infinite
                                NumberAnimation {to:11+index%2*4;duration:350+index*48;easing.type:Easing.InOutSine}
                                NumberAnimation {to:4;duration:245+index*61;easing.type:Easing.InOutSine}
                            }
                        }
                    }
                }
                K.Icon {visible:!root.trackShown;anchors.centerIn:parent;source:root.glyph;width:15;height:15;isMask:true;color:"#bed4cc"}
            }
            Text {
                id:title;anchors.verticalCenter:parent.verticalCenter;anchors.verticalCenterOffset:root.progress>=0?-2:0;x:39;width:Math.max(1,parent.width-94)
                text:root.label;elide:Text.ElideRight;textFormat:Text.PlainText
                horizontalAlignment:Text.AlignHCenter;font.pixelSize:13;font.weight:Font.Medium;color:"#edf4f1"
            }
            Rectangle {
                x:39;y:parent.height-5;width:Math.max(1,parent.width-94);height:2;radius:1
                visible:root.progress>=0;color:"#40ffffff"
                Rectangle {height:2;radius:1;width:parent.width*Math.min(1,Math.max(0,root.progress/100));color:root.accent
                    Behavior on width {NumberAnimation{duration:root.motion?100:0}}
                }
            }
            Rectangle {visible:root.n>0;anchors.verticalCenter:parent.verticalCenter;x:parent.width-51;width:5;height:5;radius:3;color:"#ebc998"}
            Text {anchors.verticalCenter:parent.verticalCenter;anchors.right:parent.right;anchors.rightMargin:11;text:power.hasInternalBatteries?power.percent+"%":"♪";color:power.pluggedIn?"#c3e1d3":"#d6dbdd";font.pixelSize:12}
            MouseArea {
                id:pointer;anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor
                acceptedButtons:Qt.LeftButton|Qt.MiddleButton
                property bool opened:false
                onPressed:opened=root.expanded
                onClicked:mouse=>{if(mouse.button===Qt.MiddleButton)root.p?.PlayPause();else root.expanded=!opened}
            }
        }
    }
    fullRepresentation: Item {
        id: popup
        implicitWidth: 432
        implicitHeight: 258
        Layout.preferredWidth: implicitWidth
        Layout.preferredHeight: implicitHeight
        Layout.minimumWidth: 350
        Layout.minimumHeight: 210
        Item {
            anchors.centerIn: parent
            width: 432
            height: 258
            scale: Math.min(popup.width / width, popup.height / height)
            Row {
                width: parent.width
                spacing: 6
                Repeater {
                    model: root.roomIds
                    Rectangle {
                        id: tab
                        required property string modelData
                        required property int index
                        readonly property bool selected: rooms.currentActivity === modelData
                        readonly property string roomName: info.name || rooms.activityName(modelData) || ["Работа", "Студия", "Разработка", "Дзен"][index]
                        width: [99, 99, 123, 93][index]
                        height: 42
                        radius: 16
                        color: selected ? root.accent : hover.containsMouse ? "#465151" : "#303737"
                        border.color: activeFocus ? "#eafff6" : "#27d6ebe2"
                        Behavior on color { ColorAnimation { duration: root.motion?130:0 } }
                        Activities.ActivityInfo {
                            id: info
                            activityId: tab.modelData
                        }
                        Text {
                            anchors.centerIn: parent
                            width: parent.width - 12
                            horizontalAlignment: Text.AlignHCenter
                            elide: Text.ElideRight
                            textFormat: Text.PlainText
                            text: tab.roomName
                            font.pixelSize: 14
                            font.weight: Font.Medium
                            color: tab.selected ? "#162220" : "#e4ece9"
                        }
                        function switchRoom() {
                            root.expanded = false
                            if (!selected && info.valid) switcher.setCurrentActivity(modelData, function() {})
                        }
                        MouseArea {
                            id: hover
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: tab.switchRoom()
                        }
                        enabled: info.valid
                        opacity: enabled ? 1 : 0.4
                        activeFocusOnTab: true
                        Accessible.role: Accessible.Button
                        Accessible.name: roomName
                        Accessible.description: "Meta+Ctrl+" + (index + 1)
                        Accessible.onPressAction: switchRoom()
                        Keys.onReturnPressed: switchRoom()
                        Keys.onSpacePressed: switchRoom()
                    }
                }
            }
            Player { y: 56; width: 432; height: 202 }
        }
    }
}
