// Fixed order matches the four room buttons, independent of activation history.
const rooms = [
    "@ROOM_1@", // Работа
    "@ROOM_2@", // Студия
    "@ROOM_3@", // Разработка
    "@ROOM_4@"  // Дзен
];
const service="org.kde.ActivityManager", path="/ActivityManager/Activities", api=service+".Activities";
let busy=false, pending=0;
function advance() {
    if (busy || !pending) return;
    busy=true;
    callDBus(service,path,api,"CurrentActivity",function(current) {
        const pos=rooms.indexOf(current);
        const delta=pending;
        pending=0;
        const id=rooms[(Math.max(pos,0)+delta%rooms.length+rooms.length)%rooms.length];
        callDBus(service,path,api,"SetCurrentActivity",id,function() {
            busy=false;
            advance();
        });
    });
}
function cycle(delta) {pending+=delta; advance();}
registerShortcut("GraphiteNext","WayneGraphite • Следующая комната","Meta+Tab",()=>cycle(1));
registerShortcut("GraphitePrevious","WayneGraphite • Предыдущая комната","Meta+Shift+Tab",()=>cycle(-1));
