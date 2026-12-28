#!/usr/bin/python3
import gi, json, dbus, sys, subprocess
from pathlib import Path
from urllib.parse import unquote,urlparse
gi.require_version('Gtk','3.0')
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib
import pages
base=Path(__file__).resolve().parent
home=Path.home()
palettes={'Шалфей':'#c3d7d0','Лёд':'#add1ed','Лаванда':'#c9b9ed','Песок':'#e6c699','Роза':'#e6b7b9'}
modes={'Уходить от окон':'dodgewindows','Автоскрытие':'autohide','Всегда на экране':'none','Окна поверх дока':'windowscover','Док поверх окон':'windowsbelow'}
speeds={'Без анимаций':0.0,'Быстро':0.5,'Стандарт':0.9,'Плавно':1.4}
def js(source):
    api=dbus.SessionBus().get_object('org.kde.plasmashell','/PlasmaShell')
    return str(api.evaluateScript(source,dbus_interface='org.kde.PlasmaShell',timeout=6)).strip()
def state():
    data=json.loads(js('''
    var d=desktopsForActivity(currentActivity()).find(d=>d.screen===0);
    d.currentConfigGroup=["Wallpaper","org.kde.image","General"];
    var island;panels().forEach(p=>p.widgets().forEach(w=>{if(w.type==="local.graphite.island")island=w}));
    if (!island) island={readConfig:(k,v)=>v}; island.currentConfigGroup=["General"];
    print(JSON.stringify({name:activityName(currentActivity()),image:d.readConfig("Image",""),
        dock:(panels().find(p=>p.widgets().some(w=>w.type==="org.kde.plasma.icontasks"))||{hiding:"none"}).hiding,accent:island.readConfig("accent","#c3d7d0"),
        glass:Number(island.readConfig("glass",85)),motion:String(island.readConfig("motion",true))!=="false"}))
    '''))
    data['speed']=float(subprocess.check_output(['kreadconfig6','--file','kdeglobals','--group','KDE','--key','AnimationDurationFactor','--default','0.9'],text=True).strip().replace(',','.'))
    return data

def update(data):
    if data['accent'] not in palettes.values() or not 50<=data['glass']<=98 or data['dock'] not in modes.values() or data['speed'] not in speeds.values():
        raise ValueError('Проверь параметры темы')
    result=js('var cfg='+json.dumps(data,ensure_ascii=False)+''';
    var dock=panels().find(p=>p.widgets().some(w=>w.type==="org.kde.plasma.icontasks"));
    var count=0;
    desktops().concat(panels()).forEach(d=>d.widgets().forEach(w=>{
        if(!/^local[.]graphite[.](week|island|studio|player|github|zen|control)$/.test(w.type))return;
        w.currentConfigGroup=["General"];
        var key=w.type.split(".").pop();
        if(cfg.visible && key in cfg.visible)w.writeConfig("wayneVisible",cfg.visible[key]);
        w.writeConfig("accent",cfg.accent);
        w.writeConfig("glass",cfg.glass);
        if(w.type==="local.graphite.island")w.writeConfig("motion",cfg.motion);
        w.reloadConfig();
        count++;
    }));
    if(dock && dock.hiding!==cfg.dock)dock.hiding=cfg.dock;
    print(count);
    ''')
    if not result.isdigit(): raise RuntimeError('Виджеты WayneGraphite не найдены')
    subprocess.run(['kwriteconfig6','--file','kdeglobals','--group','KDE','--key','AnimationDurationFactor','--notify',str(data['speed'])],check=True)
    subprocess.run(['qdbus6','org.kde.KWin','/KWin','org.kde.KWin.reconfigure'],check=True)
    return int(result)

css=b'''
window {background:rgba(21,25,26,0.93);color:#ecf0ee;}
label {font-family:"Noto Sans";font-size:14px;color:#e8eeeb;}
label.title {font-size:24px;font-weight:600;letter-spacing:-.4px;}
label.head {font-size:17px;font-weight:600;}
label.hint {font-size:12px;color:#acb9b6;}
label.tag {font-size:11px;letter-spacing:2px;color:#b9d1c9;font-weight:bold;}
.card {background:rgba(34,40,41,0.85);border:1px solid #394242;border-radius:20px;padding:20px;}
button {background:#343e3e;border:1px solid #475252;color:#eef3f1;border-radius:12px;box-shadow:none;padding:7px 12px;min-height:22px;}
stackswitcher button:checked {background:#49625e;}
button:hover{background:#465452;}
button.primary {background:#c3d7d0;border-color:#c3d7d0;}
button.primary label {color:#182321;font-weight:600;}
button.primary:hover{background:#dfebe6;}
button.swatch{border-radius:18px;padding:0;min-height:34px;min-width:34px;border:2px solid #202727;}
button.swatch:checked {border-color:white;box-shadow:0 0 0 2px #67837b;}
button.swatch label {color:#14261e;font-weight:bold;font-size:17px;}
scale {padding:8px 0;}
scale trough {min-height:6px;border-radius:5px;background:#414e4e;}
scale highlight {background:#bfd7ce;border-radius:5px;}
scale slider {background:#dcece5;min-width:16px;min-height:16px;border:0;border-radius:10px;}
switch:checked{background:#a6c5ba;}
'''
def label(t,style=''):
    l=Gtk.Label(label=t,xalign=0)
    if style:l.get_style_context().add_class(style)
    return l
