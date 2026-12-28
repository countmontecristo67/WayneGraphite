import QtQuick
import QtQuick.Layouts

import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore

PlasmoidItem {
    readonly property color accent: Plasmoid.configuration.accent || "#c3d7d0"
    readonly property real glass: (Plasmoid.configuration.glass || 85)/100

    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    implicitWidth: 414
    implicitHeight: 234
    property date now: new Date()
    property int offset: 0
    readonly property var ru: Qt.locale("ru_RU")
    function day(i) {
        let d = new Date(now.getTime())
        d.setHours(12,0,0,0)
        d.setDate(d.getDate() - ((d.getDay()+6)%7) + offset*7 + i)
        return d
    }
    function caption() {
        if (offset === 0) {
            let s = now.toLocaleDateString(ru, "dddd, d MMMM")
            return s.charAt(0).toUpperCase()+s.slice(1)
        }
        let a=day(0), b=day(6)
        return a.toLocaleDateString(ru,a.getMonth()===b.getMonth()?"d":"d MMMM")+" – "+b.toLocaleDateString(ru,"d MMMM yyyy")
    }
    Timer {
        repeat: true; running: true
        interval: Math.min(15000,60020 - (root.now.getSeconds()*1000 + root.now.getMilliseconds()))
        onTriggered: root.now=new Date()
    }
    Timer {id: reset; interval: 20000; onTriggered: root.offset=0}
    fullRepresentation: Item {
        opacity: Plasmoid.configuration.wayneVisible === false ? 0 : 1
        enabled: opacity > 0

        id: frame
        Layout.preferredWidth: 414
        Layout.preferredHeight: 234
        Layout.minimumWidth: 270
        Layout.minimumHeight: 154
        Item {
            id: panel
            anchors.centerIn: parent
            width: 414; height: 234
            scale: Math.min(frame.width/width, frame.height/height)
            Rectangle {
                anchors.fill: parent; radius: 26
                gradient: Gradient {
                    GradientStop { position:0; color:Qt.rgba(0.216,0.247,0.243,root.glass*0.733) }
                    GradientStop { position:1; color:Qt.rgba(0.125,0.153,0.153,root.glass*0.729) }
                }
                border.width:1; border.color:"#48dee9e5"
            }
            Rectangle {
                anchors.fill: parent; anchors.margins:1; radius:25
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop {position:0; color:"#10e8f4f3"}
                    GradientStop {position:.75; color:"#01e8f4f3"}
                    GradientStop {position:1; color:"#0bdde7e6"}
                }
            }
            Text {
                renderType: Text.CurveRendering
                x:25; y:7; height:90
                verticalAlignment: Text.AlignVCenter
                text: Qt.formatTime(root.now,"hh:mm")
                font.family:"Noto Sans"; font.weight:Font.Light
                font.pixelSize:76; font.letterSpacing:-3
                color:"#f2f5f2"
            }
            Text {
                renderType: Text.CurveRendering
                x:30; y:96; width:246; height:24
                text: root.caption()
                font.family:"Noto Sans"; font.pixelSize:17; font.weight:Font.Normal
                verticalAlignment:Text.AlignVCenter; color:"#d0dcd8"
                minimumPixelSize:13; fontSizeMode:Text.HorizontalFit
            }
            Item {
                id: dial
                width:96;height:96
                anchors {right:parent.right;rightMargin:27;top:parent.top;topMargin:23}
                Repeater {
                    model:60
                    delegate: Item {
                        required property int index
                        anchors.fill:parent
                        rotation:index*6
                        Rectangle {
                            anchors.horizontalCenter:parent.horizontalCenter
                            y:1; width:index%5===0 ? 2 : 1
                            height:index%5===0 ? 8 : 4
                            radius:1
                            color:index%5===0 ? "#daece6" : "#809facaa"
                        }
                    }
                }
                Rectangle {
                    anchors.horizontalCenter:parent.horizontalCenter
                    width:4; height:25; y:23; radius:2
                    transformOrigin:Item.Bottom
                    rotation: (root.now.getHours()%12)*30+root.now.getMinutes()*.5
                    color:"#e9efeb"
                }
                Rectangle {
                    anchors.horizontalCenter:parent.horizontalCenter
                    width:2; height:36; y:12;radius:1
                    transformOrigin:Item.Bottom
                    rotation:root.now.getMinutes()*6
                    color:root.accent
                }
                Rectangle {anchors.centerIn:parent; width:7; height:7; radius:4; color:root.accent; border.color:"#566a65"}
            }
            Rectangle {x:26;y:138;height:1;width:362;color:"#3be4f0e9"}
            Row {
                x:25; y:152;spacing:4
                Repeater {
                    model:7
                    delegate:Item {
                        required property int index
                        width:48; height:64
                        readonly property bool today: root.offset===0 && (root.now.getDay()+6)%7===index
                        Rectangle {
                            anchors.fill:parent;radius:16
                            color:parent.today ? root.accent:"transparent"
                        }
                        Text {
                renderType: Text.CurveRendering
                            anchors.horizontalCenter:parent.horizontalCenter
                            y:8;text:["Пн","Вт","Ср","Чт","Пт","Сб","Вс"][parent.index]
                            font.pixelSize:14; font.weight:Font.Medium
                            color:parent.today?"#40534e":"#acbcb7"
                        }
                        Text {
                renderType: Text.CurveRendering
                            anchors.horizontalCenter:parent.horizontalCenter
                            y:29;text:root.day(parent.index).getDate()
                            font.pixelSize:19;font.weight:Font.Medium
                            color:parent.today?"#192824":(parent.index>=5?"#b6c8c3":"#ecf2ef")
                        }
                    }
                }
            }
            MouseArea {
                anchors.fill:parent
                acceptedButtons: Qt.LeftButton
                onClicked: root.offset=0
                onWheel: function(e) {
                    if (Math.abs(e.angleDelta.y) > 0) {
                        root.offset=Math.min(52,Math.max(-52,root.offset+(e.angleDelta.y<0?1:-1)))
                        reset.restart()
                    }
                    e.accepted=true
                }
            }
        }
    }
}
