"""Additional WayneGraphite settings pages."""
from pathlib import Path
import dbus,json,subprocess,sys,threading,os,tempfile
from urllib.parse import urlparse
from gi.repository import Gtk,GLib
home=Path.home()
config=home/'.config/WayneGraphite'
store=home/'Backups/WayneGraphite'
tools=home/'.local/share/WayneGraphite/tools'
offsets={'plan':96,'bat':84,'projects':92,'notes':72,'ambient':72}
groups=[('РАБОТА',[('week','Неделя'),('plan','Задачи и ChatGPT'),('bat','Bat Signal')]),
        ('СТУДИЯ',[('studio','Таймер'),('player','Плеер')]),
        ('РАЗРАБОТКА',[('github','GitHub'),('projects','Проекты')]),
        ('ДЗЕН',[('zen','Часы'),('notes','Obsidian'),('ambient','Атмосфера')]),
        ('ОБЩИЕ',[('shelf','Полка файлов'),('peek','Peek в Dolphin')])]

def read(name):
    try:return json.loads((config/name).read_text())
    except (OSError,ValueError):return {}
def write(name,text):
    config.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile('w',dir=config,delete=False) as t:t.write(text)
    os.replace(t.name,config/name)
def defaults(w,d):
    for k,v in w.toggles.items():v.set_active(d.get('visible',{}).get(k,True))
    for k,v in w.margins.items():v.set_value(d.get('margins',{}).get(k,offsets[k]))
def collect(w,d):
    d.update(visible={k:v.get_active() for k,v in w.toggles.items()},
             margins={k:v.get_value_as_int() for k,v in w.margins.items()})
def save(d):
    write('settings.json',json.dumps(d,ensure_ascii=False,indent=2))
    write('peek.ini','[General]\nenabled='+str(d['visible']['peek']).lower()+'\n')
    bus=dbus.SessionBus()
    if bus.name_has_owner('local.graphite.Widgets'):
        bus.get_object('local.graphite.Widgets','/Shelf').Reload(dbus_interface='local.graphite.Shelf')

