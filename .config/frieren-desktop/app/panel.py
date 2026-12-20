#!/usr/bin/python
import sys,os,signal,ctypes,fcntl,threading,time,datetime,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'assets'))
import gi
gi.require_version('Gtk','3.0')
gi.require_version('GdkX11','3.0')
from gi.repository import Gtk,Gdk,GLib,GLibUnix,GdkX11
from atelier import *
from pages import book,calendar_page
import system as sysio
from soundscape import audio
from system import CONFIG,ROOT,NAMES
from time import monotonic as now

from reliquary import Reliquary
def ease(x):return x*x*(3-2*x)
def clamp(x):return max(0,min(1,x))
def positions(width,n):
    gap=min(46,(width-1220)/n)
    mid=(795+width-422)/2
    return [mid+(i-(n-1)/2)*gap for i in range(n)]
def hits(x,width,ids,p):
    if 17<x<78:return 'book'
    if 88<=x<=486+304*p:return 'sword'
    for center,j in zip(positions(width,len(ids)),ids):
        if abs(x-center)<=min(22,(width-1220)/len(ids)/2):return j
    for i in range(6):
        if abs(x-(width-394+i*44))<22:return NAMES[i]
    if width-156<x<width-10:return 'clock'
def render(c,width,ids,active,busy,hot,p,stats,phase,t,fx,tm):
    border(c,width,H)
    left,_,right,_=c.clip_extents()
    if left<78:
        c.save();c.translate(47,26)
        if hot=='book':light(c,0,0,29)
        cover(c);c.restore()
    if left<793 and right>88:sword(c,p,stats,t,fx)
    if right>794:
        for center,j in zip(positions(width,len(ids)),ids):
            if left-27<center<right+27:
                factor=min(1,(width-1220)/(len(ids)*43))
                c.save();c.translate(center,H/2);c.scale(factor,factor);c.translate(-center,-H/2)
                seal(c,center,j-1,active==j,j in busy,hot==j,phase if active==j else 0)
                c.restore()
    if right>width-423:
        for i in range(6):
            x=width-394+i*44
            if not left-30<x<right+30:continue
            c.save();c.translate(x,26)
            if hot==NAMES[i] and fx:c.translate(0,-2)
            crystal(c,i,hot==NAMES[i]);c.restore()
    if right>width-156:clock(c,width-85,tm,(t*.027 if fx else 0))

def window():
    w=Gtk.Window(type=Gtk.WindowType.POPUP)
    w.set_name('arcane');w.set_decorated(False)
    w.add_events(Gdk.EventMask.BUTTON_PRESS_MASK|Gdk.EventMask.POINTER_MOTION_MASK|Gdk.EventMask.ENTER_NOTIFY_MASK|Gdk.EventMask.LEAVE_NOTIFY_MASK)
    return w

