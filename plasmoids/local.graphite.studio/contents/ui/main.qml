import org.kde.plasma.plasma5support as Support
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.ksysguard.sensors as Sensors
import org.kde.notification 1.0

PlasmoidItem {
    readonly property color accent: Plasmoid.configuration.accent || "#c3d7d0"
    readonly property real glass: (Plasmoid.configuration.glass || 85)/100

    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    implicitWidth:432; implicitHeight:512
    property int minutes:25
    property int remaining:1500
    property double deadline:0
    readonly property bool counting:deadline>0
    Support.DataSource {
        id:sync
        engine:"executable";connectedSources:[]
        onNewData:(source,data)=>disconnectSource(source)
    }
    function publish() {
        Plasmoid.configuration.minutes=minutes
        Plasmoid.configuration.deadline=String(deadline)
        sync.connectSource("/usr/bin/python3 -I @HOME@/.local/share/WayneGraphite/tools/timer-sync.py "+Math.round(deadline)+" "+minutes)
    }
    Component.onCompleted: {
        const end=Number(Plasmoid.configuration.deadline)
        if(end>Date.now()) {
            minutes=Plasmoid.configuration.minutes
            remaining=Math.ceil((end-Date.now())/1000)
            deadline=end
        }
    }
    function reset(n) {
        deadline=0; minutes=n; remaining=n*60; publish()
    }
    function play() {
        if(counting) {
            remaining=Math.max(0,Math.ceil((deadline-Date.now())/1000))
            deadline=0
        } else {
            if(remaining===0)remaining=minutes*60
            deadline=Date.now()+1000*remaining
        }
        publish()
    }
    Notification {
        id: notice
        componentName:"plasma_applet_timer"
        eventId:"timerFinished"
        title:"Студия"
        text:root.minutes===5 ? "Перерыв закончился" : "Сессия завершена. Время отдохнуть."
    }
    Timer {
        repeat:true; running:root.counting; interval:500
        onTriggered:{
            root.remaining=Math.max(0,Math.ceil((root.deadline-Date.now())/1000))
            if(root.remaining===0){root.deadline=0;root.publish();notice.sendEvent()}
        }
    }
    component Label: Text {
        font.family:"Noto Sans"; font.pixelSize:15
        color:"#edf0ed"; renderType:Text.CurveRendering
        verticalAlignment:Text.AlignVCenter
    }
    component Pane: Rectangle {
        width:432;radius:25
        border.color:"#45f5f5ee"
        gradient:Gradient {
            GradientStop {position:0;color:Qt.rgba(0.208,0.224,0.224,root.glass*0.889)}
            GradientStop {position:1;color:Qt.rgba(0.106,0.125,0.133,root.glass*0.849)}
        }
    }
    component Control: Rectangle {
        id: choice
        property string label
        property bool selected:false
        signal chosen()
        height:38;radius:15
        color: selected ? (pointer.containsMouse?"#ecf5f0":root.accent) : (pointer.containsMouse?"#30f2f5ee":"#12f2f5ee")
        border.color: selected ? "transparent" : "#20ffffff"
        Label {anchors.centerIn:parent; text:choice.label; font.weight:Font.Medium; color:choice.selected?"#182728":"#e6ebe9";font.pixelSize:14}
        MouseArea {id:pointer;anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor;onClicked:choice.chosen()}
        Accessible.role:Accessible.Button
        Accessible.name:label
        Accessible.onPressAction:chosen()
        activeFocusOnTab:true
        Keys.onSpacePressed:chosen()
        Keys.onReturnPressed:chosen()
    }
    fullRepresentation: Item {
        opacity: Plasmoid.configuration.wayneVisible === false ? 0 : 1
        enabled: opacity > 0

        id: box
        Layout.preferredWidth:432;Layout.preferredHeight:512
        Layout.minimumWidth:270;Layout.minimumHeight:320
        Item {
            width:432;height:512
            scale:Math.min(box.width/432,box.height/512)
            anchors.centerIn:parent
            Pane {
                height:254
                Label {
                    x:26;y:22;height:32
                    text:root.minutes===5 ? "Перерыв" : "Фокус"
                    font.pixelSize:21;font.weight:Font.Medium
                }
                Row {
                    anchors.right:parent.right;anchors.rightMargin:24;y:21;spacing:6
                    Repeater {
                        model:[25,50,5]
                        delegate: Control {
                            required property int modelData
                            width:68;height:34
                            label:modelData+" мин"
                            selected:root.minutes===modelData
                            onChosen:root.reset(modelData)
                        }
                    }
                }
                Label {
                    x:22;y:60;height:108
                    font.pixelSize:80;font.weight:Font.Light;font.letterSpacing:-3
                    text:("0"+Math.floor(root.remaining/60)).slice(-2)+":"+("0"+root.remaining%60).slice(-2)
                }
                Item {
                    width:90;height:90;x:313;y:74
                    Repeater {
                        model:48
                        delegate:Item {
                            required property int index
                            anchors.fill:parent; rotation:7.5*index
                            Rectangle {
                                anchors.horizontalCenter:parent.horizontalCenter
                                y:0;width:3;height:parent.index%4===0?13:8;radius:2
                                color:parent.index<48*root.remaining/(root.minutes*60)?root.accent:"#46e1e7e2"
                            }
                        }
                    }
                    Label {anchors.centerIn:parent;font.pixelSize:14;color:"#d5dfda";text:Math.ceil(root.remaining/(root.minutes*.6))+"%"}
                }
                Control {x:26;y:187;width:245;height:43;selected:true;label:root.counting?"Пауза":(root.remaining>0&&root.remaining<root.minutes*60?"Продолжить":"Начать");onChosen:root.play()}
                Control {x:281;y:187;width:125;height:43;label:"Сбросить";onChosen:root.reset(root.minutes)}
            }
            Pane {
                y:270;height:242
                Label {x:26;y:21;height:30;text:"Система";font.pixelSize:21;font.weight:Font.Medium}
                Label {anchors.right:parent.right;anchors.rightMargin:26;y:23;height:28;text:"Debian 13";font.pixelSize:14;color:"#afbcba"}
                Row {
                    x:21;y:69;spacing:6
                    Repeater {
                        model:["cpu/all/usage","memory/physical/usedPercent","disk/all/usedPercent"]
                        delegate:Item {
                            id: stat
                            required property string modelData
                            required property int index
                            width:126;height:155
                            property real amount: sensor.value===undefined || sensor.value===null ? -1 : Number(sensor.value)
                            property var samples:[]
                            Sensors.Sensor {
                                id:sensor
                                sensorId:stat.modelData
                                updateRateLimit:2000
                                onValueChanged:{
                                    var v=Number(value)
                                    if(isFinite(v)) stat.samples=stat.samples.slice(-19).concat([v])
                                }
                            }
                            Rectangle {anchors.fill:parent; radius:17;color:"#0cffffff";border.color:"#10ffffff"}
                            Label {x:13;y:11;text:["Процессор","Память","Диск"][stat.index];font.pixelSize:14;color:"#ced5d1"}
                            Label {x:12;y:37;font.pixelSize:32;font.weight:Font.Light;text:stat.amount>=0?Math.round(stat.amount)+"%":"—"}
                            Row {
                                x:14;y:88;height:50;spacing:2
                                Repeater {
                                    model:20
                                    delegate:Rectangle {
                                        required property int index
                                        property int i:index+stat.samples.length-20
                                        anchors.bottom:parent.bottom;width:3;radius:1.5
                                        height:i<0 ? 2 : Math.max(3,Math.min(50,stat.samples[i]*0.5))
                                        color:i<0?"#475657":[ "#bcd8cd","#e2d5bf","#bbc6d2"][stat.index]
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
