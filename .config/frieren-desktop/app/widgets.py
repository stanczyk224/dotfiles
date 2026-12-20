"""Desktop-only components hosted in the Observatory's GTK main loop."""
import ctypes
import datetime as dt
import mmap
import tempfile
import os
import re
import subprocess
import time
import threading
import traceback
from pathlib import Path
import gi
gi.require_version('Gtk','3.0')
from gi.repository import Gtk, Gdk, GLib, Pango, Gio
import cairo

import journal as store
import system as host
from celestial import frame, dial, outline, still_dial
from atelier import rect, line, diamond, N, G, M, S, D, cover, light, spark

VERT=Gtk.Orientation.VERTICAL

def label(text,style='',align=0):
    item=Gtk.Label(label=text,xalign=align)
    if style:item.get_style_context().add_class(style)
    item.set_ellipsize(Pango.EllipsizeMode.END)
    return item

def button(title,action,tooltip=None):
    item=Gtk.Button(label=title)
    item.connect('clicked',lambda _:action())
    if tooltip:item.set_tooltip_text(tooltip)
    item.set_focus_on_click(False)
    return item

def pack(box,child,grow=False):
    box.pack_start(child,grow,grow,0)
    return child

def css(opts):
    data=(host.ROOT/'style/widgets.css').read_text().replace('FONT',str(opts['font']))
    colors=f"@define-color mana {opts['accent']};\n@define-color gold {opts['gold']};\n"
    return (colors+data).encode()

def backdrop(w,h):
    """File-backed feh fallback for non-composited X11. Never retain the full screen."""
    source=Path.home()/'Pictures/Wallpapers/frierenwallpaper.jpg'
    cache=Path.home()/'.cache/frieren-desktop'
    tmp=None
    try:
        stamp=source.stat().st_mtime_ns
        dest=cache/f'feh-{w}x{h}-{stamp}.bgra'
        expected=w*h*4
        if dest.is_file() and dest.stat().st_size==expected:return dest
        cache.mkdir(parents=True,exist_ok=True,mode=0o700)
        with tempfile.NamedTemporaryFile(dir=cache,delete=False) as f:
            tmp=Path(f.name)
            subprocess.run(['magick',str(source),'-resize',f'{w}x{h}^',
                            '-gravity','center','-extent',f'{w}x{h}','-alpha','opaque',
                            '-depth','8','BGRA:-'],stdout=f,stderr=subprocess.DEVNULL,
                           timeout=8,check=True)
        if tmp.stat().st_size!=expected:return None
        os.replace(tmp,dest)
        for old in cache.glob(f'feh-{w}x{h}-*.bgra'):
            if old!=dest:old.unlink(missing_ok=True)
        return dest
    except (OSError,subprocess.SubprocessError):return None
    finally:
        if tmp:tmp.unlink(missing_ok=True)

def fill_wall(surface,path,x,y,screen_width):
    """Copy native BGRA scanlines directly into the frame and unmap before returning."""
    width,height=surface.get_width(),surface.get_height()
    if x<0 or y<0 or x+width>screen_width:return False
    stride=surface.get_stride()
    try:
        with path.open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as data:
            if (y+height)*screen_width*4>len(data):return False
            out=surface.get_data()
            for row in range(height):
                pos=((y+row)*screen_width+x)*4
                out[row*stride:row*stride+width*4]=data[pos:pos+width*4]
            surface.mark_dirty()
            return True
    except (OSError,ValueError):return False

def markup(source):
    """Return text-buffer character spans without rewriting Markdown syntax."""
    pos=0
    for row in source.splitlines(True):
        end=pos+len(row.rstrip('\r\n'))
        if re.match(r'^#{1,6} ',row):
            yield ('project' if row.startswith('# ') else 'heading',pos,end)
        match=re.match(r'^\s*[-*+] \[([ xX])\]',row)
        if match:
            yield 'box',pos,pos+match.end()
            if match[1]!=' ':yield 'done',pos+match.end(),end
        for regex,tag in [(r'\*\*[^*\n]+\*\*','strong'),(r'`[^`\n]+`','code')]:
            for hit in re.finditer(regex,row):yield tag,pos+hit.start(),pos+hit.end()
        pos+=len(row)

