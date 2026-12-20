"""Local desktop adapters. No shell evaluation of user input or IPC names."""
import os, json, socket, struct, time, shutil, subprocess as sp, threading, re
from pathlib import Path
import psutil
from soundscape import audio
from gi.repository import GLib,Gio
HOME=Path.home()
ROOT=Path(__file__).resolve().parents[1]
CONFIG=json.loads((ROOT/'settings.json').read_text())
COMMANDS='stanczyk dev stockflow dashboard network focus study music hackerman morning sable rice restore'.split()
def binary(name):
    p=HOME/'.local/bin'/name
    return str(p) if p.is_file() and os.access(p,os.X_OK) else shutil.which(name)
def spawn(*argv):
    try:sp.Popen(argv,start_new_session=True,cwd=HOME,stdin=sp.DEVNULL)
    except OSError as exc:
        audio.play('error')
        if argv[0]!='notify-send':spawn('notify-send','Arcane desktop',str(exc))
def query(*args):
    try:return sp.check_output(args,stderr=sp.DEVNULL,text=True,timeout=2,env=dict(os.environ,LC_ALL='C')).strip()
    except (OSError,sp.SubprocessError):return ''
def stats():
    return (psutil.cpu_percent(),psutil.virtual_memory().percent,psutil.disk_usage(CONFIG['disk']).percent)
def directory():
    items=[]
    for name in COMMANDS:
        exe=binary(name)
        if not exe:continue
        args=[exe]+{'focus':['25'],'restore':['--menu']}.get(name,[])
        if name in ('sable','focus','morning'):
            args=['kitty','--session=none']+(['--hold'] if name=='morning' else [])+['-e']+args
        items.append((name,'Incantation',args))
    video=binary('frieren-video')
    if video:
        for action in ('next','previous','start','stop','pause','resume','toggle','status'):
            items.append(('Live Wallpaper · '+action.title(),'Incantation',[video,action,'--notify']))
    items.append(('Arcane Sound Settings','Incantation',SOUND_CMD))
    apps=[(a.get_display_name(),'Application',a) for a in Gio.AppInfo.get_all() if a.should_show()]
    return items+sorted(apps,key=lambda a:a[0].casefold())
SOUND_CMD=['i3-msg','-q','-t','send_tick','frieren-sound-settings']

def sound_event(name):
    if name=='settings':
        audio.show()
    elif name=='toggle':
        value=not audio.options['enabled']
        audio.change('enabled',value)
        if value:audio.play('success')
        spawn('notify-send','-a','Frieren','✧ Arcane sounds','Enabled' if value else 'Muted')
    elif name=='wind':
        audio.play('start')
    elif name in ('logout','water','bell','error'):
        audio.play(name)
    return False

def execute(item):
    if isinstance(item[2],list):spawn(*item[2])
    else:
        try:
            ctx=Gio.AppLaunchContext()
            if 'QT_QPA_PLATFORMTHEME' not in os.environ and Path('/usr/lib/qt6/plugins/platformthemes/libqgtk3.so').exists():
                ctx.setenv('QT_QPA_PLATFORMTHEME','gtk3')
            item[2].launch([],ctx)
        except GLib.Error as e:
            audio.play('error')
            spawn('notify-send','-a','Frieren',item[0],e.message)

# Native i3 IPC. Keep event traffic on a separate connection from requests.
def exact(sock,n):
    b=bytearray()
    while len(b)<n:
        chunk=sock.recv(n-len(b))
        if not chunk:raise EOFError()
        b.extend(chunk)
    return bytes(b)
def receive(sock):
    magic,n,kind=struct.unpack('=6sII',exact(sock,14))
    if magic!=b'i3-ipc' or n>64000000:raise ValueError('Bad i3 message')
    return kind,json.loads(exact(sock,n))
def send(sock,kind,body=''):
    payload=body.encode()
    sock.sendall(struct.pack('=6sII',b'i3-ipc',len(payload),kind)+payload)
def connect(path):
    s=socket.socket(socket.AF_UNIX);s.settimeout(3);s.connect(path);return s
def request(path,kind,body=''):
    with connect(path) as s:
        send(s,kind,body);return receive(s)[1]
