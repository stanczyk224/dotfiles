"""Exercise the journal against isolated files, plus the real GTK text buffer."""
import datetime as dt
from pathlib import Path
import sys, tempfile, unittest, time, statistics
from unittest.mock import Mock, patch
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'assets'),str(root/'app'),str(root/'scripts')]
from widgets import *
from celestial import EPOCH,lunar
import psutil,manage

class WidgetsTest(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.lib=store.Library(self.root/'Journal')
        self.note=self.lib.select('StockFlow AI')

    def test_storage(self):
        self.assertIn('StockFlow AI',self.note)
        self.assertIn('## Next steps',self.note)
        text=self.note+'\nUse `mvn test`\n- [x] Задача\n'
        self.lib.save(text)
        self.lib.create('Another note')
        self.lib.rename('Second')
        self.assertEqual(self.lib.load('StockFlow AI'),text)
        self.lib.delete()
        self.assertEqual(self.lib.titles(),['Second'])
        self.assertEqual(next((self.lib.root/'.trash').rglob('*.md')).read_text(),text)
        self.lib.delete()
        self.assertEqual(self.lib.titles(),['New adventure'])

    def test_safe_names(self):
        for name in ('../bad','/tmp/bad','  ','.trash','a/b','StockFlow AI'):
            with self.assertRaises(ValueError):self.lib.create(name)
        (self.lib.root/'link.md').symlink_to(self.root/'target')
        with self.assertRaises(ValueError):self.lib.create('link')
        self.assertFalse((self.root/'target').exists())

    def test_conflict(self):
        original=self.lib.path(self.lib.title)
        original.write_text('Neovim version')
        self.assertTrue(self.lib.save('Widget version'))
        self.assertEqual(original.read_text(),'Neovim version')
        self.assertEqual(self.lib.path(self.lib.title).read_text(),'Widget version')

    def test_edit_and_autosave(self):
        e=Editor.__new__(Editor)
        e.opts=store.DEFAULTS.copy();e.lib=self.lib;e.buf=Gtk.TextBuffer()
        e.tags={k:e.buf.create_tag(k) for k in ['project','heading','strong','box','done','code']}
        e.style();e.buf.set_text(self.note)
        e.status=e.name=e.actions=e.owner=e.view=Mock()
        e.loading=e.dirty=False;e.timer=0
        e.buf.connect('changed',e.changed)
        e.add_task()
        e.buf.insert_at_cursor('Разработка **API**')
        e.highlight()
        self.assertIn('- [ ] Разработка',e.text())
        it=e.buf.get_iter_at_offset(e.text().index('Разработка'))
        self.assertTrue(e.toggle(it))
        self.assertTrue(e.dirty)
        loop=GLib.MainLoop()
        GLib.timeout_add(560,lambda:loop.quit() or False)
        loop.run()
        self.assertFalse(e.dirty)
        self.assertIn('- [x] Разработка **API**',self.lib.path('StockFlow AI').read_text())
        e.ask('Delete');e.cancel()
        self.assertEqual(self.lib.titles(),['StockFlow AI'])

    def test_positions_and_styles(self):
        opts=store.DEFAULTS.copy()
        opts['clock_locked']=True
        opts['clock']=store.bounds([-150,0,4000,100],'clock',1920,1080,57)
        self.assertEqual(opts['clock'],[0,57,1920,416])
        opts['font']=20;opts['opacity']=55
        store.persist(opts,self.root/'config.json')
        self.assertEqual(opts,store.settings(self.root/'config.json'))
        Gtk.CssProvider().load_from_data(css(opts))
        view=Artifact.__new__(Artifact)
        view.kind='clock';view.opts=opts;view.lock=view.grip=Mock()
        view.update_lock()
        self.assertFalse(view.begin(None,Mock(button=1),False))

    def test_pause(self):
        mgr=Widgets.__new__(Widgets)
        mgr.opts=store.DEFAULTS.copy();mgr.parts=[Mock(),Mock()]
        with patch.object(store,'OFF',self.root/'disabled'):
            for value in [True,False]:
                mgr.sync(value)
                for item in mgr.parts:item.visible.assert_called_with(value)
            store.OFF.touch();mgr.sync(True)
            self.assertEqual(mgr.parts[0].visible.call_args.args,(False,))
        view=Artifact.__new__(Artifact);view.on=False;view.timer=0;view.kind='clock'
        with patch.object(GLib,'timeout_add') as timer:
            view.schedule();timer.assert_not_called()

    def test_frame_cache(self):
        path=self.root/'wall.bgra'
        pixels=bytes(range(128))
        path.write_bytes(pixels)
        dest=cairo.ImageSurface(cairo.FORMAT_ARGB32,3,2)
        self.assertTrue(fill_wall(dest,path,2,1,8))
        self.assertEqual(bytes(dest.get_data()),pixels[40:52]+pixels[72:84])
        self.assertFalse(fill_wall(dest,path,6,0,8))
        self.assertFalse(fill_wall(dest,path,0,3,8))
        v=Artifact.__new__(Artifact)
        v.kind='clock';v.timer=0;v.on=True;v.editor=None;v.win=Mock();v.drag=None
        v.chrome=dest;v.frame_key=(3,2)
        v.visible(False)
        self.assertIsNone(v.chrome)
        self.assertIsNone(v.frame_key)
        self.assertEqual(still_dial.cache_info().currsize,0)
        v.sliders=None
        v.update_controls()

    def test_lunar(self):
        self.assertEqual(lunar(EPOCH)[1:],('New moon',0))
        self.assertEqual(lunar(dt.datetime(2000,1,21,4,40,tzinfo=dt.timezone.utc).timestamp())[1:],('Full moon',100))
        for h in [0,11,12,23]:
            for twelve in [False,True]:
                surf=cairo.ImageSurface(cairo.FORMAT_ARGB32,400,400)
                dial(cairo.Context(surf),400,400,dt.datetime(2026,12,20,h,59,59).astimezone(),2,dict(store.DEFAULTS,twelve=twelve))

    def test_binding(self):
        cfg=manage.conf('i3/config').read_text()
        self.assertEqual(cfg.count(manage.WIDGET_KEY),1)
        self.assertEqual(manage.bind_widgets(cfg),cfg)
        with self.assertRaises(RuntimeError):manage.bind_widgets('bindsym $mod+u focus left')
        self.assertEqual(host.WIDGET_TICKS['frieren-widgets-toggle'],'toggle')

def bench():
    c=cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32,365,397))
    for fps in [13,1]:
        samples=[]
        start=time.monotonic();cpu=time.process_time()
        for i in range(3*fps):
            t=time.monotonic()
            dial(c,365,397,dt.datetime.now().astimezone(),t*.55 if fps>1 else 0,store.DEFAULTS)
            samples.append((time.monotonic()-t)*1e3)
            time.sleep(max(0,start+(i+1)/fps-time.monotonic()))
        elapsed=time.monotonic()-start
        print(f'{fps} fps clock, {statistics.median(samples):.2f} ms median, {100*(time.process_time()-cpu)/elapsed:.2f}% one core, {psutil.Process().memory_info().rss/2**20:.1f} MiB test process')

if __name__=='__main__':
    if '--bench' in sys.argv:bench()
    else:unittest.main()
