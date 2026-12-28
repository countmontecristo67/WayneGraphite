import os,sys,signal,subprocess,threading,datetime,json,tempfile,math
from pathlib import Path
import gi,dbus,dbus.service,dbus.mainloop.glib,cairo
gi.__path__.append(str(Path(__file__).resolve().parent/"lib/usr/lib/python3/dist-packages/gi"))
gi.require_foreign("cairo")
gi.require_version('Gtk','3.0')
gi.require_version('GtkLayerShell','0.1')
from gi.repository import Gtk,Gdk,GLib,Gio,Pango,GtkLayerShell as Layer
from mixer import Mixer,TRACKS
import projects, suite
BASE=Path(__file__).resolve().parent
TEST=False
HOME=Path.home()
DATA=Path(tempfile.mkdtemp()) if TEST else HOME/'.local/share/graphite-widgets'
DATA.mkdir(mode=0o700,parents=True,exist_ok=True)
MIX=DATA/'ambient.json'
rooms={}
def load_rooms():
    a=dbus.Interface(dbus.SessionBus().get_object('org.kde.ActivityManager','/ActivityManager/Activities'),'org.kde.ActivityManager.Activities')
    rooms.update({str(a.ActivityName(i)):str(i) for i in a.ListActivities(signature='')})
def save(path,text):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile('w',dir=path.parent,delete=False) as out:
        out.write(text)
    os.replace(out.name,path)
def launch(*cmd):
    if not TEST:subprocess.Popen(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,env=launch_env)
launch_env={k:v for k,v in os.environ.items() if k not in ('LD_LIBRARY_PATH','GI_TYPELIB_PATH')}
def box(vertical=False,space=10,style=''):
    w=Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,spacing=space)
    if style:w.get_style_context().add_class(style)
    return w
def put(parent,child,expand=False):
    parent.pack_start(child,expand,True,0)
    return child
def label(text,style='',ellipsis=False):
    l=Gtk.Label(label=text,xalign=0)
    if style:l.get_style_context().add_class(style)
    if ellipsis:l.set_ellipsize(Pango.EllipsizeMode.END);l.set_max_width_chars(28)
    return l
def button(text,cb,tip='',style=''):
    b=Gtk.Button(label=text)
    b.connect('clicked',lambda *_:cb())
    if tip:b.set_tooltip_text(tip)
    if style:b.get_style_context().add_class(style)
    return b
def scroll(child,height):
    w=Gtk.ScrolledWindow()
    w.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
    w.set_min_content_height(height)
    w.add(child)
    return w
def clear(w):
    for child in w.get_children():child.destroy()
def pane(name,side='',margin=0,layer=Layer.Layer.BOTTOM,keyboard=False,bottom=0):
    w=Gtk.Window(title='WayneGraphite '+name)
    w.set_decorated(False)
    w.set_app_paintable(True)
    w.set_visual(w.get_screen().get_rgba_visual() or w.get_screen().get_system_visual())
    w.connect('delete-event',lambda *_:True)
    if not TEST:
        Layer.init_for_window(w);Layer.set_namespace(w,'graphite-'+name)
        Layer.set_layer(w,layer)
        if keyboard:Layer.set_keyboard_mode(w,Layer.KeyboardMode.ON_DEMAND)
        if side:
            edge=getattr(Layer.Edge,side)
            Layer.set_anchor(w,edge,True); Layer.set_margin(w,edge,margin)
        if bottom:
            Layer.set_anchor(w,Layer.Edge.BOTTOM,True);Layer.set_margin(w,Layer.Edge.BOTTOM,bottom)
        if name=='focus':
            Layer.set_exclusive_zone(w,-1)
            for e in [Layer.Edge.LEFT,Layer.Edge.RIGHT,Layer.Edge.TOP,Layer.Edge.BOTTOM]:Layer.set_anchor(w,e,True)
    return w
def card(w,width):
    c=box(True,14,'card');c.set_size_request(width,-1);w.add(c)
    return c
