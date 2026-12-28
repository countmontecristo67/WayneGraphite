import os, json, tempfile, subprocess, sys, unittest, zipfile
from pathlib import Path
from unittest.mock import patch, Mock, call
from tools import protocols as p
from tools import backup as b
from install import src

class Protocols(unittest.TestCase):
    def test_select_exact(self):
        menu=Mock()
        items=[(9,{'label':'Test 2','toggle-state':1},[]),(12,{'label':'Test','toggle-state':0},[])]
        menu.GetLayout.return_value=1,(0,{},[(2,{},items)])
        self.assertEqual(p.status(menu,'Test'),(12,False,False))
        items.append(items[1])
        self.assertEqual(p.status(menu,'Test'),(None,False,False))
    def test_reconnect(self):
        with patch.object(p,'tray') as tray,patch.object(p,'status',side_effect=[
          (1,False,False),(1,True,False),(1,True,True)]),patch.object(p,'tunnel',return_value=False),patch.object(p,'launch') as launch,patch.object(p.time,'sleep'):
            p.vpn('Test')
            tray.return_value.Event.assert_called_once()
            launch.assert_called_once_with('happ','happ://connect')
    def test_offline(self):
        with patch.object(p,'tray',return_value=None),patch.object(p,'launch') as launch,patch.object(p.time,'sleep'):
            with self.assertRaises(RuntimeError):p.vpn('Test')
            launch.assert_called_once_with('happ','happ://open')
    def test_examples(self):
        data=json.loads((src/'desktop/protocols.example.json').read_text())
        data['vpn']='Test'
        with patch.object(p,'config',return_value=data),patch.object(p,'MUSIC',src/'media/Study.wav'),patch.object(p,'vpn') as vpn,patch.object(p,'switch') as switch,patch.object(p,'launch') as launch,patch.object(p.sp,'run') as command,patch.object(p.dbus,'SessionBus'),patch.object(p.dbus,'Interface') as api,patch.object(p.shutil,'which',side_effect=lambda x:x):
            for k in data['profiles']:p.run(k)
            self.assertEqual(vpn.call_args_list,[call('Test')]*4)
            self.assertEqual(switch.call_args_list,[call('Работа'),call('Работа'),call(None),call('Дзен')])
            api.return_value.Focus.assert_called_once()
            self.assertEqual(launch.call_count,4)
            self.assertNotIn('--yolo',str(launch.call_args_list))
            command.assert_any_call(['systemctl','--user','restart',p.UNIT],check=True)
            vpn.side_effect=RuntimeError
            with self.assertRaises(RuntimeError):p.run('work')
            self.assertEqual(launch.call_count,4)

class Backup(unittest.TestCase):
    def test_snapshot(self):
        with tempfile.TemporaryDirectory() as d,patch.object(b,'H',Path(d)),patch.object(b,'STORE',Path(d)/'copies'),patch.object(b,'EXTRA',[]):
            f=Path(d)/'.config/WayneGraphite/settings.json'
            f.parent.mkdir(parents=True)
            f.write_text('first')
            archive=b.create()
            f.write_text('second')
            b.restore(archive)
            self.assertEqual(f.read_text(),'first')
            self.assertEqual(len(list(b.STORE.glob('*safety.zip'))),1)
            with zipfile.ZipFile(archive,'a') as z:z.writestr('other','oops')
            with self.assertRaises(ValueError):b.verify(archive)
if __name__=='__main__':unittest.main()
