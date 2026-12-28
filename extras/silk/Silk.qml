import QtQuick
import org.kde.taskmanager as Tasks
import org.kde.plasma.private.battery
import org.kde.kirigami as K
Item {
    id: cloth
    property url path
    property point targetPoint: Qt.point(.62,.44)
    property bool tracking:false
    property real phase:0
    readonly property bool moving: visible && K.Units.longDuration>0 && covers.count===0
    Tasks.ActivityInfo {id:rooms}
    Tasks.VirtualDesktopInfo {id:desktops}
    Tasks.TasksModel {
        id:covers
        activity:rooms.currentActivity;filterByActivity:true
        virtualDesktop:desktops.currentDesktop;filterByVirtualDesktop:true
        filterMinimized:true;filterHidden:true;filterNotMaximized:true
    }
    BatteryControlModel {id:power}
    Timer {
        repeat:true
        running:cloth.moving
        interval:power.pluggedIn?42:77
        onTriggered:cloth.phase=(cloth.phase+interval*.000245)%6.283185307
    }
    Image {
        id: weave
        source:cloth.path
        asynchronous:true
        visible:false
        cache:true
        mipmap:true
    }
    ShaderEffect {
        anchors.fill:parent
        visible:weave.status===Image.Ready && status!==ShaderEffect.Error
        property var source:weave
        property real phase:cloth.phase
        property real px:cloth.targetPoint.x
        property real py:cloth.targetPoint.y
        property point pointer:Qt.point(px,py)
        property real touch:cloth.tracking && cloth.moving ? 1 : 0
        Behavior on px {NumberAnimation {duration:360;easing.type:Easing.OutCubic}}
        Behavior on py {NumberAnimation {duration:360;easing.type:Easing.OutCubic}}
        Behavior on touch {NumberAnimation{duration:540;easing.type:Easing.InOutSine}}
        fragmentShader:"silk.frag.qsb"
    }
}