def build(w):
    s=sys.modules[w.__class__.__module__]
    box,btn,label,pair=s.box,s.btn,s.label,s.pair
    def tab(key,title,horizontal=False):
        b=box(not horizontal,14)
        w.stack.add_titled(b,key,title)
        return b
    main=tab('widgets','Виджеты',True)
    main.set_homogeneous(True)
    w.toggles={};w.margins={}
    for col in (groups[:3],groups[3:]):
        area=box(True,11,'card');main.add(area)
        for title,items in col:
            area.add(label(title,'tag'))
            for key,name in items:
                switch=Gtk.Switch();switch.set_valign(Gtk.Align.CENTER)
                row=box(False,10)
                if key in offsets:
                    spin=Gtk.SpinButton.new_with_range(0,320,4)
                    spin.set_tooltip_text('Отступ от края экрана в пикселях')
                    w.margins[key]=spin;row.add(spin)
                w.toggles[key]=switch;row.add(switch)
                area.add(pair(label(name),row))
    area.add(Gtk.Separator())
    area.add(label('Числа задают отступ от края в пикселях.','hint'))
    area.add(label('Виджеты Plasma можно двигать в режиме\nредактирования рабочего стола.','hint'))
    defaults(w,read('settings.json'))
    launch=tab('protocols','Протоколы')
    settings=read('protocols.json')
    def start(key):
        subprocess.Popen(['/usr/bin/python3','-I',str(tools/'protocols.py'),key],start_new_session=True)
        if key!='--stop':w.hide();w.destroy()
    vpn=settings.get('vpn')
    launch.add(label(('HAPP   /   '+vpn.upper()+'    ·    ПРОВЕРКА ПЕРЕД ЗАПУСКОМ') if vpn else 'БЫСТРЫЙ ЗАПУСК','tag'))
    for key,p in settings.get('profiles',{}).items():
        row=box(False,8,'card');launch.add(row)
        content=box(True,3)
        content.add(label(p.get('name',key),'head'))
        details=[p.get('room','Текущая комната')]
        if p.get('codex'):details.append('Codex --yolo' if p.get('unrestricted') else 'Codex')
        if p.get('browser'):details.append('Firefox')
        details.extend(urlparse(u).hostname or '' for u in p.get('urls',[]))
        if p.get('study'):details.append('Study ♫')
        if p.get('focus'):details.append('Режим фокуса')
        info=label('   ·   '.join(details),'hint');info.set_max_width_chars(66);info.set_ellipsize(3)
        content.add(info)
        row.pack_start(content,True,True,0)
        row.add(btn('Запустить   ↗',lambda k=key:start(k)))
    launch.add(pair(btn('Открыть конфигурацию',lambda:subprocess.Popen(['xdg-open',str(config/'protocols.json')])),
                    btn('Остановить Study',lambda:start('--stop'))))
    backups=tab('backups','Копии')
    top=box(True,14,'card');backups.add(top)
    top.add(label('Резервная копия оболочки','head'))
    top.add(label('Настройки KDE, виджеты, темы и протоколы. Архив содержит личные пути.\nЗаметки, содержимое полки и данные Happ в копию не входят.','hint'))
    store.mkdir(mode=0o700,parents=True,exist_ok=True)
    top.add(pair(btn('Открыть папку',lambda:subprocess.Popen(['xdg-open',str(store)])),
                 btn('Создать копию',lambda:perform('create'),'primary')))
    bottom=box(True,14,'card');backups.add(bottom)
    bottom.add(label('Сохранённые копии','head'))
    archives=Gtk.ComboBoxText();bottom.add(archives)
    def refresh():
        archives.remove_all()
        for f in sorted(store.glob('WayneGraphite-*.zip'),reverse=True):archives.append_text(f.name)
        archives.set_active(0)
    refresh()
    buttons=box(False,10);bottom.add(buttons)
    for name,key in [('Проверить','verify'),('Распаковать отдельно','unpack'),('Восстановить…','restore')]:
        buttons.add(btn(name,lambda k=key:perform(k)))
    bottom.add(label('Восстановление заменит пользовательские файлы и оставит страховочную копию.\nИзменения вступят в силу при следующем входе.','hint'))
    result=label('','hint');result.set_line_wrap(True);result.set_max_width_chars(78);backups.add(result)
    def finish(ok,msg):
        backups.set_sensitive(True)
        result.set_text(('Готово   ·   ' if ok else 'Ошибка   ·   ')+msg[-160:])
        if ok:refresh()
        return False
    def perform(action):
        command=['/usr/bin/python3','-I',str(tools/'backup.py'),action]
        if action!='create':
            if not archives.get_active_text():result.set_text('Сначала создай копию.');return
            command.append(str(store/archives.get_active_text()))
        if action=='restore':
            dialog=Gtk.MessageDialog(transient_for=w,modal=True,message_type=Gtk.MessageType.WARNING,
                                     buttons=Gtk.ButtonsType.CANCEL,text='Заменить текущие настройки и файлы оболочки?')
            dialog.format_secondary_text(archives.get_active_text()+'\nИспользуй только собственные архивы. Сохрани открытые документы.')
            dialog.add_button('Восстановить',Gtk.ResponseType.OK)
            response=dialog.run();dialog.destroy()
            if response!=Gtk.ResponseType.OK:return
            command.append('--apply')
        def worker():
            try:
                p=subprocess.run(command,capture_output=True,text=True)
                GLib.idle_add(finish,p.returncode==0,(p.stderr or p.stdout).strip())
            except OSError as e:GLib.idle_add(finish,False,str(e))
        backups.set_sensitive(False);result.set_text('Выполняется…')
        threading.Thread(target=worker,daemon=False).start()
