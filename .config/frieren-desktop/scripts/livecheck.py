"""Opt-in X11 integration check for an unlocked, idle i3 desktop."""
import ctypes as ct
import subprocess as sp
import time
from pathlib import Path
import json

def chord():
    # Send only the configured Super+Shift+D chord. Never type search strings
    # or press Return into a session that might be changing focus.
    x=ct.CDLL('libX11.so.6')
    xt=ct.CDLL('libXtst.so.6')
    D=ct.c_void_p
    x.XOpenDisplay.argtypes=[ct.c_char_p];x.XOpenDisplay.restype=D
    x.XKeysymToKeycode.argtypes=[D,ct.c_ulong];x.XKeysymToKeycode.restype=ct.c_ubyte
    x.XSync.argtypes=[D,ct.c_int];x.XCloseDisplay.argtypes=[D]
    x.XQueryKeymap.argtypes=[D,ct.c_char_p]
    xt.XTestFakeKeyEvent.argtypes=[D,ct.c_uint,ct.c_int,ct.c_ulong]
    display=x.XOpenDisplay(None)
    if not display:raise RuntimeError('X display unavailable')
    pressed=[]
    try:
        keys=[x.XKeysymToKeycode(display,k) for k in (0xffeb,0xffe1,ord('d'))]
        if not all(keys):raise RuntimeError('Required key missing from X keyboard map')
        buf=ct.create_string_buffer(32)
        x.XQueryKeymap(display,buf)
        if any(buf.raw):raise RuntimeError('Keys are held down. Release them and retry.')
        for key in keys:
            if not xt.XTestFakeKeyEvent(display,key,1,0):raise RuntimeError('XTest unavailable')
            pressed.append(key)
    finally:
        for key in reversed(pressed):xt.XTestFakeKeyEvent(display,key,0,0)
        x.XSync(display,0);x.XCloseDisplay(display)

def capture(xid,name,out):
    title=sp.check_output(['xprop','-id',str(xid),'_NET_WM_NAME','WM_NAME'],text=True)
    if name not in title:raise RuntimeError('Capture skipped, unexpected X window title')
    sp.run(['scrot','-w',str(xid),str(out)],check=True,timeout=5)

def check(state,binding,dock):
    config=json.loads(sp.check_output(['i3-msg','-r','-t','get_config'],text=True))
    if binding not in config['config'].splitlines():
        raise RuntimeError('Shortcut not loaded in i3, skipping key simulation')
    book=state/'grimoire.xid'
    if book.exists():raise RuntimeError('Close the book before running the check')
    target=state/time.strftime('live-%Y%m%d-%H%M%S')
    target.mkdir(mode=0o700)
    print('Live captures:',target,flush=True)
    time.sleep(.6)
    capture(dock,'Arcane Observatory',target/'panel.png')
    chord()
    for _ in range(50):
        time.sleep(.05)
        if book.exists():break
    else:raise RuntimeError('Shortcut did not open the Grimoire')
    time.sleep(.35)
    xid=int(book.read_text())
    capture(xid,'Frieren Grimoire',target/'grimoire.png')
    props=sp.check_output(['xprop','-id',str(xid),'_GTK_FRAME_EXTENTS','_COMPTON_SHADOW'],text=True)
    native=ct.CDLL(str(Path(__file__).resolve().parents[1]/'app/tray.so'))
    native.grimoire_shape.argtypes=[ct.c_ulong]
    count=native.grimoire_shape(xid)
    report=props+f'X11 bounding rectangles: {count}\n'
    print(report,flush=True)
    (target/'window-shape.txt').write_text(report)
    valid=('_GTK_FRAME_EXTENTS(CARDINAL) = 0, 0, 0, 0' in props and
           '_COMPTON_SHADOW(CARDINAL) = 0' in props and count>1)
    if book.exists() and book.read_text()==str(xid):chord()
    for _ in range(30):
        time.sleep(.05)
        if not book.exists():
            if not valid:raise RuntimeError('X11 window outline or shadow properties failed verification')
            print('Super+Shift+D opened and closed the Grimoire.')
            return
    raise RuntimeError('Second shortcut did not close the Grimoire')