class Grimoire:
    def __init__(self,panel):
        self.panel=panel;self.term='';self.index=0
        self.all=[];self.items=self.all
        self.w=window();w=self.w
        w.set_title('Frieren Grimoire')
        w.set_name('grimoire')
        self.chrome=ctypes.CDLL(str(ROOT/'app/tray.so'))
        self.chrome.grimoire_no_shadow.argtypes=[ctypes.c_void_p]
        self.chrome.grimoire_no_shadow.restype=None
        w.set_app_paintable(True)
        screen=w.get_screen()
        if screen.is_composited() and screen.get_rgba_visual() is not None:
            w.set_visual(screen.get_rgba_visual())
        w.set_accept_focus(True);w.set_can_focus(True)
        w.add_events(Gdk.EventMask.KEY_PRESS_MASK|Gdk.EventMask.KEY_RELEASE_MASK)
        area=panel.monitor
        w.set_size_request(720,420);w.move(area.x+(area.width-720)//2,area.y+(area.height-420)//2)
        w.connect('key-press-event',self.key);w.connect('button-press-event',self.click)
        w.connect('draw',self.draw);w.connect('grab-broken-event',lambda *_:self.close())
        self.start=now();self.closing=False;self.choice=None;self.timer=0
        # Establish the bounding shape before mapping to avoid a rectangular flash.
        self.last_shape=None
        w.realize()
        self.chrome.grimoire_no_shadow(hash(w))
        self.prepare(.08 if self.panel.motion else 1)
        w.show_all()
        self.chrome.grimoire_no_shadow(hash(w))
        self.seat=w.get_display().get_default_seat()
        result=self.seat.grab(w.get_window(),Gdk.SeatCapabilities.KEYBOARD|Gdk.SeatCapabilities.POINTER,False,None,None,None,None)
        if result!=Gdk.GrabStatus.SUCCESS:
            w.destroy();raise RuntimeError('Unable to acquire launcher input')
        w.grab_focus()
        if not panel.preview:
            panel.book_id.write_text(str(GdkX11.X11Window.get_xid(w.get_window())))
        audio.play('book-open')
        self.all=sysio.directory();self.items=self.all
        self.start=now()
        self.animate()
    def animate(self):
        if self.panel.motion:
            if not self.timer:self.timer=GLib.timeout_add(self.panel.interval,self.frame)
        elif self.closing:self.finish()
        else:self.prepare(1)
    def frame(self):
        if not self.w:return False
        elapsed=now()-self.start
        if elapsed>=.21:
            self.timer=0
            if self.closing:self.finish()
            else:self.prepare(1)
            return False
        progress=ease(clamp(elapsed/.21))
        self.prepare(max(.08,1-progress if self.closing else progress))
        return True
    def prepare(self,progress):
        # The same alpha mask bounds both X11 and the artwork, including the spine.
        self.surface=cairo.ImageSurface(cairo.FORMAT_ARGB32,720,420)
        book(cairo.Context(self.surface),progress,self.items,self.index,self.term,self.panel.fx)
        if self.last_shape!=progress:
            region=Gdk.cairo_region_create_from_surface(self.surface)
            self.w.shape_combine_region(region)
            if progress==1:
                # Reassert the actual X window mask after the GTK map/allocation cycle.
                self.w.get_window().shape_combine_region(region,0,0)
                self.chrome.grimoire_no_shadow(hash(self.w))
            self.last_shape=progress
        self.w.queue_draw()
    def draw(self,w,c):
        c.set_operator(cairo.OPERATOR_SOURCE)
        c.set_source_surface(self.surface,0,0)
        c.paint()
        return True
    def close(self,cast=False):
        if self.closing:return
        audio.play('book-close')
        self.choice=self.items[self.index] if cast and self.items else None
        # Reverse the current progress if the shortcut is tapped mid-transition.
        t=now();elapsed=min(.21,t-self.start)
        self.closing=True;self.start=t-(.21-elapsed);self.animate()
    def finish(self):
        self.seat.ungrab();self.w.destroy();self.w=None;self.panel.book=None
        if not self.panel.preview:self.panel.book_id.unlink(missing_ok=True)
        self.panel.book_lock.close()
        if self.choice:
            audio.play('click')
            sysio.execute(self.choice)
    def click(self,w,e):
        if e.button!=1 or not (0<=e.x<720 and 0<=e.y<420):self.close()
        elif 382<=e.x<=670 and 69<=e.y<348:
            idx=self.index//9*9+int((e.y-69)//31)
            if idx<len(self.items):self.index=idx;self.close(True)
        return True
    def key(self,w,e):
        k=Gdk.keyval_name(e.keyval)
        if self.closing:return True
        mods=getattr(e,'state',0)
        chord=(mods & (Gdk.ModifierType.MOD4_MASK|Gdk.ModifierType.SUPER_MASK)
               and mods & Gdk.ModifierType.SHIFT_MASK
               and ((k or '').lower()=='d' or getattr(e,'hardware_keycode',0)==40))
        if chord:self.panel.toggle_book()
        elif k=='Escape':self.close()
        elif k in ('Return','KP_Enter'):self.close(True)
        elif k in ('Up','Down','Page_Up','Page_Down','Tab'):
            self.index=(self.index+dict(Up=-1,Down=1,Page_Up=-9,Page_Down=9,Tab=1)[k])%max(1,len(self.items))
        else:
            u=Gdk.keyval_to_unicode(e.keyval)
            if k=='BackSpace':self.term=self.term[:-1]
            elif u and chr(u).isprintable():self.term+=chr(u)
            self.index=0
            self.items=[i for i in self.all if self.term.casefold() in i[0].casefold()]
        if self.w and not self.closing:self.prepare(self.last_shape)
        return True

class Panel:
    def __init__(self,preview=False):
        self.book_id=Path.home()/'.local/state/frieren-desktop/grimoire.xid'
        if not preview:self.book_id.unlink(missing_ok=True)
        self.preview=preview;self.motion=not CONFIG['reduced_motion']
        self.fx=CONFIG['effects'] and self.motion and not CONFIG['low_power']
        self.interval=34 if CONFIG['low_power'] else 16
        self.monitor=Gdk.Display.get_default().get_primary_monitor()
        self.monitor=(self.monitor or Gdk.Display.get_default().get_monitor(0)).get_geometry()
        self.scale=min(1,self.monitor.width/1920)
        self.height=round(H*self.scale)
        self.hot=None;self.p=0;self.anim=False;self.stats=sysio.stats()
        self.busy=set();self.active=0;self.changed=0;self.full=False
        self.ids=list(range(1,14));self.book=None;self.fly=None;self.inside=False
        self.card=None;self.close_id=0;self.y=self.monitor.y+(84 if preview else 0)
        self.w=window() if preview else Gtk.Window()
        w=self.w;w.set_name('arcane');w.set_title('Arcane Observatory')
        w.set_decorated(False);w.set_accept_focus(False);w.set_resizable(False)
        if not preview:
            w.set_type_hint(Gdk.WindowTypeHint.DOCK);w.set_skip_taskbar_hint(True)
        w.move(self.monitor.x,self.y);w.set_size_request(self.monitor.width,self.height)
        box=Gtk.Box();w.add(box)
        a=self.a=Gtk.DrawingArea();box.pack_start(a,True,True,0)
        self.tray=Reliquary(self.scale)
        tray=self.tray.slots
        box.pack_end(self.tray.frame,False,False,0)
        a.add_events(Gdk.EventMask.BUTTON_PRESS_MASK|Gdk.EventMask.POINTER_MOTION_MASK|Gdk.EventMask.ENTER_NOTIFY_MASK|Gdk.EventMask.LEAVE_NOTIFY_MASK)
        a.connect('draw',self.draw);a.connect('motion-notify-event',self.move)
        a.connect('button-press-event',self.click);a.connect('leave-notify-event',lambda *_:self.hover(None))
        w.connect('destroy',lambda *_:Gtk.main_quit())
        w.realize()
        if not preview:
            self.lib=ctypes.CDLL(str(ROOT/'app/tray.so'))
            dock=self.lib.install_dock;dock.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_int]
            if not dock(hash(w),hash(tray),self.height):
                print('Existing XEmbed owner, leaving it in place',flush=True)
        w.show_all()
        self.widgets=None
        if not preview:
            try:
                from widgets import Widgets
                self.widgets=Widgets(self)
            except Exception:
                import traceback
                traceback.print_exc()
        sysio.listen(self.sync,None if preview else self.toggle_book,
                     self.widgets.toggle if self.widgets else None)
        GLib.timeout_add_seconds(1,self.second)
        self.awaiting_ipc=not preview and bool(os.getenv('FRIEREN_READY'))
    def sync(self,active,busy,full):
        if self.awaiting_ipc and self.w.get_realized():
            Path(os.environ['FRIEREN_READY']).touch()
            self.awaiting_ipc=False
        if active!=self.active:
            if active and self.active:audio.play('space'+str((active-1)%5))
            self.changed=now()
        self.active=active;self.busy=busy;self.full=full
        if self.widgets:self.widgets.sync(active!=0 and active not in busy and not full)
        extra=sorted(n for n in busy if n>13 and n!=active)
        if active>13:extra.insert(0,active)
        self.ids=list(range(1,14))+extra[:8]
        if self.preview:
            if full:self.w.hide()
            elif not self.w.get_visible():self.w.show_all()
        if full:
            self.hide_card()
            if self.book:self.book.close()
        else:self.animate();self.a.queue_draw()
    def second(self):
        if not self.full and self.w.get_mapped():
            self.stats=sysio.stats()
            if self.p>0:self.a.queue_draw_area(int(85*self.scale),0,math.ceil(708*self.scale),self.height)
            self.a.queue_draw_area(int((self.width()-160)*self.scale),0,math.ceil(160*self.scale),self.height)
        return True
    def width(self):return self.a.get_allocated_width()/self.scale
    def draw(self,w,c):
        c.scale(self.scale,self.scale)
        phase=clamp((now()-self.changed)/.45) if self.motion else 1
        render(c,self.width(),self.ids,self.active,self.busy,self.hot,ease(self.p),self.stats,
               ease(phase),now(),self.fx,time.strftime('%H:%M'))
        return True
    def animate(self):
        if self.anim:return
        self.anim=True;self.last=now()
        GLib.timeout_add(self.interval,self.frame)
    def frame(self):
        goal=int(self.hot=='sword')
        t=now();step=(t-self.last)/.32;self.last=t
        self.p=clamp(self.p+(step if goal else -step)) if self.motion else goal
        self.anim=not self.full and self.motion and (self.p!=goal or t-self.changed<.47 or (goal and self.fx))
        if not self.full:
            if t-self.changed<.51:self.a.queue_draw()
            else:self.a.queue_draw_area(int(85*self.scale),0,math.ceil(708*self.scale),self.height)
        return self.anim
    def move(self,w,e):self.hover(hits(e.x/self.scale,self.width(),self.ids,ease(self.p)))
    def hover(self,target):
        if target==self.hot:return
        old=self.hot
        self.hot=target
        if 'sword' in (old,target):
            if self.motion and not self.full:
                if target=='sword' and self.p<1:audio.play('draw')
                elif old=='sword' and self.p>0:audio.play('sheath')
            self.animate()
        elif target is not None:audio.play('hover')
        if target in NAMES:self.open_card(target)
        elif self.fly:self.defer()
        self.a.queue_draw()
    def click(self,w,e):
        if e.button==3 and self.preview:Gtk.main_quit();return
        target=hits(e.x/self.scale,self.width(),self.ids,ease(self.p))
        if target in NAMES:audio.play('crystal'+str(NAMES.index(target)))
        elif target is not None:audio.play('click')
        if isinstance(target,int):sysio.workspace(target)
        elif target=='sword':sysio.spawn('kitty','--session=none','-e','btop')
        elif target=='book':self.toggle_book()
        elif target=='clock':
            if self.card=='clock':self.hide_card()
            else:self.open_card(target)
        elif target in NAMES and self.card!=target:self.open_card(target)
    def toggle_book(self):
        if self.book:
            self.book.close()
        else:
            self.hide_card()
            self.book_lock=open(self.book_id.with_suffix('.lock'),'a')
            try:
                fcntl.flock(self.book_lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                self.book=Grimoire(self)
            except BlockingIOError:
                self.book_lock.close()
            except Exception:
                self.book_lock.close()
                raise
        return False
    def defer(self):
        if not self.close_id:self.close_id=GLib.timeout_add(260,self.check_leave)
    def check_leave(self):
        self.close_id=0
        if not self.inside and self.hot!=self.card:self.hide_card()
        return False
    def hide_card(self):
        if self.fly:
            self.fly.destroy()
            audio.play('menu-close')
        self.fly=None;self.card=None;self.inside=False
    def open_card(self,target):
        if self.card==target:return
        self.hide_card();self.card=target;self.value='…';self.actions=[]
        self.fly=f=window();self.row=-1
        self.month=datetime.date.today().replace(day=1)
        if target=='clock':
            x=self.width()-85;h=306
        else:
            x=self.width()-394+44*NAMES.index(target);h=244 if target in ('Media','Audio') else 204
            GLib.timeout_add(90,self.request,f)
        self.cx=int(self.monitor.x+min(self.width()*self.scale-334,x*self.scale-167))
        self.cy=self.y+self.height
        f.set_size_request(334,h);f.move(self.cx,self.cy)
        f.connect('motion-notify-event',self.card_motion)
        f.connect('draw',self.draw_card);f.connect('button-press-event',self.action)
        f.connect('enter-notify-event',lambda *_:setattr(self,'inside',True))
        f.connect('leave-notify-event',self.card_leave)
        f.show_all()
        audio.play('menu-open')
        if self.motion:
            begin=now()
            def slide():
                if self.fly!=f:return False
                p=clamp((now()-begin)/.16);f.move(self.cx,self.cy+round(9*(1-ease(p))))
                return p<1
            GLib.timeout_add(self.interval,slide)
    def request(self,f):
        if self.fly!=f:return False
        idx=NAMES.index(self.card)
        def ready(data):
            if self.fly==f:
                self.value,self.actions=data;f.queue_draw()
        def run():GLib.idle_add(ready,sysio.controls(idx))
        threading.Thread(target=run,daemon=True).start()
        return False
    def card_motion(self,w,e):
        i=int((e.y-66)//32)
        if i!=self.row:
            self.row=i;w.queue_draw()
    def card_leave(self,*args):
        self.inside=False;self.defer()
    def draw_card(self,w,c):
        if self.card=='clock':calendar_page(c,self.month.year,self.month.month);return True
        popup_frame(c,334,244 if self.card in ('Media','Audio') else 204)
        c.save();c.translate(36,36);crystal(c,NAMES.index(self.card),True);c.restore()
        text(c,70,32,self.card,17,G,0,font='DejaVu Serif')
        c.save();c.rectangle(69,36,245,24);c.clip()
        text(c,70,54,(self.value or 'Unavailable')[:36],12,M,0)
        c.restore()
        line(c,[(32,62),(300,62)],G,.8)
        diamond(c,167,62,5,B,G,.65)
        for i,(label,cmd) in enumerate(self.actions):
            y=82+i*32
            if i==self.row:
                poly(c,[(25,y),(38,y-13),(296,y-13),(309,y),(296,y+13),(38,y+13)],B,G)
            line(c,[(29,y+14),(305,y+14)],D,.7)
            diamond(c,42,y,4,M if sysio.binary(cmd[0]) else D)
            text(c,64,y+5,label,14,S,0)
        return True
    def action(self,w,e):
        if e.button != 1:
            self.hide_card()
            return

        if self.card == 'clock':
            if e.y < 54:
                month = self.month.month - 1 + (-1 if e.x < 167 else 1)
                self.month = self.month.replace(
                    year=self.month.year + month // 12,
                    month=month % 12 + 1
                )
                w.queue_draw()
            return

        i = int((e.y - 66) // 32)

        if 0 <= i < len(self.actions):
            audio.play('click')
            cmd = self.actions[i][1]

            def launch():
                if sysio.binary(cmd[0]):
                    sysio.spawn(*cmd)
                else:
                    sysio.spawn('notify-send', 'Unavailable', cmd[0])
                return False

            if cmd==sysio.SOUND_CMD or self.card == 'Power' or cmd[0] in (
                'pavucontrol',
                'nm-connection-editor',
                'blueman-manager'
            ):
                self.hide_card()
                GLib.timeout_add(300, launch)
            else:
                launch()
                GLib.timeout_add(320, self.request, w)
def main():
    preview='--preview' in sys.argv
    if not Gtk.init_check([])[0]:sys.exit('Cannot open X display')
    state=Path.home()/'.local/state/frieren-desktop'
    state.mkdir(parents=True,exist_ok=True)
    if not preview:
        lock=open(state/'dock.lock','a')
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return
        (state/'panel.pid').write_text(str(os.getpid()))
    css=Gtk.CssProvider();css.load_from_path(str(ROOT/'style/panel.css'))
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    if not preview:audio.start()
    panel=Panel(preview)
    if not preview:
        session=os.getenv('XDG_SESSION_ID') or sysio.query('i3','--get-socketpath')
        marker=Path(GLib.get_user_runtime_dir())/'frieren-login-session'
        try:
            if session and (not marker.exists() or marker.read_text()!=session):
                marker.write_text(session)
                GLib.timeout_add(500,audio.play,'login')
        except OSError:pass
    GLibUnix.signal_add(GLib.PRIORITY_DEFAULT,signal.SIGTERM,lambda:Gtk.main_quit() or False)
    comp=None
    try:
        if (not preview and CONFIG['window_fades'] and panel.motion and panel.fx
                and not Gdk.Screen.get_default().is_composited() and sysio.binary('picom')):
            comp=sysio.sp.Popen(['picom','--config',str(ROOT/'style/fades.conf')])
        Gtk.main()
    finally:
        if not preview:audio.stop()
        if panel.widgets:panel.widgets.close()
        if comp and comp.poll() is None:comp.terminate()
        if not preview:(state/'panel.pid').unlink(missing_ok=True)
if __name__=='__main__':main()
