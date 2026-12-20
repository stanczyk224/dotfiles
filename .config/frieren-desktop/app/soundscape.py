"""Panel-owned effects. GTK owns policy, one background thread owns libcanberra."""
import ctypes as C
import json
import math
import os
import queue
import sys
import threading
import time
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1]/'assets/sounds'
PREFS = ASSETS.parents[1]/'sound-settings.json'
GROUPS = {
    'Hover': ('hover',),
    'Workspaces': tuple('space'+str(i) for i in range(5)),
    'Grimoire': ('book-open','book-close'),
    'Sword': ('draw','sheath'),
    'Crystals': tuple('crystal'+str(i) for i in range(6)),
    'Selection': ('click',),
    'Menus': ('menu-open','menu-close'),
    'Wallpaper': ('start',),
    'Stockflow': ('water',),
    'Notifications': ('bell',),
    'Errors': ('error',),
    'Success': ('success',),
    'Startup': ('login','logout'),
}
CATEGORY = {sound:key for key,names in GROUPS.items() for sound in names}
DEFAULT = dict.fromkeys(GROUPS,True) | {'enabled':True,'volume':35}
COOLDOWN = {'Hover':.18,'Notifications':.75,'Workspaces':.11,'Menus':.145,
            'Crystals':.19,'Wallpaper':.45,'Errors':.48,'Success':.25,'Startup':2.}


class Player:
    """Explicit Pulse driver uses pipewire-pulse. Never fall back to direct ALSA."""
    def __init__(self, driver=b'pulse'):
        self.lib = C.CDLL('libcanberra.so.0')
        self.ctx = C.c_void_p()
        self.samples = {}
        self.driver = driver
        self.retry = 0
        for name in CATEGORY:
            try:
                content = (ASSETS/(name+'.wav')).read_bytes()
                fd = os.memfd_create(name)
                try:
                    os.write(fd,content)
                    os.lseek(fd,0,0)
                except OSError:
                    os.close(fd)
                    raise
                self.samples[name] = fd
            except OSError:
                continue

    def reset(self):
        if self.ctx.value:
            self.lib.ca_context_destroy(self.ctx)
            self.ctx = C.c_void_p()

    def close(self):
        self.reset()
        for fd in self.samples.values():
            os.close(fd)
        self.samples.clear()

    def play(self,name,volume,slot):
        if name is None:
            if self.ctx.value:
                for i in range(3):
                    self.lib.ca_context_cancel(self.ctx,i)
            return
        if name not in self.samples or time.monotonic()<self.retry:
            return
        lib = self.lib
        if not self.ctx.value:
            if (lib.ca_context_create(C.byref(self.ctx))<0 or
                    lib.ca_context_set_driver(self.ctx,self.driver)<0 or
                    lib.ca_context_open(self.ctx)<0):
                self.reset()
                self.retry = time.monotonic()+5
                return
        lib.ca_context_cancel(self.ctx,slot)
        result = lib.ca_context_play(self.ctx,slot,
            b'application.name',b'Frieren Arcane Desktop',
            b'media.role',b'event',b'media.name',name.encode(),
            b'media.filename',f'/proc/self/fd/{self.samples[name]}'.encode(),
            b'canberra.volume',f'{20*math.log10(volume/100):.2f}'.encode(),
            b'canberra.cache-control',b'never',None)
        if result<0:
            self.reset()
            self.retry = time.monotonic()+3
        return result


