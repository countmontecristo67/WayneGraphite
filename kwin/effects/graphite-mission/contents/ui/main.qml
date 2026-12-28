import QtQuick
import org.kde.kwin as K
import org.kde.activities as Activities
import org.kde.kirigami as Kirigami
K.SceneEffect {
 id: effect
 K.ShortcutHandler {
   name: "GraphiteMission"; text: "WayneGraphite Mission Control"; sequence: "Meta+Shift+W"
   onActivated: effect.visible = !effect.visible
 }
 delegate: Rectangle {
    id: screen
    color:"#101517"; focus:true
    property var ids:["@ROOM_1@","@ROOM_2@","@ROOM_3@","@ROOM_4@"]
    property var names:["Работа","Студия","Разработка","Дзен"]
    property var photos:["Atrium","Fjord","Orbit","Lake"]
    property int current: Math.max(0,ids.indexOf(K.Workspace.currentActivity))
    property int room:current
    property int selected:0
    property int revision:0
    property var wins: {
        let v=revision
        return Array.from(K.Workspace.windows).filter(w=>w && (w.normalWindow || w.dialog) && !w.skipTaskbar && !w.skipSwitcher &&
          (!w.activities.length || w.activities.indexOf(ids[room])>=0))
    }
    Connections {
        target:K.Workspace
        function onWindowAdded(){screen.revision++}
        function onWindowRemoved(){screen.revision++}
    }
    Activities.ActivityModel {id: switcher; shownStates:"Running"}
    function go(i,w) {
        effect.visible=false
        if(i!==current) switcher.setCurrentActivity(ids[i],function(){})
        if(w){w.minimized=false;K.Workspace.activeWindow=w}
    }
    onRoomChanged:selected=0
    onWinsChanged:selected=0
    Keys.onPressed: event=>{
        let k=event.key
        if(k===Qt.Key_Escape)effect.visible=false
        else if(k>=Qt.Key_1 && k<=Qt.Key_4)go(k-Qt.Key_1,null)
        else if(k===Qt.Key_Return || k===Qt.Key_Enter)go(room,wins[selected])
        else if(k===Qt.Key_Up || k===Qt.Key_Down)room=(room+(k===Qt.Key_Up?3:1))%4
        else if(wins.length && [Qt.Key_Left,Qt.Key_Right,Qt.Key_Tab,Qt.Key_Backtab].includes(k)){
            selected=(selected+wins.length+([Qt.Key_Left,Qt.Key_Backtab].includes(k)?-1:1))%wins.length
            grid.positionViewAtIndex(selected,GridView.Contain)
        }else return
        event.accepted=true
    }
    MouseArea {anchors.fill:parent;onClicked:effect.visible=false}
    Item {
        id:body
        width:parent.width*.87;height:parent.height*.87;anchors.centerIn:parent
        NumberAnimation on opacity {from:0;to:1;duration:165}
        NumberAnimation on scale {from:.975;to:1;duration:195;easing.type:Easing.OutCubic}
        Text {text:"Обзор";font.pixelSize:32;font.weight:Font.Light;color:"#eff5f5"}
        Text {anchors.right:parent.right;y:11;text:"1 – 4   Комнаты      ↑ ↓   Просмотр      ← →   Окна      Enter   Открыть      Esc   Выход";color:"#aabcc2";font.pixelSize:14}
        Row {
            id:row;y:62;spacing:16;height:Math.min(186,body.height*.215)
            Repeater {
                model:4
                delegate:Rectangle {
                    required property int index
                    width:(body.width-48)/4;height:row.height;radius:18;color:"#25323a"
                    Rectangle {anchors.fill:parent;radius:18;color:["#344747","#364253","#483f56","#30463e"][index]}
                    Rectangle {anchors.fill:parent;radius:18;gradient:Gradient{GradientStop{position:0;color:"#260a1014"} GradientStop{position:1;color:"#ef0a1014"}}}
                    Rectangle {anchors.fill:parent;radius:18;color:"transparent";border.width:screen.room===index?3:1;border.color:screen.room===index?"#add1ed":"#41535c"}
                    Text {x:20;y:16;text:"0"+(index+1)+(index===screen.current?"    •    ТЕКУЩАЯ":"");color:"white";font.pixelSize:12;font.letterSpacing:1.6}
                    Text {anchors.bottom:parent.bottom;anchors.bottomMargin:16;x:20;text:screen.names[index];color:"white";font.pixelSize:22}
                    MouseArea {anchors.fill:parent;hoverEnabled:true;onEntered:screen.room=index;onClicked:screen.go(index,null)}
                }
            }
        }
        Text {id:section;y:row.y+row.height+27;text:screen.names[screen.room]+"    /    "+screen.wins.length;color:"#b3d2e8";font.pixelSize:17}
        GridView {
            id:grid;anchors.top:section.bottom;anchors.topMargin:16;anchors.bottom:parent.bottom;width:parent.width;clip:true
            cellWidth:width/Math.min(4,Math.max(3,screen.wins.length))
            cellHeight:Math.min(cellWidth*.68,height/(screen.wins.length>4?2:1))
            model:screen.wins
            delegate:Rectangle {
                id:tile
                required property var modelData
                required property int index
                width:grid.cellWidth-14;height:grid.cellHeight-14;radius:16
                color:"#1e282d";border.color:screen.selected===index?"#b8daef":"#354247";border.width:screen.selected===index?2:1
                Kirigami.Icon {anchors.centerIn:parent;width:76;height:76;source:tile.modelData.icon;visible:GraphicsInfo.api===GraphicsInfo.Software}
                K.WindowThumbnail {anchors.fill:parent;anchors.margins:12;anchors.bottomMargin:52;wId:tile.modelData.internalId}
                Kirigami.Icon {x:17;y:parent.height-36;width:22;height:22;source:tile.modelData.icon}
                Text {x:48;y:parent.height-35;width:parent.width-65;color:"#edf4f6";textFormat:Text.PlainText;text:tile.modelData.caption;elide:Text.ElideRight;font.pixelSize:14}
                MouseArea {anchors.fill:parent;hoverEnabled:true;onEntered:screen.selected=tile.index;onClicked:screen.go(screen.room,tile.modelData)}
            }
        }
        Text {anchors.centerIn:grid;visible:screen.wins.length===0;text:"В комнате нет открытых окон";color:"#a1b2bb";font.pixelSize:19}
    }
 }
}