def heading(c,name,action=None):
    row=put(c,box())
    put(row,label(name,'title'),True)
    if action:put(row,action)
    return row

class Zen:
    def __init__(self):
        self.audio=Mixer();self.on=False;self.focus=False
        self.notes=pane('notes','LEFT',72,keyboard=True)
        self.ambient=pane('ambient','RIGHT',72)
        self.dimmer=pane('focus',layer=Layer.Layer.TOP,keyboard=True)
        self.dimmer.set_name('dimmer')
        self.dimmer.set_app_paintable(False)
        center=box(True,15)
        center.set_halign(Gtk.Align.CENTER);center.set_valign(Gtk.Align.CENTER)
        self.dimmer.add(center)
        self.clock=put(center,label('','clock'));self.clock.set_xalign(.5)
        self.day=put(center,label('','day'));self.day.set_xalign(.5)
        self.day.set_margin_bottom(12)
        self.tick();GLib.timeout_add_seconds(10,self.tick)
        put(center,button('Выйти из фокуса',self.toggle_focus))
        for w in [self.notes,self.dimmer,self.ambient]:
            w.connect('key-press-event',self.key)
        c=card(self.notes,344)
        row=put(c,box(False,12))
        put(row,Gtk.Image.new_from_icon_name('accessories-text-editor',Gtk.IconSize.DIALOG))
        names=put(row,box(True,1),True)
        put(names,label('Obsidian','title'))
        put(names,label('Заметки и связи','dim'))
        self.toggle=put(row,button('Фокус',self.toggle_focus,'Скрыть другие окна и панели'))
        self.open_button=put(c,button('Открыть хранилище   ↗',self.open_vault,'Obsidian  ·  Выход из фокуса при открытии',style='primary'))
        c=card(self.ambient,364)
        self.play=button('Играть',self.toggle_audio,style='primary')
        heading(c,'Атмосфера',self.play)
        self.volumes=dict(zip(TRACKS,[48,0,20,0,0]))
        try:
            values=json.loads(MIX.read_text())
            self.volumes={k:max(0,min(100,int(values[k]))) for k in TRACKS}
        except (ValueError,TypeError,KeyError,OSError):pass
        self.sliders={}
        for key,text in TRACKS.items():
            row=put(c,box())
            title=put(row,label(text));title.set_size_request(116,-1)
            s=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0,100,1)
            s.set_draw_value(False);s.set_value(self.volumes[key]);s.get_accessible().set_name(text)
            put(row,s,True)
            value=put(row,label(str(self.volumes[key]),'dim'));value.set_width_chars(3);value.set_xalign(1)
            s.connect('value-changed',self.volume,key,value);self.sliders[key]=s
        self.hint=put(c,label('При выходе из Дзена звук остановится','dim'))
    def open_vault(self):
        # The focus overlay would otherwise cover the native Obsidian window.
        if self.focus:self.toggle_focus()
        launch('/usr/bin/systemd-run','--user','--quiet','--collect','--service-type=exec',
               'xdg-open','obsidian://open')
    def volume(self,s,key,value):
        self.volumes[key]=int(s.get_value());value.set_text(str(self.volumes[key]))
        self.audio.set(key,self.volumes[key])
        try:save(MIX,json.dumps(self.volumes))
        except OSError:self.hint.set_text('Ошибка сохранения уровней')
    def toggle_audio(self):
        if self.on:self.audio.close()
        else:
            try:self.audio.start(self.volumes)
            except OSError:self.hint.set_text('Не удалось открыть аудиовыход');return
        self.on=not self.on
        self.play.set_label('Стоп' if self.on else 'Играть')
    def tick(self):
        now=datetime.datetime.now()
        self.clock.set_text(now.strftime('%H:%M'))
        day='пн вт ср чт пт сб вс'.split()[now.weekday()]
        month='января февраля марта апреля мая июня июля августа сентября октября ноября декабря'.split()[now.month-1]
        self.day.set_text(f'{day}  ·  {now.day} {month}'.upper())
        return True
    def key(self,w,e):
        if self.focus and e.keyval==Gdk.KEY_Escape:self.toggle_focus();return True
        return False
    def toggle_focus(self):
        self.focus=not self.focus
        self.toggle.set_label('Выйти' if self.focus else 'Фокус')
        if self.focus:self.dimmer.show_all()
        else:self.dimmer.hide()
        for w in [self.notes,self.ambient]:
            if not TEST:Layer.set_layer(w,Layer.Layer.OVERLAY if self.focus else Layer.Layer.BOTTOM)
        self.toggle.grab_focus()
    def active(self,yes):
        if not yes:
            if self.focus:self.toggle_focus()
            if self.on:self.toggle_audio()
        for w in [self.notes,self.ambient]:
            if yes:w.show_all()
            else:w.hide()

