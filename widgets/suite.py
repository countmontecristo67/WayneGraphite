"""Small launch bar, dated tasks and priorities."""
import datetime as dt, json, os
from pathlib import Path
from gi.repository import Gtk, Gdk, GLib

def setup(api):
    import locale
    oldpath=os.environ.get('LOCPATH')
    os.environ['LOCPATH']=str(Path(__file__).resolve().parent.parent/'orbit/locales')
    try:locale.setlocale(locale.LC_TIME,'ru_RU.UTF-8')
    except locale.Error:pass
    if oldpath is not None:os.environ['LOCPATH']=oldpath
    else:del os.environ['LOCPATH']
    globals().update({k:getattr(api,k) for k in ('box','button','label','put','pane','clear','card','heading','scroll','save','launch','Layer','DATA','HOME','TEST')})

class Planner:
    def __init__(self):
        self.file=DATA/'tasks.json'
        try:
            self.data=json.loads(self.file.read_text()) if self.file.exists() else []
            assert isinstance(self.data,list) and all(type(t['done'])==bool and t['text'] and t['priority'] in (0,1,2) and dt.date.fromisoformat(t['day']) for t in self.data)
        except Exception:self.data=None
        self.bar=pane('work','LEFT',96)
        if not TEST:
            Layer.set_anchor(self.bar,Layer.Edge.TOP,True); Layer.set_margin(self.bar,Layer.Edge.TOP,426)
        c=box(False,7,'strip');self.bar.add(c);c.set_size_request(368,-1)
        put(c,button('✧   ChatGPT',self.chat,'Запускает Codex в домашней папке'))
        self.badge=put(c,button('План дня',self.toggle,style='primary'),True)
        self.window=pane('plan',layer=Layer.Layer.TOP,keyboard=True)
        self.window.connect('key-press-event',lambda w,e:self.hide() if e.keyval==Gdk.KEY_Escape else False)
        c=card(self.window,794)
        row=heading(c,'План дня')
        put(row,button('Сегодня',self.today));put(row,button('×',self.hide,'Закрыть'))
        main=put(c,box(False,24))
        side=put(main,box(True,12))
        self.cal=put(side,Gtk.Calendar());self.cal.set_size_request(268,228)
        self.cal.connect('day-selected',self.render);self.cal.connect('month-changed',self.render)
        self.summary=put(side,label('','dim'))
        self.agenda=put(main,box(True,12),True)
        self.date=put(self.agenda,label('','accent'))
        self.items=box(True,6);put(self.agenda,scroll(self.items,204),True)
        form=put(c,box(False,8))
        self.entry=put(form,Gtk.Entry(placeholder_text='Что нужно сделать?',max_length=160),True)
        self.entry.connect('activate',self.add)
        self.priority=put(form,button('Приоритет',self.rotate))
        self.p=1;self.select_priority()
        put(form,button('+  Добавить',self.add,style='primary'))
        self.entry.connect('key-press-event',self.cancel_key)
        self.edit=None
        self.render()
        GLib.timeout_add_seconds(60,self.refresh_badge)
    def chat(self):
        launch('konsole','--separate','--show-tabbar','-p','LocalTabTitleFormat=ChatGPT','--workdir',str(HOME),'-e','codex')
    def cancel_key(self,w,e):
        if e.keyval==Gdk.KEY_Escape and self.edit is not None:
            self.edit=None;self.entry.set_text('');self.render();return True
        return False
    def select_priority(self):
        self.priority.set_label(['●  Высокий','●  Обычный','●  Низкий'][self.p])
        self.priority.set_tooltip_text('Нажми для смены приоритета')
    def rotate(self):
        self.p=(self.p+1)%3;self.select_priority()
    def today(self):
        now=dt.date.today()
        self.cal.select_month(now.month-1,now.year);self.cal.select_day(now.day)
    def day(self):
        y,m,d=self.cal.get_date();return f'{y:04}-{m+1:02}-{d:02}'
    def refresh_badge(self):
        n=sum(not t['done'] and t['day']==dt.date.today().isoformat() for t in self.data or [])
        self.badge.set_label('План дня'+('   ·   '+str(n) if n else '   ↗'))
        return True
    def render(self,*_):
        if not hasattr(self,'items'):return
        clear(self.items);self.cal.clear_marks();self.refresh_badge()
        if self.data is None:self.summary.set_text('Не удалось прочитать задачи');return
        day=self.day()
        for t in self.data:
            if t['day'][:7]==day[:7]:self.cal.mark_day(int(t['day'][8:]))
        tasks=[t for t in self.data if t['day']==day]
        done=sum(t['done'] for t in tasks)
        self.date.set_text('.'.join(reversed(day.split('-')))+'     /     '+str(done)+' из '+str(len(tasks)))
        self.summary.set_text('Дни с задачами выделены жирным')
        if not tasks:put(self.items,label('На этот день пока нет задач','dim'),True)
        for t in sorted(tasks,key=lambda t:(t['done'],t['priority'])):
            row=put(self.items,box(False,5))
            mark=put(row,button('✓' if t['done'] else '○',lambda t=t:self.complete(t),'Отметить выполнение'))
            l=put(row,label(t['text'],'dim' if t['done'] else '',True),True);l.set_tooltip_text(t['text'])
            l.set_max_width_chars(22)
            tag=put(row,label(['P1','P2','P3'][t['priority']],'accent'))
            tag.set_name('prio'+str(t['priority']))
            put(row,button('✎',lambda t=t:self.modify(t),'Изменить текст, дату и приоритет'))
            put(row,button('×',lambda t=t:self.remove(t),'Удалить'))
        self.items.show_all()
    def commit(self):
        try:save(self.file,json.dumps(self.data,ensure_ascii=False,indent=2));self.render()
        except OSError:self.summary.set_text('Не удалось записать задачи')
    def add(self,*_):
        text=self.entry.get_text().strip()
        if not text or self.data is None or self.cal.get_date()[2]==0:return
        if self.edit is None:self.edit={'done':False};self.data.append(self.edit)
        self.edit.update(text=text,priority=self.p,day=self.day())
        self.edit=None;self.entry.set_text('');self.commit()
    def complete(self,t):
        t['done']=not t['done'];self.commit()
    def modify(self,t):
        self.edit=t;self.entry.set_text(t['text']);self.entry.grab_focus();self.p=t['priority'];self.select_priority()
    def remove(self,t):
        if self.edit is t:self.edit=None;self.entry.set_text('')
        self.data.pop(next(i for i,v in enumerate(self.data) if v is t));self.commit()
    def toggle(self):
        if self.window.get_visible():self.hide()
        else:
            if self.edit is None:self.today()
            self.window.show_all();self.entry.grab_focus()
    def hide(self):self.window.hide()
    def active(self,yes):
        if yes:self.refresh_badge();self.bar.show_all()
        else:self.hide();self.bar.hide()
