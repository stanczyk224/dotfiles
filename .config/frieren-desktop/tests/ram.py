"""Isolated renderer, measuring the same widget sizes before and after changes."""
from pathlib import Path
import sys,datetime as dt,time,psutil,gc
from types import SimpleNamespace
from unittest.mock import Mock
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'assets'),str(root/'app')]
from widgets import Artifact,backdrop
import cairo,celestial,journal
proc=psutil.Process()
def report(label):
    gc.collect()
    mem=proc.memory_full_info()
    print(f'{label:8}  RSS {mem.rss/2**20:.2f}  private {mem.uss/2**20:.2f} MiB',flush=True)
def main():
    opts=journal.DEFAULTS.copy()
    manager=SimpleNamespace(alpha=False,wall=None,panel=SimpleNamespace(monitor=SimpleNamespace(width=1920)))
    parts=[]
    for kind in ['clock','journal']:
        o=Artifact.__new__(Artifact)
        o.manager=manager;o.rect=opts[kind];o.opts=opts;o.kind=kind;o.frame_key=None
        o.on=True;o.timer=0;o.editor=None;o.win=Mock();o.drag=None
        parts.append(o)
    report('base')
    manager.wall=backdrop(1920,1080)
    report('wall')
    for part in parts:
        w,h=part.rect[2:]
        target=cairo.ImageSurface(cairo.FORMAT_ARGB32,w,h)
        part.paint_frame(SimpleNamespace(get_allocated_width=lambda:w,get_allocated_height=lambda:h),cairo.Context(target))
        del target
    out=cairo.ImageSurface(cairo.FORMAT_ARGB32,365,397)
    for second in range(5):
        celestial.dial(cairo.Context(out),365,397,dt.datetime(2026,12,20,6,1,second).astimezone(),.3,opts)
    del out
    report('visible')
    for part in parts:part.visible(False)
    report('hidden')
if __name__=='__main__':main()
