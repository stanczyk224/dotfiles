"""Offline tests use the real desktop configuration as read-only input."""
import sys,os,tempfile,shutil,unittest,io,json,struct,time,statistics,datetime
from pathlib import Path
from unittest.mock import Mock,patch
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'app'),str(root/'scripts')]
import panel as p, system as s, manage
import cairo,psutil
class Tests(unittest.TestCase):
    def test_hits(self):
        ids=list(range(1,14));w=1796
        for progress in range(101):
            a=progress/100
            for x in range(94,int(480+304*a),5):
                self.assertEqual(p.hits(x,w,ids,a),'sword')
        for x,j in zip(p.positions(w,13),ids):self.assertEqual(p.hits(x,w,ids,1),j)
        for i,name in enumerate(s.NAMES):self.assertEqual(p.hits(w-394+44*i,w,ids,1),name)
        self.assertEqual(p.hits(47,w,ids,1),'book')
        self.assertEqual(p.hits(w-85,w,ids,1),'clock')
    def test_ipc(self):
        class Stream(io.BytesIO):
            sendall=io.BytesIO.write
            def recv(self,n):return self.read(min(n,3))
        sock=Stream();s.send(sock,2,'["workspace","window"]');sock.seek(0)
        self.assertEqual(s.receive(sock),(2,['workspace','window']))
        with self.assertRaises(EOFError):s.receive(sock)
        for full in [0,1]:
            tree=dict(type='root',nodes=[dict(type='workspace',num=7,floating_nodes=[dict(window=31,type='con',fullscreen_mode=full)])])
            self.assertEqual(s.workspace_state(tree,[dict(num=7,focused=True)]),(7,{7},bool(full)))
        with patch.object(s,'spawn') as call:
            for n in range(1,14):
                s.workspace(n)
                self.assertIn(str(n),call.call_args.args[1])
    def test_actions(self):
        items=s.directory()
        self.assertFalse(set(s.COMMANDS)-{item[0] for item in items})
        with patch.object(s,'spawn') as call,patch.object(s,'query',return_value='enabled'):
            for item in items[:13]:s.execute(item)
            self.assertEqual(call.call_count,13)
            for i in range(6):
                for label,cmd in s.controls(i)[1]:
                    self.assertTrue(s.binary(cmd[0]),cmd)
            stub=Mock();stub.scale=1;stub.width.return_value=1796;stub.ids=list(range(1,14));stub.p=1
            p.Panel.click(stub,None,Mock(x=550,button=1))
            call.assert_called_with('kitty','--session=none','-e','btop')
        b=p.Grimoire.__new__(p.Grimoire)
        b.all=items;b.items=items;b.index=0;b.term='';b.w=Mock();b.closing=False;b.close=Mock();b.last_shape=1;b.panel=Mock()
        for ch in 'StockFlow':b.key(None,Mock(state=0,keyval=ord(ch)))
        self.assertEqual(b.items[0][0],'stockflow')
        b.key(None,Mock(state=0,keyval=p.Gdk.KEY_Return));b.close.assert_called_with(True)
        b.key(None,Mock(state=0,keyval=p.Gdk.KEY_Escape));b.close.assert_called_with()
    def test_grimoire(self):
        from types import SimpleNamespace
        self.assertTrue(s.is_book_tick(0x80000007,{'payload':'frieren-grimoire','first':False}))
        self.assertFalse(s.is_book_tick(0x80000007,{'payload':'other'}))
        self.assertFalse(s.is_book_tick(0x80000007,{'first':True,'payload':'frieren-grimoire'}))
        panel=p.Panel.__new__(p.Panel)
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        panel.book_id=Path(tmp.name)/'test.xid'
        panel.book=None;panel.hide_card=Mock();panel.preview=False;panel.scale=1
        panel.width=lambda:1796;panel.ids=list(range(1,14));panel.p=0
        with patch.object(p,'Grimoire') as launch:
            panel.click(None,SimpleNamespace(button=1,x=48))
            panel.toggle_book()
            launch.assert_called_once_with(panel)
            launch.return_value.close.assert_called_once()
        book=p.Grimoire.__new__(p.Grimoire)
        book.panel=panel;book.closing=False;book.items=s.directory();book.index=0;book.w=Mock();book.last_shape=1;book.term="";panel.fx=True
        for k,expected in [(p.Gdk.KEY_Down,1),(p.Gdk.KEY_Up,0)]:
            book.key(None,SimpleNamespace(keyval=k,state=0))
            self.assertEqual(book.index,expected)
        book.key(None,SimpleNamespace(keyval=ord('D'),state=p.Gdk.ModifierType.MOD4_MASK|p.Gdk.ModifierType.SHIFT_MASK))
        self.assertEqual(panel.book.close.call_count,2)
        panel.book_lock.close()
    def test_page_shape(self):
        b=p.Grimoire.__new__(p.Grimoire)
        b.w=Mock();b.chrome=Mock();b.panel=Mock();b.items=s.directory();b.term='';b.index=0;b.last_shape=None
        for progress in (.08,.25,.5,.85,1,.7,.3,.08):
            b.prepare(progress)
            region=b.w.shape_combine_region.call_args.args[0]
            for x,y in [(0,0),(719,419),(0,210),(359,1),(360,419),(719,0)]:
                self.assertFalse(region.contains_point(x,y))
            self.assertTrue(region.contains_point(360,210))
            self.assertAlmostEqual(region.get_extents().width,700*progress,delta=3)
    def test_tray(self):
        from reliquary import geometry,PAD,GAP
        for n in range(1,41):
            for slot in (24,28,32,42):
                width,step,last=geometry(n,slot,234)
                self.assertLessEqual(width,234)
                self.assertEqual(width-2*PAD,(n-last)*step-GAP)
                self.assertEqual(last*step+width-2*PAD,n*step-GAP)
        self.assertEqual(geometry(3,24,234),(134,32,0))
    def test_render(self):
        img=cairo.ImageSurface(cairo.FORMAT_ARGB32,720,420);ctx=cairo.Context(img)
        for step in range(11):p.book(ctx,step/10,s.directory(),0,'')
        for m in range(1,13):p.calendar_page(ctx,2026,m)
        for i in range(6):
            panel=Mock();panel.card=s.NAMES[i];panel.value='Off';panel.actions=[('Test',['kitty'])]
            p.Panel.draw_card(panel,None,ctx)
        self.assertTrue(all(0<=v<=100 for v in s.stats()))
    def test_restore(self):
        with tempfile.TemporaryDirectory() as td:
            h=Path(td);backup=h/'state';backup.mkdir()
            for name in manage.files:
                path=h/'.config'/name;path.parent.mkdir(exist_ok=True,parents=True)
                src=Path(manage.active.read_text())/name if manage.active.exists() else manage.conf(name)
                shutil.copy2(src,path)
            originals={k:(h/'.config'/k).read_bytes() for k in manage.files}
            with patch.multiple(manage,home=h,state=backup,active=backup/'active'),patch.dict(os.environ,XDG_RUNTIME_DIR=td),patch.multiple(manage,live=Mock(),bars=Mock(return_value=[]),start=Mock(),startbar=Mock(),stop_panel=Mock(),reload=Mock()):
                manage.activate()
                cfg=manage.conf(manage.i3).read_text()
                self.assertIn('frieren --dock',cfg)
                self.assertEqual([a for a in cfg.splitlines() if a.startswith('bind')],[manage.BOOK if a==manage.OLD_BOOK else a for a in originals[manage.i3].decode().splitlines() if a.startswith('bind')]+[manage.WIDGET_KEY])
                self.assertTrue(os.access(manage.conf('i3/scripts/blur-lock'),os.X_OK))
                manage.restore()
                self.assertEqual(originals,{k:manage.conf(k).read_bytes() for k in manage.files})
                manage.start.side_effect=RuntimeError('simulated panel fault')
                with self.assertRaisesRegex(RuntimeError,'simulated'):manage.activate()
                self.assertFalse(manage.active.exists())
                self.assertEqual(originals,{k:manage.conf(k).read_bytes() for k in manage.files})
if __name__=='__main__':unittest.main()