class Shelf:
    def __init__(self):
        self.items=[]
        self.handle=pane('edge','RIGHT',0,Layer.Layer.TOP)
        self.grip=button('',self.toggle,'WayneGraphite Shelf • Перетащи сюда файлы')
        self.grip.set_name('grip');self.handle.add(self.grip)
        self.grip.remove(self.grip.get_child())
        bar=Gtk.Box();bar.set_name('bar');bar.set_valign(Gtk.Align.CENTER);bar.set_halign(Gtk.Align.CENTER)
        self.grip.add(bar)
        self.window=pane('shelf','RIGHT',16,Layer.Layer.TOP)
        c=card(self.window,340)
        heading(c,'Полка',button('×',self.hide,'Свернуть'))
        self.list=box(True,6);put(c,scroll(self.list,195),True)
        row=put(c,box())
        self.batch=put(row,button('Все файлы',self.copy,'Перетащи всё или нажми, чтобы скопировать ссылки в буфер','primary'),True)
        self.source(self.batch,None)
        self.empty=put(row,button('Очистить',self.reset,'Убрать с полки без удаления файлов'))
        self.info=put(c,label('Перетащи файлы сюда','dim'))
        for target in [self.handle,self.window]:
            target.drag_dest_set(Gtk.DestDefaults.ALL,[],Gdk.DragAction.COPY)
            target.drag_dest_add_uri_targets()
            target.connect('drag-data-received',self.receive)
            target.connect('drag-motion',self.motion)
        self.refresh()
    def motion(self,*_):
        if not self.window.get_visible():self.window.show_all()
        return False
    def toggle(self):
        if self.window.get_visible():self.hide()
        else:self.window.show_all()
    def hide(self):self.window.hide()
    def receive(self,w,context,x,y,data,info,time):
        self.add(data.get_uris() or [])
        # GTK DestDefaults.DROP sends finish with the negotiated COPY action.
    def add(self,uris):
        for u in uris:
            f=Gio.File.new_for_uri(u)
            if f.is_native() and f.get_path() and os.path.exists(f.get_path()) and f.get_uri() not in self.items:
                self.items.append(f.get_uri())
        self.refresh()
        self.window.show_all()
    def source(self,w,uri):
        w.drag_source_set(Gdk.ModifierType.BUTTON1_MASK,[],Gdk.DragAction.COPY)
        w.drag_source_add_uri_targets()
        w.connect('drag-data-get',lambda _,ctx,data,*a:data.set_uris([uri] if uri else self.items))
        w.connect('drag-begin',lambda _,ctx:Gtk.drag_set_icon_name(ctx,'folder-documents',0,0))
    def copy(self):
        # Use real URI targets for drag, local paths for text editors.
        Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text('\n'.join(Gio.File.new_for_uri(x).get_path() for x in self.items),-1)
        self.info.set_text('Пути скопированы')
    def reset(self):
        self.items.clear();self.refresh()
    def remove(self,u):
        self.items.remove(u);self.refresh()
    def refresh(self):
        clear(self.list)
        for u in self.items:
            f=Gio.File.new_for_uri(u)
            row=put(self.list,box(False,6));row.set_name('file')
            drag=put(row,Gtk.EventBox(),True);drag.set_tooltip_text(f.get_path())
            drag.add(label('⠿   '+f.get_basename(),ellipsis=True));self.source(drag,u)
            put(row,button('×',lambda u=u:self.remove(u),'Убрать с полки'))
        if not self.items:
            l=put(self.list,label('Перетащи сюда файлы\nили папки из Dolphin','dim'),True)
            l.set_xalign(.5);l.set_justify(Gtk.Justification.CENTER)
        self.batch.set_sensitive(bool(self.items));self.empty.set_sensitive(bool(self.items))
        self.info.set_text('Тяни за имя или кнопку «Все файлы»' if self.items else 'Оригиналы останутся на месте')
        self.batch.set_label(f'Все файлы  ·  {len(self.items)}' if self.items else 'Все файлы')
        self.list.show_all()
    def active(self,yes):
        if yes:self.handle.show_all()
        else:self.handle.hide();self.hide()

