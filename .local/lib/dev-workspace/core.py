import fcntl, json, os, re, shutil, subprocess as sp, sys, time
from pathlib import Path

HOME = Path.home()
LIB = Path(__file__).parent
BIN = HOME/'.local/bin'
CFG = HOME/'.config/dev-workspace'
STATE = HOME/'.local/state/dev-workspace'
STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
BLUE, MINT, PURPLE, RESET = ('\033[38;2;'+v+'m' for v in ('122;162;247','115;218;202','187;154;247','192;202;245'))
def clean(s):
    return re.sub(r'[^\t\n -~\u00a0-\uffff]', '', str(s))

def run(*cmd, timeout=3, **kw):
    try:
        return sp.check_output(cmd, stderr=sp.DEVNULL, timeout=timeout, text=True, **kw).strip()
    except (OSError, sp.SubprocessError, UnicodeError):
        return ''

def lock(name):
    f = (STATE/(name+'.lock')).open('a')
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit('Уже запущено.')
    return f

def write(p, text):
    tmp = p.with_name('.'+p.name+str(os.getpid()))
    with tmp.open('x') as f:
        f.write(text)
    tmp.replace(p)

def notify(msg):
    run('notify-send','Stanczyk OS',msg)

def menu(title, options):
    if not options:
        sys.exit('Список пуст.')
    result = sp.run(['rofi','-no-config','-theme',CFG/'rofi/center.rasi','-dmenu','-no-custom',
                     '-i','-format','i','-p',title],input='\n'.join(clean(x).replace('\n',' ') for x in options),
                    text=True,stdout=sp.PIPE)
    if result.returncode or not result.stdout.strip().isdigit():
        sys.exit(0)
    return int(result.stdout)

def spawn(cmd,cwd=HOME):
    if not shutil.which(cmd[0]):
        sys.exit('Не найдено: '+str(cmd[0]))
    sp.Popen(cmd,cwd=cwd,start_new_session=True,stdin=sp.DEVNULL,stdout=sp.DEVNULL,stderr=sp.DEVNULL)

def terminal(tag,cmd,cwd=HOME,hold=False):
    tree=run('i3-msg','-t','get_tree')
    if not tree:
        sys.exit('Нет связи с i3 IPC.')
    key='tn-'+tag
    def find(n):
        if (n.get('window_properties') or {}).get('class')==key:
            return n['id']
        for c in n.get('nodes',[])+n.get('floating_nodes',[]):
            if hit:=find(c):
                return hit
    if hit:=find(json.loads(tree)):
        run('i3-msg',f'[con_id={hit}] focus')
        return
    if not shutil.which(cmd[0]):
        sys.exit('Не найдено: '+str(cmd[0]))
    spawn(['kitty','--class',key,'--directory',cwd,'-o','background=#1a1b26','-o','foreground=#c0caf5',
           *(['--hold'] if hold else []),*cmd],cwd)
    for _ in range(20):
        time.sleep(.1)
        if find(json.loads(run('i3-msg','-t','get_tree') or '{}')):
            break
