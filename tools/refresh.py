from pathlib import Path
import urllib.parse,dbus
desk=Path.home()/'Desktop'
urls=[]
for name in ['Библиотека','Документы','Программы','Проекты','Сборки','Учёба']:
 f=desk/name
 if f.is_dir():urls.extend([f.as_uri(),'desktop:/'+urllib.parse.quote(name),'desktop:/'+name])
if not urls:quit()
bus=dbus.SessionBus()
def notify(signal,spec,args):
 msg=dbus.lowlevel.SignalMessage('/KDirNotify','org.kde.KDirNotify',signal)
 msg.append(args,signature=spec)
 bus.send_message(msg)
notify('FilesChanged','as',urls)
for path in ['desktop:/',desk.as_uri()]:notify('FilesAdded','s',path)
bus.flush()