class Projects:
    def __init__(self):
        self.window=pane('projects','RIGHT',92)
        c=card(self.window,544)
        self.show=button('Показать',self.toggle,style='primary')
        row=heading(c,'Проекты')
        put(row,button('↻',self.load,'Обновить'));put(row,self.show)
        self.status=put(c,label('Локальные репозитории и GitHub','dim'))
        self.list=box(True,0);put(c,scroll(self.list,290),True)
        self.job=0;self.reveal=False;self.items=[]
    def active(self,yes):
        self.reveal=False;self.items=[];self.job+=1
        self.render()
        if yes:
            self.window.show_all();self.load()
        else:self.window.hide()
    def load(self):
        if TEST:return
        self.job+=1;token=self.job
        self.status.set_text('Проверяю Git и GitHub…')
        def work():
            try:remote=projects.github();online=True
            except Exception:remote={};online=False
            try:items=projects.collect(remote,projects.roots())
            except Exception:
                GLib.idle_add(self.finish,token,[],False);return
            GLib.idle_add(self.finish,token,items,online)
        threading.Thread(target=work,daemon=True).start()
    def finish(self,token,items,online):
        if token!=self.job:return False
        self.items=items
        n=sum('path' in i for i in items)
        private=sum(bool(i.get('isPrivate')) for i in items)
        self.status.set_text(f'На диске  {n}     ·     Всего  {len(items)}     ·     '+(f'Закрытые на GitHub  {private}' if online else 'GitHub недоступен'))
        self.render();return False
    def toggle(self):
        self.reveal=not self.reveal;self.render()
    def render(self):
        clear(self.list)
        self.show.set_label('Скрыть' if self.reveal else 'Показать')
        if not self.reveal or not self.items:
            l=put(self.list,label('Названия и коммиты скрыты' if not self.reveal else 'Нет проектов','dim'),True)
            l.set_xalign(.5)
        else:
            for p in self.items:
                row=put(self.list,box(False,6));row.set_name('project')
                detail=put(row,box(True,4),True)
                title=put(detail,label(p['name'],ellipsis=True))
                title.set_tooltip_text(str(p.get('path',p['name'])))
                meta=('Закрытый' if p.get('isPrivate') else ('Публичный' if p.get('url') else 'Локальный'))
                if 'path' in p:
                    meta+='  ·  Δ '+str(p['count'])
                    path=str(p['path'])
                    put(row,button('Code',lambda path=path:launch('code','-n',path),'Открыть в VS Code'))
                    put(row,button('>_',lambda path=path:launch('konsole','--workdir',path),'Открыть Konsole'))
                if 'url' in p:put(row,button('↗',lambda url=p['url']:launch('xdg-open',url),'GitHub'))
                put(detail,label(meta+'  ·  '+p['branch'],'dim',True))
                put(detail,label(p['title'],'dim',True))
        self.list.show_all()

