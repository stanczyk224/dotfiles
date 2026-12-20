"""Portable snapshots. Never extract untrusted tar paths into HOME."""
import hashlib, os, re, json, stat, sys, tempfile, shutil, tarfile
from datetime import datetime
from pathlib import Path
from core import STATE, HOME, LIB, run, sp, lock, menu

root=STATE/'snapshots'
names='stockflow dashboard rice study stanczyk dev network focus music hackerman morning sable restore'.split()
modules=('backup.sh common.sh panel.sh clock.py db.py layout.py launch.py core.py hub.py panels.py '
         'audio.py cinema.py focus.py morning.py sable.py restore.py README.md approved.json tests.py').split()
configs=('i3/config kitty/kitty.conf kitty/current-theme.conf starship.toml rofi/config.rasi '
         'rofi/rofidmenu.rasi rofi/rofikeyhint.rasi rofi/powermenu.rasi rofi/power-profiles.rasi '
         'dunst/dunstrc polybar/config.ini fastfetch/config.jsonc btop/btop.conf cava/config '
         'nvim/init.lua nvim/lazy-lock.json nvim/ftplugin/java.lua nvim/lua/config/lazy.lua '
         'nvim/lua/config/options.lua dev-workspace/settings.conf dev-workspace/focus.json '
         'dev-workspace/rofi/menu.rasi dev-workspace/rofi/center.rasi dev-workspace/btop/btop.conf '
         'dev-workspace/cava/config dev-workspace/quotes.txt').split()
configs+=['nvim/lua/plugins/'+n+'.lua' for n in 'completion database debug editor git java lsp productivity statusline telescope theme treesitter which-key'.split()]
allowed={'.zshrc',*('.local/bin/'+n for n in names),*('.local/lib/dev-workspace/'+n for n in modules),
         *('.config/'+n for n in configs)}
sensitive=re.compile(r"""(?ix)
  (?:password|passwd|passphrase|pwd|token|secret|authorization|cookie|api[._-]?key|access[._-]?key|credential|email|ssid)
  ["']?\s*(?::|=|\s+)\s*["']?[^\s"']{3,}
  |BEGIN\s+.*PRIVATE\s+KEY|\bBearer\s+\S+|(?:ghp_|github_pat_|sk-|AKIA|xox[baprs]-)[\w-]{10,}
  |[\w.+-]+@[\w.-]+\.\w+|://[^/\s]+@|\.ssh/|/home/[^/\s]+/|\b(?:\d{1,3}\.){3}\d{1,3}\b
  |[a-z0-9+=]{48,}
""")
def digest(data):
    return hashlib.sha256(data).hexdigest()

def portable(rel):
    path=HOME/rel
    if path.resolve()!=path or not path.is_file() or path.stat().st_nlink!=1 or path.stat().st_size>1500000:
        return None
    try:
        text=path.read_text()
    except (OSError,UnicodeError):
        return None
    if '\x00' in text or ('@@TN_HOME@@' in text and not rel.startswith('.local/')):
        return None
    text=text.replace(str(HOME)+'/', '@@TN_HOME@@/')
    # Source contains the scanner patterns themselves. Only reviewed code is included.
    if rel.endswith('/approved.json'):
        values=json.loads(text)
        if not all(k in allowed and re.fullmatch('[0-9a-f]{64}',v) for k,v in values.items()):
            return None
    elif rel.startswith('.local/'):
        trusted=LIB/'approved.json'
        if not trusted.is_file() or json.loads(trusted.read_text()).get(rel)!=digest(text.encode()):
            return None
    elif sensitive.search(text):
        return None
    return text.encode()

def backup():
    d=root/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    d.mkdir(parents=True)
    hashes={}
    for rel in sorted(allowed):
        data=portable(rel)
        if data is None:
            if (HOME/rel).exists():
                print('Пропуск по фильтру:',rel)
            continue
        path=d/'files'/rel
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(data)
        hashes[rel]=digest(data)
    packages=run('pacman','-Q',timeout=15)
    if not packages:
        sys.exit('Не удалось получить список пакетов.')
    pkg=(packages+'\n').encode()
    (d/'packages.txt').write_bytes(pkg)
    hashes['packages.txt']=digest(pkg)
    (d/'sha256.json').write_text(json.dumps(hashes,indent=2))
    print('Снимок',d.name,len(hashes)-1,'файлов')
    return d

