"""XEmbed slots stay in one viewport. Only whole columns are paged."""
import gi
gi.require_version('Gtk','3.0')
from gi.repository import Gtk,Gdk,GLib
from atelier import tray_frame

PAD=23
GAP=8
def geometry(count,slot,limit):
    slot=max(24,slot)
    step=slot+GAP
    capacity=max(1,(limit-2*PAD+GAP)//step)
    visible=min(max(1,count),capacity)
    return 2*PAD+visible*step-GAP,step,max(0,count-visible)

class Reliquary:
    def __init__(self,scale):
        self.limit=round(234*scale)
        self.first=self.last=0
        self.step=32
        self.pending=False
        self.frame=Gtk.Overlay()
        self.art=Gtk.DrawingArea()
        self.frame.add(self.art)
        self.art.set_size_request(2*PAD+24,-1)
        self.art.add_events(Gdk.EventMask.BUTTON_PRESS_MASK|Gdk.EventMask.SCROLL_MASK)
        self.art.connect('draw',self.draw)
        self.art.connect('button-press-event',self.press)
        self.art.connect('scroll-event',self.scroll)
        view=self.view=Gtk.ScrolledWindow()
        view.set_policy(Gtk.PolicyType.EXTERNAL,Gtk.PolicyType.NEVER)
        view.set_shadow_type(Gtk.ShadowType.NONE)
        view.set_margin_start(PAD);view.set_margin_end(PAD)
        view.set_margin_top(11);view.set_margin_bottom(11)
        self.frame.add_overlay(view)
        self.slots=Gtk.Box(spacing=GAP,homogeneous=True)
        port=Gtk.Viewport()
        port.set_shadow_type(Gtk.ShadowType.NONE)
        port.add(self.slots);view.add(port)
        self.slots.connect('size-allocate',self.schedule)
        self.slots.connect('remove',self.schedule)
        view.get_hadjustment().connect('changed',self.align)
    def draw(self,w,c):
        tray_frame(c,w.get_allocated_width(),w.get_allocated_height(),self.last>0)
        return True
    def schedule(self,*_):
        if not self.pending:
            self.pending=True
            GLib.idle_add(self.resize)
    def resize(self):
        self.pending=False
        children=[s for s in self.slots.get_children() if s.get_visible()]
        slot=max([24]+[s.get_preferred_width()[0] for s in children])
        width,self.step,self.last=geometry(len(children),slot,self.limit)
        self.first=min(self.first,self.last)
        if self.art.get_size_request()[0]!=width:self.art.set_size_request(width,-1)
        self.art.queue_draw()
        self.align()
        return False
    def align(self,*_):
        self.view.get_hadjustment().set_value(self.first*self.step)
    def advance(self,n):
        self.first=max(0,min(self.last,self.first+n))
        self.align()
        return True
    def press(self,w,e):
        if e.button==1 and self.last:return self.advance(-1 if e.x<PAD else 1)
        return False
    def scroll(self,w,e):
        return self.advance(-1 if e.direction in (Gdk.ScrollDirection.UP,Gdk.ScrollDirection.LEFT) else 1)