class Bat:
    def __init__(self):
        self.window=pane('bat','LEFT',84,bottom=72)
        self.menu=pane('favorites','LEFT',84,bottom=146)
        self.button=button('',self.toggle)
        self.button.remove(self.button.get_child());self.button.set_name('bat')
        self.button.get_accessible().set_name('Bat Signal')
        area=self.area=Gtk.DrawingArea();area.set_size_request(116,66)
        area.connect('draw',self.draw)
        self.button.add(area);self.window.add(self.button)
        self.lit=False;self.light=0;self.anim=0
        self.button.connect('enter-notify-event',lambda *_:self.glow(True))
        self.button.connect('leave-notify-event',lambda *_:self.glow(False))
        c=card(self.menu,228)
        heading(c,'Избранное',button('×',self.menu.hide))
        for title,cmd in [('Firefox',['firefox-esr']),('Konsole',['konsole']),('Файлы',[str(HOME/'.local/bin/wayne-dolphin') if (HOME/'.local/bin/wayne-dolphin').is_file() else 'dolphin']),('VS Code',['code']),('WayneGraphite',['gtk-launch','local.graphite.settings'])]:
            put(c,button(title,lambda cmd=cmd:self.open(cmd)))
    def glow(self,on):
        self.lit=on
        if not self.anim:self.anim=GLib.timeout_add(25,self.tick)
        return False
    def tick(self):
        self.light=max(0,min(1,self.light+(.12 if self.lit else -.1)))
        self.area.queue_draw()
        if self.light in (0,1):self.anim=0;return False
        return True
    def draw(self,w,cr):
        cr.translate(w.get_allocated_width()/2,w.get_allocated_height()/2)
        v=self.light
        if v:
            cr.move_to(-52,-29);cr.line_to(52,-29);cr.line_to(4,38);cr.line_to(-4,38);cr.close_path()
            g=cairo.LinearGradient(0,-29,0,38)
            g.add_color_stop_rgba(0,.72,.83,.9,0);g.add_color_stop_rgba(1,.72,.83,.9,.28*v)
            cr.set_source(g);cr.fill()
            for i in range(3):
                x=9*math.sin(5*v+i*2);y=i*11-10
                g=cairo.RadialGradient(x,y,0,x,y,27)
                g.add_color_stop_rgba(0,.7,.88,1,.22*v);g.add_color_stop_rgba(1,.7,.88,1,0)
                cr.set_source(g);cr.paint()
        cr.scale(.79+.12*v,.79+.12*v)
        cr.set_source_rgba(.86,.91,.94,.78+.22*v)
        for s in (-1,1):
            cr.save();cr.scale(s,1);cr.move_to(0,-13);cr.line_to(3,-13);cr.line_to(6,-19);cr.line_to(7,-9)
            cr.curve_to(18,-6,19,-15,23,-19);cr.line_to(54,-19)
            cr.curve_to(43,-11,42,-5,45,6);cr.curve_to(32,3,26,6,23,11)
            cr.curve_to(12,9,6,13,0,22);cr.line_to(-.5,20);cr.line_to(-.5,-13);cr.fill();cr.restore()
    def toggle(self):
        if self.menu.get_visible():self.menu.hide()
        else:self.menu.show_all()
    def open(self,cmd):
        self.menu.hide();launch(*cmd)
    def active(self,yes):
        if yes:self.window.show_all()
        else:self.window.hide();self.menu.hide()

prefs={}
css=None
def style():
    import re
    global css,prefs
    try:prefs=json.loads((HOME/'.config/WayneGraphite/settings.json').read_text()) if not TEST else {}
    except (OSError,ValueError):prefs={}
    screen=Gdk.Screen.get_default()
    text=(BASE/'skin.css').read_text()
    color=prefs.get('accent','#add1ed')
    if re.fullmatch('#[a-fA-F0-9]{6}',color):text=text.replace('#add1ed',color)
    if 'glass' in prefs:
        text=re.sub(r',\.9[467]\)',',%.2f)'%(max(50,min(98,prefs['glass']))/100),text)
    provider=Gtk.CssProvider()
    provider.load_from_data(text.encode())
    if css:Gtk.StyleContext.remove_provider_for_screen(screen,css)
    css=provider
    Gtk.StyleContext.add_provider_for_screen(screen,css,Gtk.STYLE_PROVIDER_PRIORITY_USER)
