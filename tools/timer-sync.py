"""Publish the focus timer only when its state changes."""
import dbus, sys
end,minutes=map(int,sys.argv[1:])
if minutes not in (5,25,50) or not 0<=end<10**14:sys.exit(1)
shell=dbus.SessionBus().get_object('org.kde.plasmashell','/PlasmaShell')
shell.evaluateScript('''
panels().forEach(p=>p.widgets().filter(w=>w.type==="local.graphite.island").forEach(w=>{
    w.currentConfigGroup=["General"];
    w.writeConfig("minutes",%d);
    w.writeConfig("deadline","%d");
    w.reloadConfig();
}))''' % (minutes,end),dbus_interface='org.kde.PlasmaShell',timeout=6)
