import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as Core
PlasmoidItem {
    id:root
    Plasmoid.backgroundHints:Core.Types.NoBackground
    preferredRepresentation:fullRepresentation
    implicitWidth:480;implicitHeight:224
    property date now:new Date()
    Timer {interval:Math.min(15000,60030-root.now.getSeconds()*1000-root.now.getMilliseconds());repeat:true;running:true;onTriggered:root.now=new Date()}
    fullRepresentation:Item {
        opacity: Plasmoid.configuration.wayneVisible === false ? 0 : 1
        enabled: opacity > 0

        id:frame
        Layout.preferredWidth:480; Layout.preferredHeight:224
        Layout.minimumWidth:240;Layout.minimumHeight:112
        Item {
            anchors.centerIn:parent; width:480;height:224;scale:Math.min(frame.width/480,frame.height/224)
            Text {
                anchors.horizontalCenter:parent.horizontalCenter;y:0
                color:"#e4ecece9";font.family:"Noto Sans";font.weight:Font.ExtraLight;font.pixelSize:132
                font.letterSpacing:-5; renderType:Text.CurveRendering;text:Qt.formatTime(root.now,"hh:mm")
            }
            Text {
                anchors.horizontalCenter:parent.horizontalCenter;y:175
                color:"#dadedfdb";font.pixelSize:15;font.letterSpacing:4;renderType:Text.CurveRendering
                text:root.now.toLocaleDateString(Qt.locale("ru_RU"),"dddd, d MMMM").toUpperCase()
            }
        }
    }
}