class Workspace:
    def __init__(self):
        suite.setup(sys.modules[__name__])
        self.plan=suite.Planner()
        self.zen=Zen();self.dev=Projects();self.bat=Bat();self.shelf=Shelf()
        self.layout()
    def layout(self):
        if TEST:return
        for key,w,edge,default in [
            ('bat',self.bat.window,Layer.Edge.LEFT,84),('bat',self.bat.menu,Layer.Edge.LEFT,84),
            ('plan',self.plan.bar,Layer.Edge.LEFT,96),('projects',self.dev.window,Layer.Edge.RIGHT,92),
            ('notes',self.zen.notes,Layer.Edge.LEFT,72),('ambient',self.zen.ambient,Layer.Edge.RIGHT,72)]:
            Layer.set_margin(w,edge,max(0,min(320,int(prefs.get('margins',{}).get(key,default)))))
    def change(self,room):
        self.room=room
        visible=lambda k:prefs.get('visible',{}).get(k,True)
        self.zen.active(room==rooms['Дзен'])
        if not visible('notes'):self.zen.notes.hide()
        if not visible('ambient'):
            self.zen.ambient.hide()
            if self.zen.on:self.zen.toggle_audio()
        self.dev.active(room==rooms['Разработка'] and visible('projects'))
        self.plan.active(room==rooms["Работа"] and visible('plan'))
        self.bat.active(room==rooms['Работа'] and visible('bat'))
        self.shelf.active(room!=rooms['Дзен'] and visible('shelf'))
    def close(self,*_):
        self.zen.active(False);Gtk.main_quit();return False
class ShelfBridge(dbus.service.Object):
    @dbus.service.method('local.graphite.Shelf',in_signature='',out_signature='')
    def Reload(self):
        style();self.workspace.layout();self.workspace.change(self.workspace.room)
    @dbus.service.method('local.graphite.Shelf',in_signature='',out_signature='')
    def Focus(self):
        w=self.workspace
        current=self.activities.CurrentActivity(dbus_interface='org.kde.ActivityManager.Activities')
        if current!=rooms['Дзен']:raise dbus.DBusException('Сначала открой Дзен')
        if w.room!=current:w.change(current)
        if not w.zen.focus:w.zen.toggle_focus()
    def __init__(self,bus,shelf):
        super().__init__(bus,'/Shelf')
        self.shelf=shelf
    @dbus.service.method('local.graphite.Shelf',in_signature='as',out_signature='')
    def Add(self,uris):
        self.shelf.add([str(uri) for uri in uris if uri.startswith('file:///')])
        if not self.shelf.handle.get_visible():self.shelf.hide()

def main():
    if not Layer.is_supported():sys.exit('KWin layer shell unavailable')
    dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
    bus=dbus.SessionBus()
    if bus.request_name('local.graphite.Widgets',4)!=1:return
    act='org.kde.ActivityManager.Activities'
    obj=bus.get_object('org.kde.ActivityManager','/ActivityManager/Activities')
    load_rooms()
    style();app=Workspace();app.bridge=ShelfBridge(bus,app.shelf)
    app.bridge.workspace=app;app.bridge.activities=obj
    obj.connect_to_signal('CurrentActivityChanged',app.change,dbus_interface=act)
    app.change(str(obj.CurrentActivity(dbus_interface=act)))
    for sig in (signal.SIGINT,signal.SIGTERM):GLib.unix_signal_add(GLib.PRIORITY_DEFAULT,sig,app.close)
    Gtk.main()
if __name__=='__main__':main()
