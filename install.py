#!/usr/bin/python3
"""Modular, user-only installation. Never replaces the Plasma layout."""
import argparse, json, shutil, subprocess as sp, re, os
from pathlib import Path
src=Path(__file__).resolve().parent
home=Path.home()
share=home/'.local/share'
base=share/'WayneGraphite'
user=home/'.config/systemd/user'
apps=share/'applications'
config=home/'.config/WayneGraphite'
names=['Работа','Студия','Разработка','Дзен']

def copy(a,b,params=None):
    b.parent.mkdir(parents=True,exist_ok=True)
    if params is None:shutil.copy2(a,b);return
    s=a.read_text()
    for k,v in params.items():s=s.replace('@'+k+'@',v)
    b.write_text(s);b.chmod(a.stat().st_mode&0o777)

def rooms():
    import dbus
    a=dbus.Interface(dbus.SessionBus().get_object('org.kde.ActivityManager','/ActivityManager/Activities'),'org.kde.ActivityManager.Activities')
    ids=a.ListActivities(signature='')
    out={}
    for i,name in enumerate(names):
        found=[str(k) for k in ids if a.ActivityName(k)==name]
        if len(found)!=1:raise SystemExit('Создай ровно одну комнату «'+name+'»')
        out['ROOM_'+str(i+1)]=found[0]
    return out

def install_tools():
    for script in ('protocols.py','backup.py'):
        copy(src/'tools'/script,base/'tools'/script)
    copy(src/'media/Study.wav',base/'media/Study.wav')
    copy(src/'desktop/wayne-study.service',user/'wayne-study.service')
    config.mkdir(mode=0o700,parents=True,exist_ok=True)
    profile=config/'protocols.json'
    if not profile.exists():
        copy(src/'desktop/protocols.example.json',profile)
        profile.chmod(0o600)
    profiles=json.loads(profile.read_text())['profiles']
    for key,icon in zip(('work','study','rest','focus'),('utilities-terminal','accessories-dictionary','firefox','chronometer')):
        if key not in profiles:continue
        label=str(profiles[key]['name']).splitlines()[0]
        (apps/f'waynegraphite-{key}.desktop').write_text(f"""[Desktop Entry]
Type=Application
Name=WayneGraphite · {label}
GenericName=Протокол {label}
Keywords=Протокол;WayneGraphite;{key};{label};
Icon={icon}
Exec=/usr/bin/python3 -I "{base}/tools/protocols.py" {key}
Terminal=false
Categories=Utility;
StartupNotify=false
""")

def install_desktop(params):
    for f in (src/'desktop').glob('*.py'):copy(f,base/'desktop'/f.name)
    copy(src/'desktop/glass/Graphite.wav',base/'desktop/glass/Graphite.wav')
    copy(src/'desktop/local.graphite.settings.desktop',apps/'local.graphite.settings.desktop',params)
    copy(src/'desktop/local.graphite.settings.svg',share/'icons/hicolor/scalable/apps/local.graphite.settings.svg')
    for f in (src/'tools').glob('*.py'):copy(f,base/'tools'/f.name)
    for folder,dest in [('plasmoids','plasma/plasmoids'),('kwin','kwin')]:
        for f in (src/folder).rglob('*'):
            if f.is_file():copy(f,share/dest/f.relative_to(src/folder),params)

def install_widgets(params):
    for f in (src/'widgets').rglob('*'):
        if f.is_file() and '__pycache__' not in f.parts:copy(f,base/f.relative_to(src))
    copy(src/'desktop/graphite-widgets.service',user/'graphite-widgets.service')
    copy(src/'desktop/graphite-shelf.desktop',share/'kio/servicemenus/graphite-shelf.desktop',params)
    copy(src/'tools/shelf-send',base/'tools/shelf-send')

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--desktop',action='store_true',help='Settings, Plasma and KWin packages')
    cli.add_argument('--widgets',action='store_true',help='GTK widgets and user unit')
    cli.add_argument('--terminal',action='store_true',help='Install optional Konsole profile')
    cli.add_argument('--tools',action='store_true',help='Protocols, Study and local snapshots')
    opt=cli.parse_args()
    if not any(vars(opt).values()):cli.print_help();raise SystemExit()
    if not re.fullmatch(r'/[a-zA-Z0-9._/-]+',str(home)):raise SystemExit('Путь требует ручной установки')
    params={'HOME':str(home)}
    if opt.desktop or opt.widgets:params.update(rooms())
    apps.mkdir(parents=True,exist_ok=True)
    if opt.tools or opt.desktop:install_tools()
    if opt.desktop:install_desktop(params)
    if opt.widgets:install_widgets(params)
    if opt.terminal:
        for f in (src/'terminal').iterdir():
            dest=share/'konsole' if f.suffix in ('.profile','.colorscheme') else home/'.config/graphite'
            copy(f,dest/f.name,params)
    sp.run(['systemctl','--user','daemon-reload'],check=True)
    sp.run(['kbuildsycoca6','--noincremental'],check=True)
