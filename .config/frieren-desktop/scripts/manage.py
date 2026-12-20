#!/usr/bin/python
"""Opt-in profile manager. Originals are always snapshotted before writing."""
from pathlib import Path
import sys,os,time,re,shutil,subprocess as sp,datetime,tempfile,fcntl,json,signal
import psutil
home=Path.home()
root=Path(__file__).resolve().parents[1]
state=home/'.local/state/frieren-desktop'
state.mkdir(parents=True,exist_ok=True)
active=state/'active'
panel=root/'app/panel.py'
i3='i3/config'
OLD_BOOK='bindsym $mod+Shift+d exec --no-startup-id ~/.local/bin/stanczyk'
BOOK='bindsym --release $mod+Shift+d exec --no-startup-id i3-msg -q -t send_tick frieren-grimoire'
WIDGET_KEY='bindsym --release $mod+u exec --no-startup-id i3-msg -q -t send_tick frieren-widgets-toggle'

def bind_widgets(cfg):
    if WIDGET_KEY in cfg.splitlines():return cfg
    if re.search(r'(?im)^\s*bindsym\s+(?:--\S+\s+)*(?:\$mod|Mod4)\+u\s',cfg):
        raise RuntimeError('Super+U already in use. No shortcut was replaced.')
    return cfg.rstrip('\n')+'\n'+WIDGET_KEY+'\n'

def bind_book(cfg):
    return '\n'.join(BOOK if line.strip()==OLD_BOOK else line for line in cfg.split('\n'))
files=[i3,'i3/scripts/blur-lock','kitty/kitty.conf','dunst/dunstrc','gtk-3.0/settings.ini',
       'gtk-3.0/gtk.css','rofi/rofidmenu.rasi','rofi/powermenu.rasi','dev-workspace/rofi/center.rasi','dev-workspace/rofi/menu.rasi']
