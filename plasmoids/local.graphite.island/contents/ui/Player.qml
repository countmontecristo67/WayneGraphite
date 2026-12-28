import org.kde.plasma.plasmoid
import QtQuick
import QtQuick.Layouts
import QtCore
import QtQuick.Dialogs
import org.kde.kirigami as K
import org.kde.plasma.private.mpris as Mpris

Item {
    id:deck
    readonly property color accent: Plasmoid.configuration.accent || "#c3d7d0"
    readonly property real glass: (Plasmoid.configuration.glass || 85)/100

    implicitWidth:432;implicitHeight:202
    Layout.preferredWidth:432; Layout.preferredHeight:202
    Layout.minimumWidth:316; Layout.minimumHeight:150
    Mpris.Mpris2Model {id:media}
    readonly property var player:media.currentPlayer
    readonly property bool playing:player?.playbackStatus===Mpris.PlaybackStatus.Playing
    readonly property double duration:player?.length??0
    readonly property double pos:player?.position??0
    function stamp(t) {
        let n=Math.max(0,Math.floor(t/1000000))
        return Math.floor(n/60)+":"+("0"+n%60).slice(-2)
    }
    Timer {running:deck.visible && deck.playing && deck.duration>0; interval:1000; repeat:true; onTriggered:deck.player?.updatePosition()}
    onVisibleChanged:if(visible)player?.updatePosition()
    FileDialog {
        id:chooser
        title:"Открыть музыку"
        currentFolder:StandardPaths.writableLocation(StandardPaths.MusicLocation)
        nameFilters:["Музыка (*.mp3 *.ogg *.flac *.m4a *.aac *.wav *.opus *.oga *.wma *.aiff)"]
        onAccepted:if(/^file:.*\.(mp3|ogg|flac|m4a|aac|wav|opus|oga|wma|aiff)$/i.test(String(selectedFile)))Qt.openUrlExternally(selectedFile)
    }
    component Caption: Text {
        color:"#edf3ef"; font.pixelSize:15; font.family:"Noto Sans"; textFormat:Text.PlainText
        renderType:Text.CurveRendering; elide:Text.ElideRight
    }
    component Transport: Rectangle {
        id:ctrl
        property string symbol
        property bool main:false
        signal activate()
        width:main?48:38;height:width;radius:width/2
        color:main?(pointer.containsMouse?"#ffffff":deck.accent):(pointer.containsMouse?"#42ffffff":"#14ffffff")
        opacity:enabled?1:.4
        K.Icon {anchors.centerIn:parent; width:21;height:21;source:ctrl.symbol;isMask:true;color:ctrl.main?"#152122":"#ebf3ee"}
        MouseArea {id:pointer;anchors.fill:parent;cursorShape:Qt.PointingHandCursor;hoverEnabled:true;onClicked:ctrl.activate()}
        activeFocusOnTab:true
        Accessible.role:Accessible.Button
        Accessible.name:symbol
        Accessible.onPressAction:activate()
        Keys.onSpacePressed:activate()
    }
    Rectangle {
        anchors.centerIn:parent;width:432;height:202;radius:24
        scale:Math.min(deck.width/432,deck.height/202)
        gradient:Gradient {GradientStop{position:0;color:Qt.rgba(0.208,0.231,0.231,deck.glass*0.991)} GradientStop{position:1;color:Qt.rgba(0.098,0.118,0.125,deck.glass*0.964)}}
        border.color:"#38e9eeeb"
        Rectangle {
            x:22;y:22;width:78;height:78;radius:14;color:"#151919"
            K.Icon {anchors.centerIn:parent;source:"audio-x-generic-symbolic";width:34;height:34;isMask:true;color:"#d3e2dd";visible:art.status!==Image.Ready}
            Image {
                id:art;anchors.centerIn:parent;width:72;height:72;asynchronous:true
                sourceSize.width:148;sourceSize.height:148
                fillMode:Image.PreserveAspectFit
                source:deck.player?.artUrl??""
            }
        }
        Caption {x:118;y:21;width:247;font.pixelSize:12;color:"#b6c8c0"; text:deck.player?.identity||"Музыка"}
        Rectangle {
            x:373;y:14;width:36;height:29;radius:11
            color:pick.containsMouse?"#45ffffff":"#18ffffff"
            K.Icon {anchors.centerIn:parent;source:"document-open-symbolic";isMask:true;color:"#cee1da";width:17;height:17}
            MouseArea {id:pick;anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor;onClicked:chooser.open()}
        }
        Caption {x:118;y:42;width:290;font.pixelSize:18;font.weight:Font.Medium;text:deck.player?.track || (deck.playing?"Воспроизведение":"Нет воспроизведения")}
        Caption {x:118;y:71;width:290;font.pixelSize:14;color:"#c0c9c7";text:deck.player?.artist || deck.player?.album || (deck.player?"":"Открой музыку в браузере или VLC")}
        Rectangle {
            x:24;y:118;width:384;height:4;radius:2;color:"#35ffffff"
            Rectangle {height:4;radius:2;color:deck.accent;width:deck.duration>0?parent.width*Math.min(1,Math.max(0,deck.pos/deck.duration)):0}
            MouseArea {anchors.fill:parent;anchors.topMargin:-8;anchors.bottomMargin:-8;enabled:(deck.player?.canSeek??false)&&deck.duration>0;cursorShape:Qt.PointingHandCursor;onClicked:mouse=>deck.player.position=Math.round(deck.duration*mouse.x/width)}
        }
        Caption {x:23;y:148;font.pixelSize:13;color:"#b8c2c0";text:deck.duration>0?deck.stamp(deck.pos):"–:––"}
        Caption {anchors.right:parent.right;anchors.rightMargin:23;y:148;font.pixelSize:13;color:"#b8c2c0";text:deck.duration>0?deck.stamp(deck.duration):"–:––"}
        Transport {x:138;y:139;symbol:"media-skip-backward-symbolic";enabled:deck.player?.canGoPrevious??false;onActivate:deck.player.Previous()}
        Transport {x:192;y:134;main:true;symbol:deck.playing?"media-playback-pause-symbolic":"media-playback-start-symbolic";enabled:deck.playing?(deck.player?.canPause??false):(deck.player?.canPlay??false);onActivate:deck.playing?deck.player.Pause():deck.player.Play()}
        Transport {x:256;y:139;symbol:"media-skip-forward-symbolic";enabled:deck.player?.canGoNext??false;onActivate:deck.player.Next()}
    }
}
