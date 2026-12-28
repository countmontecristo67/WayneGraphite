from pathlib import Path
import sys
base=Path(__file__).resolve().parent
dst=Path(sys.argv[1])/'contents/lockscreen/LockScreenUi.qml'
orig=Path('/usr/share/plasma/shells/org.kde.plasma.desktop/contents/lockscreen/LockScreenUi.qml').read_text()
if '--undo' in sys.argv:
    dst.write_text(orig)
else:
    a=orig.index('        Clock {\n            id: clock')
    b=orig.index('        ListModel {\n            id: users',a)
    part=(base/'clock.qml.part').read_text().replace('                // WEATHER',(base/'weather.part').read_text())
    part=part.replace('@HOME@',str(Path.home()))
    dst.write_text('import QtCore as Core\n'+orig[:a]+part+'\n'+orig[b:])
