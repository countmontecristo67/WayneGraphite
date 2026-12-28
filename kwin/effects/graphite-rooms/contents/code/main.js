"use strict";
function settingsGlass(w) {
    if (!w.normalWindow || w.deleted || w.graphiteSettings) return;
    if (!w.windowClass.split(" ").some(s=>s==="systemsettings" || s==="org.kde.systemsettings")) return;
    w.graphiteSettings=set({window:w,duration:1,type:Effect.Opacity,from:0.955,to:0.955});
}
effects.windowAdded.connect(settingsGlass);
effects.stackingOrder.forEach(settingsGlass);
let previous=effects.currentActivity;
effects.currentActivityChanged.connect(function() {
    const next=effects.currentActivity, old=previous;
    previous=next;
    if(!next || old===next || effects.hasActiveFullScreenEffect || !animationTime(360)) return;
    for(const w of effects.stackingOrder) {
        if(!w.normalWindow || w.deleted || w.minimized || w.fullScreen || w.lockScreen || !w.isOnActivity(next) || w.isOnActivity(old)) continue;
        if(w.graphiteEnter)cancel(w.graphiteEnter);
        w.graphiteEnter=animate({
            window:w,curve:QEasingCurve.OutCubic,duration:animationTime(355),
            animations:[
                {type:Effect.Scale,from:.969,to:1},
                {type:Effect.Translation,from:{value1:0,value2:16},to:{value1:0,value2:0}},
                {type:Effect.Opacity,from:.14,to:1}
            ]
        });
    }
});
