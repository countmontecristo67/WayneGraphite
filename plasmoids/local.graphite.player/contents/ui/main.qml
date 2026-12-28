import QtQuick
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
PlasmoidItem {
    readonly property color accent: Plasmoid.configuration.accent || "#c3d7d0"
    readonly property real glass: (Plasmoid.configuration.glass || 85)/100

    Plasmoid.backgroundHints:PlasmaCore.Types.NoBackground
    preferredRepresentation:fullRepresentation
    implicitWidth:432;implicitHeight:208
    fullRepresentation:Player {
        opacity: Plasmoid.configuration.wayneVisible === false ? 0 : 1
        enabled: opacity > 0
    }
}
