#!/usr/bin/python3
"""WayneGraphite launch profiles. Accept only structured actions, never shell commands."""
import dbus, json, os, sys, time, subprocess as sp, shutil, fcntl
from pathlib import Path
from urllib.parse import urlparse
HOME=Path.home()
CONFIG=HOME/'.config/WayneGraphite/protocols.json'
MUSIC=HOME/'.local/share/WayneGraphite/media/Study.wav'
UNIT='wayne-study.service'
def config():
    if CONFIG.is_file():return json.loads(CONFIG.read_text())
    return {'profiles':{'rest':{'name':'Отдых','browser':True}}}
def launch(*args):
    sp.Popen(args,stdin=sp.DEVNULL,stdout=sp.DEVNULL,stderr=sp.DEVNULL,start_new_session=True)
def tunnel():
    try:return bool(int(Path('/sys/class/net/happ-xray/flags').read_text().strip(),16)&1)
    except (OSError,ValueError):return False
def tray():
    bus=dbus.SessionBus()
    props='org.freedesktop.DBus.Properties'
    watcher=bus.get_object('org.kde.StatusNotifierWatcher','/StatusNotifierWatcher')
    items=watcher.Get('org.kde.StatusNotifierWatcher','RegisteredStatusNotifierItems',dbus_interface=props)
    for address in items:
        owner,_,path=str(address).partition('/')
        try:
            item=bus.get_object(owner,'/'+(path or 'StatusNotifierItem'))
            get=lambda key:item.Get('org.kde.StatusNotifierItem',key,dbus_interface=props,timeout=1)
            if get('Id')=='Happ':
                return dbus.Interface(bus.get_object(owner,str(get('Menu'))),'com.canonical.dbusmenu')
        except dbus.DBusException:continue
    return None

def status(menu,country):
    _,root=menu.GetLayout(0,2,['label','enabled','toggle-state'],byte_arrays=True,timeout=2)
    choices=[i for sub in root[2] for i in sub[2] if i[1].get('label')==country
             and i[1].get('enabled',True) and 'toggle-state' in i[1]]
    if len(choices)!=1:return None,False,False
    ident,attrs,_=choices[0]
    active=attrs['toggle-state']==1
    connected=any(row[1].get('label') in ('Connected '+country,'Подключено '+country)
                  and not row[1].get('enabled',True) for row in root[2])
    return ident,active,connected and active and tunnel()

def vpn(country):
    if not country:return
    menu=tray()
    if menu is None:
        launch('happ','happ://open')
        for _ in range(40):
            time.sleep(.25)
            menu=tray()
            if menu is not None:break
        else:raise RuntimeError('Не удалось открыть меню Happ')
    requested=connecting=False
    for _ in range(96):
        ident,active,ready=status(menu,country)
        if ready:return
        if ident is not None and not active and not requested:
            menu.Event(ident,'clicked',dbus.Int32(0,variant_level=1),dbus.UInt32(0))
            requested=True
        elif active and not connecting and not tunnel():
            launch('happ','happ://connect')
            connecting=True
        time.sleep(.25)
    raise RuntimeError(f'Нет подтверждения подключения. В Happ проверь «{country}» и режим TUN.')

def activities():
    return dbus.Interface(dbus.SessionBus().get_object('org.kde.ActivityManager','/ActivityManager/Activities'),'org.kde.ActivityManager.Activities')
def switch(name):
    if not name:return
    api=activities()
    choices=[i for i in api.ListActivities(signature='') if api.ActivityName(i)==name]
    if len(choices)!=1:raise RuntimeError('Проверь комнату «'+name+'»')
    if api.CurrentActivity()!=choices[0]:
        api.SetCurrentActivity(choices[0])
        for _ in range(40):
            if api.CurrentActivity()==choices[0]:return
            time.sleep(.075)
        raise RuntimeError('Не удалось сменить комнату')
def plan(p):
    commands=[]
    urls=p.get('urls',[])
    if urls or p.get('browser'):
        if not all(urlparse(url).scheme in ('https','http') and urlparse(url).netloc for url in urls):raise ValueError('Ожидается адрес сайта')
        commands.append([shutil.which('firefox-esr') or 'firefox','--new-window',*(urls or ['about:home'])])
    if p.get('codex'):
        commands.append(['konsole','--separate','--show-tabbar','-p','LocalTabTitleFormat=ChatGPT','--workdir',str(HOME),'-e',shutil.which('codex') or 'codex']+(['--yolo'] if p.get('unrestricted') else []))
    return commands
def music_stop():
    sp.run(['systemctl','--user','stop',UNIT],stdout=sp.DEVNULL,stderr=sp.DEVNULL)
def run(key):
    data=config();p=data['profiles'][key]
    commands=plan(p)
    for cmd in commands:
        if not shutil.which(cmd[0]):raise RuntimeError('Не найдено приложение '+cmd[0])
    if p.get('study') and not MUSIC.is_file():raise RuntimeError('Не установлен Study.wav')
    vpn(data.get('vpn'))
    switch(p.get('room'))
    if p.get('focus'):
        proxy=dbus.SessionBus().get_object('local.graphite.Widgets','/Shelf')
        dbus.Interface(proxy,'local.graphite.Shelf').Focus()
    if p.get('study'):sp.run(['systemctl','--user','restart',UNIT],check=True)
    else:music_stop()
    for cmd in commands:launch(*cmd)
if __name__=='__main__':
    key=sys.argv[1]
    if key=='--audio':
        while True:
            sp.run(['paplay','--volume=23000','--stream-name=WayneGraphite Study',str(MUSIC)],check=True)
    elif key=='--stop':music_stop()
    elif key=='--check':
        if config().get('vpn'):
            menu=tray()
            print('Happ (selected, connected + TUN):',status(menu,config()['vpn'])[1:] if menu else 'offline')
        for k,p in config()['profiles'].items():print(k,p.get('room','—'),len(plan(p)))
    else:
        lock=open(Path(os.environ['XDG_RUNTIME_DIR'])/'wayne-protocol.lock','w')
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:sys.exit(0)
        try:run(key)
        except Exception as e:
            sp.run(['notify-send','WayneGraphite',str(e)[:150]])
            sys.exit(1)
