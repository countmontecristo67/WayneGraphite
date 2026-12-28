#!/usr/bin/python3
"""WayneGraphite local snapshots. Only restore trusted, private archives."""
import datetime, hashlib, json, os, shutil, tempfile, zipfile, argparse, sys
from pathlib import Path, PurePosixPath
H=Path.home()
STORE=H/'Backups/WayneGraphite'
CONFIG='kdeglobals kglobalshortcutsrc kactivitymanagerdrc kwinrc kwinrulesrc plasmarc plasmashellrc plasma-org.kde.plasma.desktop-appletsrc plasma_workspace.notifyrc kscreenlockerrc ksplashrc dolphinrc konsolerc gtk-3.0/settings.ini gtk-4.0/settings.ini graphite WayneGraphite'.split()
ROOTS=['.config/'+s for s in CONFIG]+['.local/share/'+s for s in (
 'debian-style','graphite-widgets/ambient.json','user-places.xbel','WayneGraphite','kio/servicemenus/graphite-shelf.desktop',
 'applications/md.obsidian.Obsidian.desktop','applications/org.kde.dolphin.desktop','icons/GraphiteMetal',
 'plasma/desktoptheme/GraphiteStudio','plasma/look-and-feel/local.graphite.boot','kwin/effects/graphite-mission',
 'kwin/effects/graphite-rooms','kwin/scripts/graphite-cycle','sounds/Graphite')]+[
 'Documents/Graphite-Handoff','projects/WayneGraphite','.local/bin/graphite-obsidian','.local/bin/wayne-dolphin',
 '.config/systemd/user/plasma-plasmashell.service.d/graphite-osd.conf','.config/systemd/user/plasma-dolphin.service.d/wayne.conf',
 'Documents/Obsidian Vault/.obsidian/snippets/graphite-zen.css','Documents/Obsidian Vault/.obsidian/app.json',
 'Documents/Obsidian Vault/.obsidian/appearance.json']
PATTERNS=['.local/share/'+p for p in ('wallpapers/Graphite*','plasma/plasmoids/local.graphite.*','applications/local.graphite.*','applications/*waynegraphite*','konsole/Graphite*','color-schemes/Graphite*')]+['.config/systemd/user/'+p for p in ['wayne*.service','graphite*','*target.wants/graphite*','plasma-plasmashell.service.wants/graphite*']]
EXTRA=['/usr/share/plymouth/themes/graphite-studio','/usr/share/sddm/themes/graphite-silk','/etc/sddm.conf.d/99-graphite-silk.conf','/etc/default/grub','/etc/plymouth/plymouthd.conf']
SKIP={'__pycache__','.git','testconfig','testdata','teststate','node_modules','.env','testfiles'}
def files(path):
    if path.name in SKIP or path.suffix in ('.log','.pyc','.dat','.deb') or path==H/'Documents/Graphite-Handoff/wayne/build':return
    if path.is_symlink() or path.is_file():yield path
    elif path.is_dir():
        for p in sorted(path.iterdir()):yield from files(p)
def roots():
    return [H/r for r in ROOTS]+[p for pattern in PATTERNS for p in H.glob(pattern)]+[Path(p) for p in EXTRA]
def digest(b):return hashlib.sha256(b).hexdigest()
def create(tag='manual'):
    STORE.mkdir(mode=0o700,parents=True,exist_ok=True)
    name='WayneGraphite-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'-'+tag+'.zip'
    entries={}
    with tempfile.NamedTemporaryFile(dir=STORE,delete=False) as t:tmp=Path(t.name)
    try:
        with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=2) as z:
            for root in roots():
                for p in files(root):
                    key='home/'+str(p.relative_to(H)) if p.is_relative_to(H) else 'system/'+str(p.relative_to('/'))
                    if key in entries:continue
                    link=p.is_symlink()
                    b=os.readlink(p).encode() if link else p.read_bytes()
                    z.writestr(key,b)
                    entries[key]=[digest(b),p.lstat().st_mode&0o777,link]
            z.writestr('manifest.json',json.dumps(dict(format=1,home=str(H),files=entries),ensure_ascii=False))
        verify(tmp)
        tmp.replace(STORE/name)
    finally:tmp.unlink(missing_ok=True)
    return STORE/name
def verify(archive,target=None):
    with zipfile.ZipFile(archive) as z:
        data=json.loads(z.read('manifest.json'))
        if data['format']!=1 or not data['files']:raise ValueError('Неверный формат')
        if len(z.namelist())!=len(data['files'])+1:raise ValueError('Неверный состав архива')
        for key,(expected,mode,link) in data['files'].items():
            parts=PurePosixPath(key).parts
            if len(parts)<2 or parts[0] not in ('home','system') or '..' in parts:raise ValueError(key)
            b=z.read(key)
            if digest(b)!=expected:raise ValueError(key)
            if target:
                p=target/key
                if any(d.is_symlink() for d in p.parents):raise ValueError(key)
                p.parent.mkdir(parents=True,exist_ok=True)
                if link:p.symlink_to(b.decode())
                else:p.write_bytes(b);p.chmod(mode)
        return data
def restore(archive):
    STORE.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=STORE) as tmp:
        tmp=Path(tmp)
        data=verify(archive,tmp)
        if data['home']!=str(H):raise ValueError('Другой домашний каталог. Используй распаковку для переноса.')
        todo=[]
        for key,(_,mode,link) in data['files'].items():
            if not key.startswith('home/'):continue
            f=H/key[5:]
            if not (key[5:] in ROOTS or any(key[5:].startswith(r+'/') for r in ROOTS) or any(PurePosixPath(key[5:]).match(p) or any(d.match(p) for d in PurePosixPath(key[5:]).parents) for p in PATTERNS)):raise ValueError(key)
            if f.parent.resolve()!=f.parent or (f.is_dir() and not f.is_symlink()):raise ValueError('Проверь путь '+str(f))
            todo.append((tmp/key,f))
        print('Снимок перед восстановлением:',create('safety'))
        for source,dest in todo:
            dest.parent.mkdir(parents=True,exist_ok=True)
            with tempfile.TemporaryDirectory(dir=dest.parent) as stage:
                item=Path(stage)/'restore'
                shutil.copy2(source,item,follow_symlinks=False);item.replace(dest)
        print('Восстановлены пользовательские файлы. Заверши сеанс и войди снова.')
if __name__=='__main__':
    os.umask(0o077)
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['create','verify','unpack','restore'])
    parser.add_argument('archive',nargs='?',type=Path)
    parser.add_argument('--apply',action='store_true')
    parser.add_argument('--tag',choices=['manual','before','ready'],default='manual')
    args=parser.parse_args()
    STORE.mkdir(mode=0o700,parents=True,exist_ok=True)
    if args.action=='create':print(create(args.tag))
    elif not args.archive:parser.error('Укажи архив')
    elif args.action=='unpack':
        dest=Path(tempfile.mkdtemp(prefix='WayneGraphite-',dir=STORE));verify(args.archive,dest);print(dest)
    elif args.action=='restore' and args.apply:restore(args.archive)
    else:print('Проверено файлов:',len(verify(args.archive)['files']))