class Editor:
    def __init__(self,widget):
        self.owner=widget
        self.opts=widget.manager.opts
        self.lib=store.Library()
        self.timer=0
        self.dirty=False
        self.loading=False
        self.root=Gtk.Box(orientation=VERT,spacing=7)
        row=pack(self.root,Gtk.Box(spacing=3))
        pack(row,button('‹',lambda:self.switch(-1),'Previous note'))
        self.name=pack(row,label('','folio',.5),True)
        pack(row,button('›',lambda:self.switch(1),'Next note'))
        self.actions=Gtk.Stack()
        pack(self.root,self.actions)
        normal=Gtk.Box(spacing=3,homogeneous=True)
        self.actions.add_named(normal,'normal')
        for title in ['New','Rename','Delete']:
            pack(normal,button(title,lambda action=title:self.ask(action)),True)
        pack(normal,button('+ Task',self.add_task),True)
        entry=Gtk.Box(spacing=4)
        self.actions.add_named(entry,'entry')
        self.field=pack(entry,Gtk.Entry(),True)
        self.field.set_placeholder_text('Note name')
        self.field.connect('activate',lambda *_:self.accept())
        self.field.connect('key-press-event',self.entry_key)
        self.field.connect('button-press-event',self.focus)
        self.submit=pack(entry,button('Save',self.accept))
        pack(entry,button('Cancel',self.cancel))
        confirm=Gtk.Box(spacing=5)
        self.actions.add_named(confirm,'confirm')
        pack(confirm,label('Move this note to trash?'),True)
        pack(confirm,button('Delete',self.accept)).get_style_context().add_class('warning')
        pack(confirm,button('Cancel',self.cancel))
        scroller=pack(self.root,Gtk.ScrolledWindow(),True)
        scroller.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
        self.view=v=Gtk.TextView()
        v.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        v.set_left_margin(9);v.set_right_margin(10)
        v.set_top_margin(4);v.set_bottom_margin(18)
        v.set_pixels_below_lines(2)
        v.set_accepts_tab(False)
        scroller.add(v)
        self.buf=v.get_buffer()
        self.tags={key:self.buf.create_tag(key) for key in ['project','heading','strong','box','done','code']}
        self.status=pack(self.root,label('','foot'))
        self.style()
        self.show(self.lib.select(self.opts['current']))
        v.connect('button-press-event',self.press)
        v.connect('key-press-event',self.key)
        self.buf.connect('changed',self.changed)
        self.monitor=Gio.File.new_for_path(str(self.lib.root)).monitor_directory(Gio.FileMonitorFlags.NONE,None)
        self.monitor.connect('changed',self.external_change)
        self.watch=0

    def focus(self,widget,event):
        self.owner.focus(event.time)
        widget.grab_focus()
        return False

    def style(self):
        for key,attrs in {
            'project':dict(foreground=self.opts['gold'],family='DejaVu Serif',weight=700,scale=1.2),
            'heading':dict(foreground=self.opts['accent'],weight=700,pixels_above_lines=6),
            'strong':dict(weight=700), 'box':dict(foreground=self.opts['gold'],weight=700),
            'done':dict(strikethrough=True,foreground='#93AABC'),
            'code':dict(family='monospace',foreground='#DEC7FA')
        }.items():self.tags[key].set_properties(**attrs)

    def highlight(self):
        buf=self.buf
        buf.remove_all_tags(*buf.get_bounds())
        for key,a,b in markup(self.text()):
            buf.apply_tag(self.tags[key],buf.get_iter_at_offset(a),buf.get_iter_at_offset(b))

    def text(self):return self.buf.get_text(*self.buf.get_bounds(),True)

    def title(self):
        self.name.set_text(self.lib.title)
        self.status.set_text('Last modified   '+self.lib.stamp())
        if self.opts['current']!=self.lib.title:
            self.opts['current']=self.lib.title
            self.owner.manager.save()

    def show(self,source):
        self.loading=True
        self.buf.set_text(source)
        self.buf.place_cursor(self.buf.get_start_iter())
        self.highlight()
        self.loading=self.dirty=False
        if self.actions.get_visible_child_name() is not None:
            self.actions.set_visible_child_name('normal')
        self.title()

    def changed(self,*_):
        if self.loading:return
        self.dirty=True
        self.status.set_text('Writing…')
        if self.timer:GLib.source_remove(self.timer)
        else:self.started=time.monotonic()
        delay=min(420,max(1,round(3000-(time.monotonic()-self.started)*1000)))
        self.timer=GLib.timeout_add(delay,self.autosave)

    def autosave(self):
        self.timer=0
        self.flush()
        return False

    def flush(self):
        if self.timer:GLib.source_remove(self.timer);self.timer=0
        if not self.dirty:return True
        try:
            conflict=self.lib.save(self.text())
            self.dirty=False
            self.highlight();self.title()
            if conflict:self.status.set_text('Outside edit preserved. Saved here as a recovered copy.')
            return True
        except (OSError,ValueError) as err:
            host.audio.play('error')
            self.status.set_text('Unsaved · '+str(err))
            return False

    def external_change(self,*_):
        if not self.watch:self.watch=GLib.timeout_add(300,self.refresh)

    def refresh(self):
        self.watch=0
        if self.dirty or self.actions.get_visible_child_name()!='normal':return False
        try:
            if not self.lib.unchanged():
                self.show(self.lib.select(self.lib.title))
        except (OSError,ValueError) as err:self.status.set_text(str(err))
        return False

    def switch(self,step):
        if not self.flush():return
        try:
            names=self.lib.titles()
            if self.lib.title not in names:self.show(self.lib.select(self.lib.title))
            else:self.show(self.lib.load(names[(names.index(self.lib.title)+step)%len(names)]))
        except (OSError,ValueError) as err:self.status.set_text(str(err))

    def ask(self,mode):
        if not self.flush():return
        self.mode=mode
        self.actions.set_visible_child_name('confirm' if mode=='Delete' else 'entry')
        if mode!='Delete':
            self.submit.set_label('Create' if mode=='New' else mode)
            self.field.set_text(self.lib.title if mode=='Rename' else '')
            self.owner.focus(Gdk.CURRENT_TIME)
            self.field.grab_focus();self.field.select_region(0,-1)

    def cancel(self):
        self.actions.set_visible_child_name('normal')
        self.view.grab_focus()

    def entry_key(self,w,e):
        if e.keyval==Gdk.KEY_Escape:self.cancel();return True
        return False

    def accept(self):
        if not self.flush():return
        name=self.field.get_text()
        try:
            if self.mode=='Delete':self.show(self.lib.delete())
            elif self.mode=='New':self.show(self.lib.create(name))
            else:self.lib.rename(name);self.title()
            self.cancel()
        except (OSError,ValueError) as err:self.status.set_text(str(err))

    def add_task(self):
        self.owner.focus(Gdk.CURRENT_TIME)
        self.view.grab_focus()
        text=self.text()
        match=re.search(r'^## Checklist[ \t]*\n(?:[-*+] \[[xX ]\][^\n]*\n)*',text,re.M)
        loc=match.end() if match else len(text)
        self.buf.place_cursor(self.buf.get_iter_at_offset(loc))
        self.buf.insert_at_cursor(('- [ ] ' if match else '\n## Checklist\n- [ ] ')+'\n')
        cursor=self.buf.get_iter_at_mark(self.buf.get_insert())
        cursor.backward_char();self.buf.place_cursor(cursor)
        self.view.scroll_mark_onscreen(self.buf.get_insert())

    def toggle(self,it,only_marker=False):
        pos=it.get_line_offset()
        start=it.copy();start.set_line_offset(0)
        end=start.copy()
        if end.ends_line():return False
        end.forward_to_line_end()
        row=start.get_text(end);new=store.toggle_box(row)
        if row==new or (only_marker and pos>row.index(']')):return False
        k=row.index('[')+1
        offset=start.get_offset()+k
        self.buf.begin_user_action()
        self.buf.delete(self.buf.get_iter_at_offset(offset),self.buf.get_iter_at_offset(offset+1))
        self.buf.insert(self.buf.get_iter_at_offset(offset),new[k])
        self.buf.end_user_action()
        self.highlight()
        host.audio.play('success' if new[k].lower()=='x' else 'click')
        return True

    def press(self,w,e):
        self.focus(w,e)
        if e.button!=1:return False
        x,y=w.window_to_buffer_coords(Gtk.TextWindowType.TEXT,int(e.x),int(e.y))
        ok,it=w.get_iter_at_location(x,y)
        return ok and self.toggle(it,True)

    def key(self,w,e):
        if e.state & Gdk.ModifierType.CONTROL_MASK:
            if e.keyval==Gdk.KEY_s:self.flush();return True
            if e.keyval==Gdk.KEY_Return:return self.toggle(self.buf.get_iter_at_mark(self.buf.get_insert()))
        return False