def workspace_state(tree,spaces):
    busy=set();full=set()
    def walk(n,num=None):
        if n['type']=='workspace':num=n['num']
        if n.get('window') and num:busy.add(num)
        if n.get('fullscreen_mode') and n['type'] in ('con','floating_con'):full.add(num)
        for node in n.get('nodes',[])+n.get('floating_nodes',[]):walk(node,num)
    walk(tree)
    focused=next((w['num'] for w in spaces if w['focused']),0)
    return focused,busy,focused in full
def is_book_tick(kind,event):
    return kind==0x80000007 and not event.get('first') and event.get('payload')=='frieren-grimoire'

WIDGET_TICKS={'frieren-widgets-'+action:action for action in ('toggle','off','on')}

def listen(callback,toggle=None,widgets=None):
    def loop():
        while True:
            try:
                path=os.getenv('I3SOCK') or query('i3','--get-socketpath')
                with connect(path) as s:
                    send(s,2,'["workspace","window","shutdown","tick"]');receive(s);s.settimeout(None)
                    while True:
                        state=workspace_state(request(path,4),request(path,1))
                        GLib.idle_add(callback,*state)
                        while True:
                            kind,event=receive(s)
                            if kind==0x80000007:
                                payload=event.get('payload','')
                                if toggle and not event.get('first') and payload.startswith('frieren-sound-'):
                                    GLib.idle_add(sound_event,payload[14:])
                                if toggle and is_book_tick(kind,event):GLib.idle_add(toggle)
                                action=WIDGET_TICKS.get(event.get('payload'))
                                if widgets and action and not event.get('first'):GLib.idle_add(widgets,action)
                                continue
                            if kind==0x80000006:
                                if toggle and event.get('change')=='exit':GLib.idle_add(sound_event,'logout')
                                raise EOFError()
                            if kind!=0x80000003 or event.get('change') in ('new','close','move','fullscreen_mode'):break
            except (OSError,EOFError,ValueError,KeyError,StopIteration):
                time.sleep(3)
    threading.Thread(target=loop,daemon=True).start()
def workspace(n):
    # i3 resolves numbered workspaces even when the existing name has an icon.
    match=re.search(r'^set \$ws'+str(n)+r' "([^"]+)"', (HOME/'.config/i3/config').read_text(),re.M)
    name=match.group(1) if match else str(n)
    spawn('i3-msg','workspace --no-auto-back-and-forth number '+json.dumps(name,ensure_ascii=False))

NAMES=['Network','Bluetooth','Audio','Notifications','Media','Power']
def controls(i):
    if i==0:
        state=query('nmcli','-t','-f','STATE','general')
        wifi=query('nmcli','radio','wifi')
        return state,[('Wi-Fi '+('off' if wifi=='enabled' else 'on'),['nmcli','radio','wifi','off' if wifi=='enabled' else 'on']),('Connections',['nm-connection-editor'])]
    if i==1:
        state=query('bluetoothctl','show')
        on='Powered: yes' in state
        return ('Powered on' if on else 'Off' if 'Powered: no' in state else 'No controller'),[('Turn off' if on else 'Turn on',['bluetoothctl','power','off' if on else 'on']),('Devices',['blueman-manager'])]
    if i==2:
        sink='@DEFAULT_AUDIO_SINK@'
        return query('wpctl','get-volume',sink),[('− 5%',['wpctl','set-volume',sink,'5%-']),('+ 5%',['wpctl','set-volume','-l','1',sink,'5%+']),('Mute / unmute',['wpctl','set-mute',sink,'toggle']),('Mixer',['pavucontrol']),('✧ Sound settings',SOUND_CMD)]
    if i==3:
        paused=query('dunstctl','is-paused')
        return {'true':'Paused','false':'Receiving'}.get(paused,''),[('Resume' if paused=='true' else 'Pause',['dunstctl','set-paused','toggle']),('Last message',['dunstctl','history-pop']),('Dismiss all',['dunstctl','close-all'])]
    if i==4:
        state=query('playerctl','status')
        title=query('playerctl','metadata','--format','{{artist}} · {{title}}') if state else ''
        video=binary('frieren-video')
        wallpaper=[('ᚠ Live / static',[video,'toggle']),('✧ Next scene',[video,'next'])] if video else []
        return (state+'  '+title if state else 'No player'),[(n,['playerctl',a]) for n,a in [('Previous','previous'),('Play / pause','play-pause'),('Next','next')]]+wallpaper
    return 'Session',[('Lock',[str(HOME/'.config/i3/scripts/blur-lock')]),('Power menu',[str(HOME/'.config/i3/scripts/powermenu')])]