def checked(d):
    if d.resolve()!=d or d.parent!=root:
        sys.exit('Недопустимый путь.')
    hashes=json.loads((d/'sha256.json').read_text())
    if not set(hashes)<=(allowed|{'packages.txt'}) or 'packages.txt' not in hashes:
        sys.exit('Неизвестные пути в снимке.')
    files={}
    for rel,h in hashes.items():
        p=d/rel if rel=='packages.txt' else d/'files'/rel
        if p.resolve()!=p or not p.is_file() or p.stat().st_size>2000000:
            sys.exit('Недопустимый файл.')
        data=p.read_bytes()
        if digest(data)!=h:
            sys.exit('Ошибка SHA-256: '+rel)
        if rel!='packages.txt':
            files[rel]=data if rel.startswith('.local/') else data.replace(b'@@TN_HOME@@/',os.fsencode(HOME)+b'/')
    return files

def protected(path):
    return path.resolve()!=path or any((p/'.git/HEAD').exists() or (p/'.git').is_file()
        for p in path.parents if p==HOME or HOME in p.parents)

def apply(d,preview):
    files=checked(d)
    changes={}
    for rel,data in files.items():
        path=HOME/rel
        if protected(path):
            print('Защищённый путь:',rel)
            continue
        if not path.exists() or path.read_bytes()!=data:
            print('~' if path.exists() else '+',rel)
            changes[rel]=data
    if not changes:
        print('Нет изменений.')
        return
    if preview:
        return
    for rel,data in changes.items():
        if rel.startswith('.local/') and rel.endswith('.py'):
            compile(data,rel,'exec')
        elif rel.startswith('.local/bin/') or rel.endswith('.sh'):
            if sp.run(['bash','-n'],input=data,stderr=sp.DEVNULL).returncode:
                sys.exit('Синтаксическая ошибка: '+rel)
    if '.config/i3/config' in changes:
        with tempfile.NamedTemporaryFile(dir=STATE) as f:
            f.write(changes['.config/i3/config'])
            f.flush()
            if sp.call(['i3','-C','-c',f.name],stdout=sp.DEVNULL,stderr=sp.DEVNULL):
                sys.exit('Ошибка конфигурации i3.')
    if input('Восстановить доверенный снимок? Введите ДА: ')!='ДА':
        return
    previous=checked(backup())
    for rel in changes:
        p=HOME/rel
        if p.exists() and previous.get(rel)!=p.read_bytes():
            sys.exit('Отмена: текущий файл не защищён копией: '+rel)
    for rel,data in changes.items():
        path=HOME/rel
        if protected(path):
            sys.exit('Путь изменился.')
        path.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
            f.write(data)
            mode=0o700 if rel.startswith('.local/bin/') or rel.endswith('/panel.sh') else 0o600
            os.fchmod(f.fileno(),mode)
        os.replace(f.name,path)
    print('Готово. Лишние файлы не удалялись.')

def main(args):
    guard=lock('snapshot')
    root.mkdir(exist_ok=True)
    ids=sorted([p.name for p in root.iterdir() if re.fullmatch(r'\d{8}-\d{6}-\d{6}',p.name)
                and (p/'sha256.json').is_file() and not p.is_symlink()],reverse=True)
    action=args[0] if args else '--list'
    if action=='--menu':
        selected=ids[menu('Снимок',ids)]
        from core import terminal
        terminal('restoreapply',[HOME/'.local/bin/restore','--apply',selected],hold=True)
    elif action=='--backup':
        checked(backup())
    elif action=='--list':
        for n in ids:
            print(n,len(checked(root/n)),'файлов ✓')
        if not ids:
            print('Нет снимков.')
    elif action=='--export':
        d=backup()
        files=checked(d)
        archive=STATE/(d.name+'.tar.gz')
        with tarfile.open(archive,'x:gz') as tar:
            for rel in ['sha256.json','packages.txt',*('files/'+k for k in files)]:
                info=tar.gettarinfo(str(d/rel),arcname=d.name+'/'+rel)
                info.uid=info.gid=0
                info.uname=info.gname=''
                with (d/rel).open('rb') as f:
                    tar.addfile(info,f)
        print(archive,digest(archive.read_bytes()))
    elif action in ('--preview','--apply'):
        if not ids:
            sys.exit('Сначала restore --backup.')
        if len(args)>1:
            n=args[1]
        elif len(ids)==1:
            n=ids[0]
        else:
            for item in ids:
                print(item)
            n=input('ID снимка [последний]: ').strip() or ids[0]
        if n not in ids:
            sys.exit('Нет такого снимка.')
        apply(root/n,action=='--preview')
    else:
        sys.exit('restore --backup | --list | --preview [ID] | --apply [ID] | --export')