class Artifact:
    def __init__(self,manager,kind):
        self.kind=kind
        self.manager=manager
        self.opts=manager.opts
        self.drag=None
        self.frame_key=None
        self.editor=None
        self.timer=0
        self.on=False
        self.screen=manager.panel.monitor
        self.set_rect(self.opts[kind])
        w=self.win=Gtk.Window()
        w.set_name('arcWidget')
        w.set_title('Frieren · '+kind.capitalize())
        w.set_decorated(False);w.set_app_paintable(True)
        w.set_skip_taskbar_hint(True);w.set_skip_pager_hint(True)
        w.set_type_hint(Gdk.WindowTypeHint.DESKTOP)
        w.set_focus_on_map(False)
        w.set_keep_below(True)
        if manager.alpha:w.set_visual(w.get_screen().get_rgba_visual())
        x,y,width,height=self.rect
        w.set_default_size(width,height)
        w.move(self.screen.x+x,self.screen.y+y)
        shell=Gtk.Overlay();w.add(shell)
        self.canvas=Gtk.DrawingArea()
        self.canvas.connect('draw',self.paint_frame)
        shell.add(self.canvas)
        content=Gtk.Box(orientation=VERT,spacing=7)
        content.set_margin_start(27);content.set_margin_end(24)
        content.set_margin_top(9);content.set_margin_bottom(20)
        shell.add_overlay(content)
        header=pack(content,Gtk.Box(spacing=2))
        header.set_size_request(-1,37)
        title=Gtk.EventBox()
        title.set_visible_window(False);title.set_above_child(True)
        title.add(label('Astral Watch' if kind=='clock' else 'Adventurer’s Journal','heading'))
        pack(header,title,True)
        self.handle(title,False)
        self.lock=pack(header,button('',self.toggle_lock))
        self.options=pack(header,button('Tune',self.settings))
        self.stack=pack(content,Gtk.Stack(),True)
        if kind=='clock':
            self.drawing=Gtk.DrawingArea()
            self.drawing.connect('draw',self.paint_clock)
            self.stack.add_named(self.drawing,'artifact')
        else:
            self.editor=Editor(self)
            self.stack.add_named(self.editor.root,'artifact')
        self.sliders=None
        self.stack.set_homogeneous(False)
        grip=self.grip=Gtk.DrawingArea()
        grip.set_halign(Gtk.Align.END);grip.set_valign(Gtk.Align.END)
        grip.set_size_request(31,31)
        grip.connect('draw',self.paint_grip)
        shell.add_overlay(grip);self.handle(grip,True)
        w.connect('size-allocate',self.shape)
        self.last_size=None
        w.realize()
        w.get_window().set_override_redirect(True)
        manager.panel.lib.grimoire_no_shadow.argtypes=[ctypes.c_void_p]
        manager.panel.lib.grimoire_no_shadow.restype=None
        manager.panel.lib.grimoire_no_shadow(hash(w))
        self.update_lock()

    def focus(self,timestamp):
        native=self.manager.panel.lib.journal_focus
        native.argtypes=[ctypes.c_void_p,ctypes.c_ulong]
        native.restype=None
        native(hash(self.win),timestamp)

    def set_rect(self,rect):
        self.rect=store.bounds(rect,self.kind,self.screen.width,self.screen.height,self.manager.panel.height+5)
        self.opts[self.kind]=self.rect

    def shape(self,w,size):
        if self.last_size==(size.width,size.height) or not w.get_realized():return
        self.last_size=(size.width,size.height)
        mask=cairo.ImageSurface(cairo.FORMAT_A1,size.width,size.height)
        c=cairo.Context(mask)
        outline(c,size.width,size.height,self.kind);c.fill()
        w.shape_combine_region(Gdk.cairo_region_create_from_surface(mask))

    def paint_frame(self,w,c):
        width,height=w.get_allocated_width(),w.get_allocated_height()
        wall=self.manager.wall if not self.manager.alpha and self.opts['opacity']<100 else None
        location=tuple(self.rect[:2]) if wall else None
        key=(width,height,wall,location,*(self.opts[k] for k in ('opacity','accent','gold','base')))
        if self.frame_key!=key:
            if self.frame_key is None or self.frame_key[:2]!=(width,height):
                self.chrome=cairo.ImageSurface(cairo.FORMAT_ARGB32,width,height)
            ctx=cairo.Context(self.chrome)
            if not wall or not fill_wall(self.chrome,wall,*location,self.manager.panel.monitor.width):
                ctx.set_operator(cairo.OPERATOR_SOURCE)
                ctx.set_source_rgba(0,0,0,0 if self.manager.alpha else 1)
                ctx.paint()
                ctx.set_operator(cairo.OPERATOR_OVER)
            frame(ctx,width,height,self.kind,self.opts)
            self.frame_key=key
        c.set_operator(cairo.OPERATOR_SOURCE)
        c.set_source_surface(self.chrome,0,0)
        c.paint()
        return True

    def paint_clock(self,w,c):
        t=time.monotonic()*self.manager.speed()
        dial(c,w.get_allocated_width(),w.get_allocated_height(),dt.datetime.now().astimezone(),t,self.opts)
        return True

    def paint_grip(self,w,c):
        if not self.locked:
            for n in (10,16,22):line(c,[(n,27),(27,n)],self.opts['gold'],1.5)
        return True

    def handle(self,w,resize):
        w.add_events(Gdk.EventMask.BUTTON_PRESS_MASK|Gdk.EventMask.BUTTON_RELEASE_MASK|
                     Gdk.EventMask.POINTER_MOTION_MASK)
        w.connect('button-press-event',self.begin,resize)
        w.connect('motion-notify-event',self.move)
        w.connect('button-release-event',self.end)

    def begin(self,w,e,resize):
        if self.locked or e.button!=1:return False
        self.drag=(resize,e.x_root,e.y_root,self.rect[:])
        return True

    def move(self,w,e):
        if self.drag is None:return False
        resize,x,y,start=self.drag
        idx=2 if resize else 0
        start=start[:]
        start[idx]+=round(e.x_root-x);start[idx+1]+=round(e.y_root-y)
        if resize:
            start[2]=min(start[2],self.screen.width-start[0])
            start[3]=min(start[3],self.screen.height-start[1])
        self.set_rect(start)
        self.position()
        return True

    def position(self):
        x,y,w,h=self.rect
        self.win.resize(w,h)
        self.win.move(x+self.screen.x,y+self.screen.y)
        if self.win.get_mapped():
            self.win.get_window().move_resize(x+self.screen.x,y+self.screen.y,w,h)
        self.canvas.queue_draw()

    def end(self,*_):
        if self.drag:
            self.drag=None
            self.manager.save()
        return True

    def update_lock(self):
        self.locked=self.opts[self.kind+'_locked']
        self.lock.set_label('Unlock' if self.locked else 'Lock')
        self.grip.queue_draw()

    def toggle_lock(self):
        self.opts[self.kind+'_locked']=not self.locked
        self.update_lock();self.manager.save()
        host.audio.play('success')

    def settings(self):
        showing=self.stack.get_visible_child_name()=='settings'
        if self.editor and not self.editor.flush():return
        if self.sliders is None:
            controls=self.controls()
            self.stack.add_named(controls,'settings')
            controls.show_all()
        if not showing:self.update_controls()
        self.stack.set_visible_child_name('artifact' if showing else 'settings')
        self.options.set_label('Tune' if showing else 'Done')
        host.audio.play('menu-close' if showing else 'menu-open')
        self.schedule()

    def controls(self):
        box=Gtk.Box(orientation=VERT,spacing=5)
        pack(box,label('Shared enchantments','folio',.5))
        self.sliders={}
        self.updating=False
        for title,key,low,high in [('Opacity','opacity',35,100),('Type size','font',12,21),('Motion','motion',0,100)]:
            row=pack(box,Gtk.Box(spacing=5))
            name=pack(row,label(title));name.set_size_request(80,-1)
            slider=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,low,high,1)
            slider.set_value_pos(Gtk.PositionType.RIGHT);slider.set_digits(0)
            slider.connect('value-changed',self.adjust,key)
            pack(row,slider,True);self.sliders[key]=slider
        for name,key,choices in [
            ('Mana','accent',[M,'#C2A5FC','#89E7C6','#FFAFC5']),
            ('Metal','gold',[G,'#C7E8FA','#ECB296','#D9CAFF']),
            ('Glass','base',[N,'#211539','#10293C','#251528'])]:
            row=pack(box,Gtk.Box(spacing=8))
            tag=pack(row,label(name));tag.set_size_request(80,-1)
            for color in choices:
                b=Gtk.Button()
                gem=Gtk.DrawingArea();gem.set_size_request(25,22)
                gem.connect('draw',self.swatch,key,color)
                b.add(gem);b.connect('clicked',self.choose,key,color)
                pack(row,b,True)
        self.hour=pack(box,button('',self.hours))
        self.update_controls()
        return box

    def swatch(self,w,c,key,color):
        x=w.get_allocated_width()/2
        diamond(c,x,11,10,color,'#FFFFFF' if self.opts[key]==color else D)
        if self.opts[key]==color:spark(c,x,11,5,N if key!='base' else S)
        return True

    def update_controls(self):
        if self.sliders is None:return
        self.updating=True
        for key,slider in self.sliders.items():slider.set_value(self.opts[key])
        self.hour.set_label('Time format   ·   '+('12 hours' if self.opts['twelve'] else '24 hours'))
        self.updating=False

    def choose(self,button,key,color):
        self.opts[key]=color;self.manager.update(True)

    def hours(self):
        self.opts['twelve']=not self.opts['twelve']
        self.manager.update(False)

    def adjust(self,slider,key):
        if self.updating:return
        self.opts[key]=round(slider.get_value())
        self.manager.update(key=='font')

    def schedule(self):
        if self.timer:GLib.source_remove(self.timer);self.timer=0
        if self.kind!='clock' or not self.on or self.stack.get_visible_child_name()=='settings':return
        speed=self.manager.speed()
        self.timer=GLib.timeout_add(round(1000/(6+12*speed)) if speed else 1000,self.tick)

    def tick(self):
        self.drawing.queue_draw()
        return True

    def visible(self,on):
        if self.on==on:return
        self.on=on
        if on:
            self.position()
            self.win.show_all()
            if self.stack.get_visible_child_name() is None:self.stack.set_visible_child_name('artifact')
            self.shape(self.win,self.win.get_allocation())
            # Lowering a newly mapped widget would put it behind xwinwrap.
            if not (Path(GLib.get_user_runtime_dir())/'frieren-video/mpv.sock').exists():
                self.win.get_window().lower()
            self.position()
            if self.editor:self.editor.refresh()
        else:
            if self.editor:self.editor.flush()
            self.end()
            self.win.hide()
            self.chrome=None
            self.frame_key=None
            if self.kind=='clock':still_dial.cache_clear()
        self.schedule()