def box(vertical=True,spacing=12,style=''):
    b=Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,spacing=spacing)
    if style:b.get_style_context().add_class(style)
    return b
def btn(t,cb,style=''):
    b=Gtk.Button(label=t)
    if style:b.get_style_context().add_class(style)
    b.connect('clicked',lambda *_:cb())
    return b
def pair(left,right):
    b=box(False,10)
    b.pack_start(left,True,True,0)
    b.pack_end(right,False,False,0)
    return b
def combo(items,value):
    c=Gtk.ComboBoxText()
    for k in items:c.append_text(k)
    c.set_active(next((i for i,v in enumerate(items.values()) if v==value),0))
    return c
class Settings(Gtk.ApplicationWindow):
    def __init__(self,app):
        super().__init__(application=app,title='WayneGraphite Settings')
        rgba=self.get_screen().get_rgba_visual()
        if rgba:self.set_visual(rgba)
        self.set_icon_name('local.graphite.settings')
        self.set_resizable(False)
        provider=Gtk.CssProvider()
        provider.load_from_data(css+b''.join(('#tone%d{background:%s;}'%(i,v)).encode() for i,v in enumerate(palettes.values())))
        Gtk.StyleContext.add_provider_for_screen(self.get_screen(),provider,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        data=state()
        page=box(True,18);page.set_border_width(24);self.add(page)
        header=box(True,3);header.add(label('WAYNEGRAPHITE    /    03','tag'));header.add(label('Настройки оболочки','title'))
        page.add(pair(header,btn('Настройки KDE',lambda:subprocess.Popen(['systemsettings']))))
        self.stack=Gtk.Stack()
        self.stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        switcher=Gtk.StackSwitcher(stack=self.stack)
        switcher.set_halign(Gtk.Align.CENTER);page.add(switcher);page.add(self.stack)
        body=box(False,16);self.stack.add_titled(body,'appearance','Оформление')
        left=box(True,14,'card');body.add(left)
        self.room=label(data['name'],'head')
        left.add(pair(self.room,label('ОБОИ','tag')))
        self.image=Gtk.Image()
        self.image.set_size_request(320,180)
        left.add(self.image)
        wallpapers=box(False,8)
        wallpapers.set_homogeneous(True)
        gallery=base.parent.parent/'gallery.py'
        if gallery.is_file():wallpapers.add(btn('Примерить обои',lambda:subprocess.Popen(['/usr/bin/python3',str(gallery)])))
        else:wallpapers.add(label('Фон выбран в настройках рабочего стола','hint'))
        self.silk=btn('Живой шёлк',self.set_silk)
        if (home/'.local/share/wallpapers/GraphiteCollection/Graphite-02.png').exists():wallpapers.add(self.silk)
        left.add(wallpapers)
        self.schedule=label('','hint');left.add(self.schedule)
        left.add(Gtk.Separator())
        left.add(label('Экран входа','head'))
        if (base/'sddm/preview.png').is_file():left.add(pair(label('WayneGraphite Silk','hint'),btn('Посмотреть',self.preview)))
        left.add(btn('Оформление блокировки',lambda:subprocess.Popen(['kcmshell6','kcm_screenlocker'])))
        right=box(True,15,'card');right.set_size_request(374,-1);body.add(right)
        self.tone=label('','hint')
        right.add(pair(label('Акцент виджетов','head'),self.tone))
        self.buttons=[]
        row=box(False,16);right.add(row)
        for i,k in enumerate(palettes):
            b=Gtk.ToggleButton();b.set_name('tone'+str(i));b.set_tooltip_text(k)
            b.get_accessible().set_name(k);b.get_style_context().add_class('swatch')
            b.connect('clicked',self.select,k)
            row.add(b);self.buttons.append(b)
        self.value=label('','hint')
        right.add(pair(label('Плотность стекла'),self.value))
        self.slider=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,50,98,1)
        self.slider.set_draw_value(False);self.slider.connect('value-changed',lambda w:self.value.set_text(str(int(w.get_value()))+' %'))
        right.add(self.slider);right.add(Gtk.Separator())
        self.dock=combo(modes,data['dock'])
        right.add(pair(label('Нижний док'),self.dock))
        self.animation=combo(speeds,data['speed'])
        right.add(pair(label('Анимации KDE'),self.animation))
        self.motion=Gtk.Switch()
        right.add(pair(label('Анимации островка'),self.motion))
        right.add(Gtk.Separator())
        right.add(label('Центр управления сохраняет плотный фон.','hint'))
        right.add(btn('Прослушать звуки',self.play_sounds))
        self.sound_player=None
        self.connect('destroy',lambda *_:self.stop_sounds())
        pages.build(self)
        self.note=label('','hint');self.note.set_max_width_chars(55);self.note.set_line_wrap(True)
        actions=box(False,10)
        actions.add(btn('По умолчанию',lambda:self.set_values({})))
        actions.add(btn('Применить',self.apply,'primary'))
        page.add(pair(self.note,actions))
        self.stack.connect('notify::visible-child',lambda *_:actions.set_visible(self.stack.get_visible_child_name() in ('appearance','widgets')))
        self.set_values(data)
        self.refresh()
        self.connect('focus-in-event',self.refresh)
        self.show_all()
    def refresh(self,*_):
        try:
            s=state();self.room.set_text(s['name'])
            p=Path(unquote(urlparse(s['image']).path))
            self.silk.set_label('Стоп-кадр' if p.name=='Graphite-02.png' else 'Живой шёлк')
            self.silk.set_tooltip_text('Сменить фон текущей комнаты сразу. Расписание продолжит работать.')
            if p.is_file():self.image.set_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(str(p),320,180,True))
            auto=s['name']=='Работа' and subprocess.call(['systemctl','--user','is-enabled','--quiet','graphite-wallpapers.timer'])==0
            self.schedule.set_text('По времени суток   ·   07 / 11 / 17 / 21 ч' if auto else 'Выбран постоянный фон')
        except Exception:self.note.set_text('Не удалось прочитать текущие обои.')
        return False
    def stop_sounds(self):
        if self.sound_player and self.sound_player.poll() is None:self.sound_player.terminate()
    def play_sounds(self):
        if self.sound_player and self.sound_player.poll() is None:
            self.stop_sounds()
            self.note.set_text('Воспроизведение остановлено.')
        else:
            self.sound_player=subprocess.Popen(['/usr/bin/paplay',str(base/'glass/Graphite.wav')])
            self.note.set_text('Повторное нажатие остановит звук.')
    def set_silk(self):
        try:
            current=state()
            name='Silk-Still.png' if current['image'].endswith('/Graphite-02.png') else 'Graphite-02.png'
            path=home/'.local/share/wallpapers/GraphiteCollection'/name
            if not path.is_file():raise FileNotFoundError(name)
            uri=json.dumps(path.as_uri())
            status=js('var d=desktopsForActivity(currentActivity()).find(d=>d.screen===0);if(d.wallpaperPlugin==="org.kde.image"){d.currentConfigGroup=["Wallpaper","org.kde.image","General"];d.writeConfig("Image",'+uri+');d.reloadConfig();print(d.readConfig("Image",""))}')
            if status!=path.as_uri():raise RuntimeError('Нет поддержки изображений')
            self.refresh()
            self.note.set_text('Фон обновлён. Расписание сохранено.')
        except Exception:self.note.set_text('Не удалось установить шёлк.')
    def preview(self):
        win=Gtk.Window(title='WayneGraphite Silk · Предпросмотр',transient_for=self)
        win.add(Gtk.Image.new_from_file(str(base/'sddm/preview.png')))
        win.show_all()
    def select(self,b,name):
        if getattr(self,'changing',False):return
        self.changing=True
        self.tone.set_text(name)
        for item,key in zip(self.buttons,palettes):
            item.set_active(key==name)
            item.set_label('✓' if key==name else '')
        self.changing=False
    def set_values(self,d):
        self.select(None,next((k for k,v in palettes.items() if v==d.get('accent')),'Шалфей'))
        self.slider.set_value(d.get('glass',85))
        self.value.set_text(str(int(self.slider.get_value()))+' %')
        self.motion.set_active(d.get('motion',True))
        if not d:
            pages.defaults(self,{})
            self.dock.set_active(0);self.animation.set_active(2)
            self.note.set_text('Нажми «Применить», чтобы вернуть исходный вид.')
    def apply(self):
        data=dict(accent=palettes[self.tone.get_text()],glass=int(self.slider.get_value()),dock=modes[self.dock.get_active_text()],speed=speeds[self.animation.get_active_text()],motion=self.motion.get_active())
        try:
            pages.collect(self,data)
            n=update(data)
            pages.save(data)
            self.note.set_text('Готово  ·  Обновлено виджетов — '+str(n))
        except Exception as e:self.note.set_text('Ошибка применения. '+str(e)[:90])
def activate(app):
    win=app.get_active_window()
    if win:win.present()
    else:Settings(app)
if __name__=='__main__':
    app=Gtk.Application(application_id='local.graphite.settings')
    app.connect('activate',activate)
    sys.exit(app.run(sys.argv))