def conf(name):return home/'.config'/name
def snapshot(tag):
    d=state/(tag+'-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    d.mkdir(mode=0o700)
    for name in files:
        src=conf(name)
        if not src.is_file() or src.is_symlink():raise RuntimeError('Expected regular file: '+str(src))
        (d/name).parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(src,d/name)
    return d
def atomic(path,content):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as t:
        t.write(content)
    if path.exists():shutil.copymode(path,t.name)
    os.replace(t.name,path)
def profile(name,s):
    if name==i3:
        colors={'focused':'#55CBEF','focused_inactive':'#206B8B','unfocused':'#17334E','urgent':'#D9BC82'}
        for role,h in colors.items():
            s=re.sub(r'^client\.'+role+r'\s+.*$',f'client.{role} {h} #0B172D #C7E8FA #D9BC82 {h}',s,flags=re.M)
        s,n=re.subn(r'^exec_always [^\n]*\bpolybar\b.*$','exec_always --no-startup-id ~/.local/bin/frieren --dock',s,flags=re.M)
        if n!=1:raise RuntimeError('Could not identify exactly one Polybar startup line')
        return bind_widgets(bind_book(s))
    if name=='i3/scripts/blur-lock':return (root/'scripts/lock').read_text()
    if name=='kitty/kitty.conf':return s+'\ninclude ~/.config/frieren-desktop/style/kitty.conf\n'
    if name=='dunst/dunstrc':
        for key,v in [('monitor','0'),('transparency','0'),('frame_color','"#D9BC82"'),('background','"#0B172D"'),('foreground','"#C7E8FA"'),('highlight','"#55CBEF"'),('corner_radius','0'),('frame_width','2'),('padding','12'),('horizontal_padding','14'),('separator_color','"#206B8B"'),('gap_size','5'),('text_icon_padding','8')]:
            s=re.sub(r'(?m)^\s*'+key+r'\s*=.*$', '    '+key+' = '+v,s)
        s=s.replace('[global]','[global]\n    highlight = "#55CBEF"',1) if 'highlight =' not in s else s
        return s.replace('[urgency_critical]\n    background = "#0B172D"','[urgency_critical]\n    background = "#522536"')
    if name.endswith('settings.ini'):return s.replace('gtk-theme-name=Arc-Darker','gtk-theme-name=Arc-Dark').replace('prefer-dark-theme=0','prefer-dark-theme=1')
    if name.endswith('gtk.css'):return s+'\n'+(root/'style/desktop.css').read_text()
    if name.startswith('dev-workspace/rofi/'):
        colors={'1a1b26':'0B172D','c0caf5':'C7E8FA','7aa2f7':'D9BC82',
                '24283b':'17334E','bb9af7':'D9BC82','7888b7':'94B4C9',
                '283457':'17334E','7dcfff':'55CBEF'}
        for old,new in colors.items():s=s.replace('#'+old,'#'+new)
        return re.sub(r'border-radius: \d+px','border-radius: 0px',s)
    if name.endswith('rasi'):
        if name.endswith('powermenu.rasi'):
            s=s.replace('120px','225px').replace('location:         east','location:         center')
        return s+'\n'+(root/'style/rofi.rasi').read_text()
    raise ValueError(name)
def validate(path):
    sp.run(['i3','-C','-c',path],check=True,timeout=8)
def stage(d):
    for name in files:
        p=d/'new'/name;p.parent.mkdir(exist_ok=True,parents=True)
        p.write_text(profile(name,(d/name).read_text()))
    validate(d/'new'/i3)
def apply(d):
    for name in files:atomic(conf(name),(d/name).read_bytes())
def ipc(*args):
    return json.loads(sp.check_output(['i3-msg',*args],text=True,timeout=5))
def reload():
    if not all(x['success'] for x in ipc('reload')):raise RuntimeError('i3 reload failed')
    if shutil.which('dunstctl'):sp.run(['dunstctl','reload'],timeout=5,check=False)
def live():
    ipc('-t','get_version')
    sp.run(['xrandr','--current'],stdout=sp.DEVNULL,timeout=5,check=True)
def stop_panel():
    try:
        proc=psutil.Process(int((state/'panel.pid').read_text()))
        if proc.uids().real==os.getuid() and str(panel) in proc.cmdline():
            proc.terminate();proc.wait(4)
    except (FileNotFoundError,psutil.NoSuchProcess):pass
def bars():
    for proc in psutil.process_iter(['name','cmdline','uids']):
        if proc.info['name']=='polybar' and proc.info['uids'].real==os.getuid() and 'main' in (proc.info['cmdline'] or []):
            yield proc
def startbar():
    if not list(bars()):sp.Popen(['polybar','-r','main'],start_new_session=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
def start():
    ready=state/'ready';ready.unlink(missing_ok=True)
    with open(state/'panel.log','a') as log:
        proc=sp.Popen([sys.executable,panel],start_new_session=True,stdout=log,stderr=log,
                      stdin=sp.DEVNULL,env=dict(os.environ,FRIEREN_READY=str(ready)))
    for _ in range(80):
        if ready.exists():
            time.sleep(.35)
            if proc.poll() is None:return
        if proc.poll() is not None:break
        time.sleep(.08)
    if proc.poll() is None:proc.terminate()
    raise RuntimeError('Panel did not start. See '+str(state/'panel.log'))
def activate():
    live()
    if active.exists():
        validate(conf(i3))
        stop_panel()
        try:start();reload()
        except BaseException:
            restore()
            raise
        return
    for cmd in ['polybar','i3lock','kitty','btop','dunstctl','rofi']:
        if not shutil.which(cmd):raise RuntimeError('Missing '+cmd)
    if not (root/'app/tray.so').exists():sp.run([root/'scripts/build'],check=True)
    d=snapshot('before');stage(d)
    print('Backup',d)
    atomic(active,str(d).encode())
    try:
        apply(d/'new')
        for proc in list(bars()):
            proc.terminate();proc.wait(4)
        start();reload()
    except BaseException:
        stop_panel();apply(d);active.unlink(missing_ok=True)
        startbar();reload();raise
def restore():
    if not active.exists():print('Original profile already selected');return
    d=Path(active.read_text())
    if d.parent!=state or not d.name.startswith('before-'):raise RuntimeError('Invalid backup')
    validate(d/i3)
    print('Saved current edits',snapshot('before-restore'))
    stop_panel();apply(d);active.unlink()
    try:live()
    except (OSError,sp.SubprocessError):print('Restored files offline. Restart i3 on your next login.');return
    startbar();reload()
def verify():
    live()
    tree=ipc('-t','get_tree')
    def walk(node):
        yield node
        for child in node.get('nodes',[])+node.get('floating_nodes',[]):
            yield from walk(child)
    window=next((n for n in walk(tree) if n.get('name')=='Arcane Observatory' and n.get('window')),None)
    if not window:raise RuntimeError('Arcane dock not found in i3')
    props=sp.check_output(['xprop','-id',str(window['window']),'_NET_WM_WINDOW_TYPE','_NET_WM_STRUT_PARTIAL'],text=True)
    print(props)
    if '_NET_WM_WINDOW_TYPE_DOCK' not in props or not re.search(r'STRUT_PARTIAL.*= 0, 0, [1-9]',props):
        raise RuntimeError('Missing X11 dock reservation')
    print('Dock geometry',window['rect'])
    print('Active workspace',next((x['name'] for x in ipc('-t','get_workspaces') if x['focused']),'unknown'))
    print('Panel RSS MiB',round(psutil.Process(int((state/'panel.pid').read_text())).memory_info().rss/2**20,1))
    print('Refresh mode')
    for line in sp.check_output(['xrandr','--current'],text=True).splitlines():
        if '*' in line:print(line)
    return window['window']
def main():
    op=sys.argv[1:] or ['--activate']
    if op in (['--preview'],['--dock']):
        if op==['--dock'] and not active.exists():return
        os.execv(sys.executable,[sys.executable,str(panel),*op])
    if op in (['--widgets-off'],['--widgets-on']):
        enabled=op==['--widgets-on']
        marker=state/'widgets.disabled'
        if enabled:
            marker.unlink(missing_ok=True)
        else:
            marker.touch(mode=0o600)
        if active.exists():
            try:ipc('-t','send_tick','frieren-widgets-'+('on' if enabled else 'off'))
            except (OSError,sp.SubprocessError):
                print('Saved. The panel will apply this at next startup.')
        return
    if op==['--verify']:return verify()
    if op==['--check']:
        sys.path.insert(0,str(root/'app'))
        import system
        print('Missing commands:',[x for x in system.COMMANDS if not system.binary(x)] or 'none')
        for tool in ['i3-msg','kitty','rofi','polybar','blueman-manager','wpctl','nmcli','playerctl','btop','dunstctl','picom']:
            print(tool,shutil.which(tool) or 'missing')
        return
    with open(state/'manage.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if op==['--refresh'] or op==['--refresh','--test-live']:
            if not active.exists():raise RuntimeError('Frieren is not active')
            activate()
            dock=verify()
            if '--test-live' in op:
                import livecheck
                livecheck.check(state,BOOK,dock)
        elif op==['--activate']:activate()
        elif op==['--restore']:restore()
        else:sys.exit('frieren [--preview | --restore | --check | --verify | --refresh [--test-live] | --widgets-off | --widgets-on]')
if __name__=='__main__':
    try:main()
    except (OSError,RuntimeError,sp.SubprocessError,psutil.Error) as err:sys.exit(str(err))