class Widgets:
    def __init__(self,panel):
        self.panel=panel
        self.opts=store.settings()
        self.parts=[]
        self.empty=False
        self.pending=0
        self.wall=None
        self.provider=Gtk.CssProvider()
        screen=panel.w.get_screen()
        self.alpha=screen.is_composited() and screen.get_rgba_visual() is not None
        self.provider.load_from_data(css(self.opts))
        Gtk.StyleContext.add_provider_for_screen(screen,self.provider,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION+1)

    def speed(self):
        if not self.panel.fx:return 0
        return self.opts['motion']/100

    def save(self):
        if self.pending:GLib.source_remove(self.pending);self.pending=0
        store.persist(self.opts)
        return False

    def update(self,styling):
        if styling:self.provider.load_from_data(css(self.opts))
        for part in self.parts:
            if styling and part.editor:part.editor.style()
            part.update_controls()
            part.win.queue_draw();part.schedule()
        if self.pending:GLib.source_remove(self.pending)
        self.pending=GLib.timeout_add(300,self.save)

    def sync(self,empty):
        self.empty=empty
        on=empty and self.opts['visible'] and not store.OFF.exists()
        if on and not self.parts:
            try:
                if not self.alpha:
                    def loaded(wall):
                        self.wall=wall
                        for part in self.parts:part.canvas.queue_draw()
                        return False
                    def load():
                        GLib.idle_add(loaded,backdrop(self.panel.monitor.width,self.panel.monitor.height))
                    threading.Thread(target=load,daemon=True).start()
                self.parts=[Artifact(self,'clock'),Artifact(self,'journal')]
            except Exception:
                traceback.print_exc()
                host.spawn('notify-send','Arcane widgets','Could not initialize widgets. See panel.log.')
                self.opts['visible']=False
                return
        for part in self.parts:part.visible(on)

    def toggle(self,action):
        if action=='toggle' and store.OFF.exists():
            host.spawn('notify-send','Arcane widgets','Re-enable with frieren --widgets-on')
            return False
        if action=='toggle':
            self.opts['visible']=not self.opts['visible']
            self.save()
            if not self.empty:
                status='Enabled on empty workspaces' if self.opts['visible'] else 'Hidden'
                host.spawn('notify-send','Arcane widgets',status)
        elif action=='on':
            self.opts['visible']=True;self.save()
        self.sync(self.empty)
        return False

    def close(self):
        for part in self.parts:
            part.visible(False)
            if part.editor and not part.editor.flush():
                store.atomic(store.STATE/f'unsaved-{time.time_ns()}.md',part.editor.text())
        if self.pending:self.save()