class Manager:
    def __init__(self,path=PREFS):
        self.path = path
        self.options = DEFAULT.copy()
        try:
            data = json.loads(path.read_text())
            for k,v in DEFAULT.items():
                if type(data.get(k)) is type(v):
                    self.options[k] = data[k]
            self.options['volume'] = max(0,min(100,self.options['volume']))
        except (OSError,ValueError,AttributeError):
            pass
        self.last = {}
        self.jobs = queue.Queue(8)
        self.worker = None
        self.window = None
        self.preview_index = {}
        self.save_timer = 0

    def start(self):
        if not self.worker:
            self.worker = threading.Thread(target=self.run,daemon=True,name='Arcane sounds')
            self.worker.start()

    def run(self):
        try:
            player = Player()
        except OSError as exc:
            print('Sound effects unavailable',exc,file=sys.stderr)
            return
        try:
            while True:
                job = self.jobs.get()
                if job is None:
                    break
                name,volume,slot,when = job
                if name is None or time.monotonic()-when<.25:
                    player.play(name,volume,slot)
        finally:
            player.close()

    def put(self,job):
        try:
            self.jobs.put_nowait(job)
        except queue.Full:
            try:self.jobs.get_nowait()
            except queue.Empty:pass
            self.jobs.put_nowait(job)

    def stop(self):
        if self.save_timer:
            self.save()
        self.put(None)
        if self.worker:self.worker.join(.15)

    def play(self,name,preview=False):
        group = CATEGORY.get(name)
        o = self.options
        if not group or not self.worker or not o['enabled'] or not o['volume']:
            return False
        if not preview and not o[group]:
            return False
        now = time.monotonic()
        key = name if group in ('Sword','Grimoire','Startup') else group
        if not preview and now-self.last.get(key,-10)<COOLDOWN.get(group,.085):
            return False
        self.last[key] = now
        slot = 0 if group in ('Hover','Selection','Crystals') else 1
        if group in ('Stockflow','Menus','Startup','Errors','Notifications','Success','Wallpaper'):
            slot = 2
        self.put((name,o['volume'],slot,now))
        return False  # Safe as a one-shot GLib callback.

    def change(self,key,value):
        if self.options[key] == value:return
        self.options[key] = value
        if key=='volume' and self.window:
            from gi.repository import GLib
            if self.save_timer:GLib.source_remove(self.save_timer)
            self.save_timer = GLib.timeout_add(160,self.save)
        elif not self.save_timer:
            self.save()
        if not self.options['enabled'] or not self.options['volume']:
            self.put((None,0,0,0))
        if key=='enabled' and self.window:
            self.master.set_active(value)

    def save(self):
        self.save_timer = 0
        try:
            tmp = self.path.with_suffix('.tmp')
            tmp.write_text(json.dumps(self.options,indent=2)+'\n')
            tmp.replace(self.path)
        except OSError as exc:
            print('Sound preferences:',exc,file=sys.stderr)
            self.play('error')
        return False

    def audition(self,key):
        names = GROUPS[key]
        i = self.preview_index.get(key,0)
        self.play(names[i%len(names)],True)
        self.preview_index[key] = i+1

    def show(self):
        from gi.repository import Gtk,Gdk
        if self.window:
            self.window.present()
            return
        w = self.window = Gtk.Window(title='Arcane Sound Settings')
        w.set_type_hint(Gdk.WindowTypeHint.DIALOG)
        w.set_name('arcane-sounds')
        w.set_position(Gtk.WindowPosition.CENTER)
        w.set_resizable(False)
        w.connect('destroy',lambda *_:setattr(self,'window',None))
        w.connect('key-press-event',lambda w,e:w.close() if e.keyval==Gdk.KEY_Escape else False)
        grid = Gtk.Grid(column_spacing=16,row_spacing=6,margin=18)
        w.add(grid)
        grid.attach(Gtk.Label(label='✧   Arcane Soundscape   ✧',name='sound-title'),0,0,3,1)
        def switch(key,title,row):
            grid.attach(Gtk.Label(label=title,xalign=0),0,row,1,1)
            sw = Gtk.Switch(active=self.options[key],valign=Gtk.Align.CENTER)
            sw.connect('notify::active',lambda s,_:self.change(key,s.get_active()))
            grid.attach(sw,1,row,1,1)
            return sw
        self.master = switch('enabled','Sound effects',1)
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0,100,1)
        scale.set_value(self.options['volume'])
        scale.set_digits(0)
        scale.set_hexpand(True)
        scale.connect('value-changed',lambda s:self.change('volume',round(s.get_value())))
        grid.attach(Gtk.Label(label='Volume',xalign=0),0,2,1,1)
        grid.attach(scale,1,2,2,1)
        for row,key in enumerate(GROUPS,3):
            switch(key,'Login & logout' if key=='Startup' else key,row)
            b = Gtk.Button(label='◇  Preview')
            b.connect('clicked',lambda _,k=key:self.audition(k))
            grid.attach(b,2,row,1,1)
        w.show_all()


audio = Manager()
