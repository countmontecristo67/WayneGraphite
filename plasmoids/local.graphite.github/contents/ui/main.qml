import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as Core
import org.kde.plasma.plasma5support as Support
import org.kde.kirigami as K
PlasmoidItem {
    readonly property color accent: Plasmoid.configuration.accent || "#c3d7d0"
    readonly property real glass: (Plasmoid.configuration.glass || 85)/100

    id:root
    Plasmoid.backgroundHints:Core.Types.NoBackground
    preferredRepresentation:fullRepresentation
    implicitWidth:672;implicitHeight:352
    readonly property var dataSet:{
        try {return JSON.parse(Plasmoid.configuration.calendar)} catch(e){return {}}
    }
    readonly property var weeks:dataSet.weeks??[]
    property string over:""
    Support.DataSource {
        id:launch
        engine:"executable";connectedSources:[]
        onNewData:(source,data)=>disconnectSource(source)
    }
    component Label:Text {
        color:"#edf4f1";font.family:"Noto Sans";font.pixelSize:14;renderType:Text.CurveRendering;textFormat:Text.PlainText
    }
    fullRepresentation:Item {
        opacity: Plasmoid.configuration.wayneVisible === false ? 0 : 1
        enabled: opacity > 0

        id:frame
        Layout.preferredWidth:672;Layout.preferredHeight:352
        Layout.minimumWidth:448;Layout.minimumHeight:240
        Item {
            width:672;height:352;anchors.centerIn:parent;scale:Math.min(frame.width/672,frame.height/352)
            Rectangle {
                width:672;height:256;radius:25;border.color:"#38ffffff"
                gradient:Gradient{GradientStop{position:0;color:Qt.rgba(0.2,0.224,0.224,root.glass*1.013)}GradientStop{position:1;color:Qt.rgba(0.09,0.106,0.114,root.glass*0.964)}}
                K.Icon{x:25;y:23;width:28;height:28;source:"github";isMask:false}
                Label{x:65;y:23;text:"GitHub";font.pixelSize:21;font.weight:Font.Medium}
                Label{x:153;y:29;text:root.dataSet.name??"";color:"#a9bbb7"}
                MouseArea{x:22;y:17;width:325;height:42;cursorShape:Qt.PointingHandCursor;onClicked:if(root.dataSet.name)Qt.openUrlExternally("https://github.com/"+root.dataSet.name)}
                Label {anchors.right:parent.right;anchors.rightMargin:27;y:26;text:root.dataSet.total===undefined?"Загрузка…":"За год  ·  "+root.dataSet.total;font.pixelSize:16;color:"#c5dbd1"}
                Repeater {
                    model:["Вс","Пн","Вт","Ср","Чт","Пт","Сб"]
                    Label{required property int index;required property string modelData;x:27;y:99+index*11;font.pixelSize:11;color:"#9bafaa";text:index%2===1?modelData:""}
                }
                Repeater {
                    model:root.weeks
                    Item {
                        id:week
                        required property int index
                        required property var modelData
                        x:60+index*11;y:102;width:11;height:77
                        property string date:(modelData.find(d=>d!==null)??[""])[0]
                        property int month:Number(date.slice(5,7))
                        Label{y:-26;font.pixelSize:12;color:"#acbdb9";text:["","Янв","Фев","Мар","Апр","Май","Июн","Июл","Авг","Сен","Окт","Ноя","Дек"][week.month];visible:week.index<51 && Number(week.date.slice(-2))<8}
                        Repeater {
                            model:week.modelData
                            Rectangle {
                                required property int index
                                required property var modelData
                                visible:!!modelData
                                x:0;y:index*11;width:9;height:9;radius:2
                                color:modelData?["#414a4a","#426f68","#639a8d","#95cbb5",root.accent][modelData[2]]:"transparent"
                                border.width:cell.containsMouse?1:0;border.color:"#ffffff"
                                MouseArea {
                                    id:cell;anchors.fill:parent;hoverEnabled:true
                                    onEntered:if(parent.modelData)root.over=parent.modelData[0].split("-").reverse().join(".")+"     ·     Вкладов за день: "+parent.modelData[1]
                                    onExited:root.over=""
                                }
                            }
                        }
                    }
                }
                Label{x:26;y:208;text:root.over||("Обновлено  "+(root.dataSet.date??"").split("-").reverse().join("."));color:"#b6c5c1";font.pixelSize:13}
                Row{anchors.right:parent.right;anchors.rightMargin:29;y:216;spacing:5
                    Repeater {model:["#414a4a","#426f68","#639a8d","#95cbb5",root.accent];Rectangle{required property string modelData;width:10;height:10;radius:2;color:modelData}}
                }
            }
            Row {
                y:272;spacing:12
                Repeater {
                    model:["Терминал","Проекты","Редактор","Система"]
                    Rectangle {
                        required property string modelData
                        required property int index
                        width:159;height:80;radius:20; color:mouse.containsMouse?"#ec3c4646":Qt.rgba(0.133,0.153,0.153,root.glass*0.92);border.color:"#43d5e0dc"
                        Row {
                            anchors.centerIn:parent;spacing:9
                            K.Icon {width:30;height:30;source:["utilities-terminal","org.kde.dolphin","kate","utilities-system-monitor"][parent.parent.index]}
                            Label {anchors.verticalCenter:parent.verticalCenter;text:parent.parent.modelData;font.pixelSize:14}
                        }
                        MouseArea {
                            id:mouse;anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor
                            onClicked:launch.connectSource(["/usr/bin/konsole --workdir @HOME@/projects","/usr/bin/dolphin @HOME@/projects","/usr/bin/kate","/usr/bin/plasma-systemmonitor"][parent.index])
                        }
                    }
                }
            }
        }
    }
}
