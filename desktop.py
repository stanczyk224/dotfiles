"""Copy only explicitly approved desktop paths. Never invoke a desktop command."""
from pathlib import Path
import argparse, json, os, re, shutil, stat, subprocess, tempfile

os.umask(0o077)
repo = Path.cwd()
home = Path.home().resolve()
state = Path('.local/state/frieren-desktop')
original = state/'before-dotfiles-polybar'
fallback = 'i3/config i3/scripts/blur-lock kitty/kitty.conf dunst/dunstrc gtk-3.0/settings.ini gtk-3.0/gtk.css rofi/rofidmenu.rasi rofi/powermenu.rasi dev-workspace/rofi/center.rasi dev-workspace/rofi/menu.rasi'.split()
links = ['.config/fontconfig/conf.d/10-sub-pixel-rgb.conf',
         '.config/gtk-4.0/gtk-dark.css', '.config/gtk-4.0/gtk.css']
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('action', choices=['backup','install'])
parser.add_argument('--dry-run', action='store_true')
args = parser.parse_args()
install = args.action == 'install'
if home == repo or os.geteuid() == 0:
    raise SystemExit('Use a separate checkout and run as a regular user.')
source, target = (repo, home) if install else (home, repo)
changes = {}

def check(base, rel):
    rel = Path(rel)
    if rel.is_absolute() or '..' in rel.parts or not rel.parts:
        raise ValueError(rel)
    p = base
    for part in rel.parts[:-1]:
        p /= part
        if p.is_symlink() or (p.exists() and not p.is_dir()):
            raise ValueError(p)
    return base/rel

def read(base, rel):
    p = check(base, rel)
    if p.is_symlink() or not p.is_file():
        raise ValueError(p)
    return p.read_bytes()

def plan(rel, data, mode=0o600):
    p = check(target, rel)
    if p.is_symlink():
        if isinstance(data,str) and os.readlink(p) == data:
            return
    elif p.exists():
        if not p.is_file():
            raise ValueError(p)
        current = stat.S_IMODE(p.stat().st_mode)
        same_mode = current == mode if install else (current & 0o100) == (mode & 0o100)
        if p.read_bytes() == data and same_mode:
            return
    changes[p] = (data,mode)

def copy(src, dst):
    data = read(source, src)
    if b'\0' not in data:
        if not install and str(src).endswith(".kitty-session"):
            for line in data.splitlines():
                if line and not re.fullmatch(rb"""(?:new_tab(?: [~\w-]+)?|layout \w+|enabled_layouts [\w,]+|set_layout_state [0-9A-Za-z_{}\[\]",. :]+|cd /[\w/.-]+|launch 'kitty-unserialize-data=\{"id": \d+\}'|focus(?:_tab \d+)?)""",line):
                    raise ValueError("Review changed Kitty session before backup")
        old, new = b'/home/stanczyk', os.fsencode(home)
        if not install:
            old,new = new,old
        data = data.replace(old,new)
        if not install and re.search(rb"""(?im)-----BEGIN [^\n]*PRIVATE KEY-----|(?:gh[pousr]_|github_pat_|sk-)[\w-]{20,}|://[^/\s]+:[^/\s]+@|^\s*(?:export\s+)?[\w.-]*(?:password|token|secret|api_key)\s*=\s*["']?[a-z0-9_+-]{6,}(?![\w\[])""",data.replace(b"your_api_key_here",b"")):
            raise ValueError(f'Review possible credential in {src}')
    plan(dst,data,0o700 if (source/src).stat().st_mode & 0o111 else 0o600)

profiles = Path('.config/desktop-profiles')
mapped = {}
for row in read(repo,profiles/'links').decode().splitlines():
    src, dst = row.split()
    if Path(dst).name != dst or dst in ('.','..'):
        raise ValueError(row)
    mapped['.config/'+src] = profiles/'frieren'/dst

def endpoints(name):
    other = mapped.get(name,name)
    return (name,other) if install else (other,name)

for name in read(repo,'files.txt').decode().splitlines():
    copy(*endpoints(name))
for name in read(repo,'art.txt').decode().splitlines():
    art = Path('private-art')/name
    if install and not check(repo,art).exists():
        print('Missing optional artwork:',name)
        continue
    if install:
        plan(name,read(repo,art))
    else:
        plan(art,read(home,name))
for name in links:
    src,dst = endpoints(name)
    p = check(source,src)
    link = os.readlink(p)
    if not link.startswith(('/usr/share/themes/','/usr/share/fontconfig/')) or '..' in Path(link).parts:
        raise ValueError(p)
    plan(dst,link)

prefs = state/'widgets.json'
saved = 'profiles/widgets.json'
if install:
    plan(prefs,read(repo,saved))
else:
    obj = json.loads(read(home,prefs))
    keys = 'clock journal clock_locked journal_locked visible opacity font motion twelve accent gold base'.split()
    plan(saved,(json.dumps({k:obj[k] for k in keys if k in obj},indent=2)+'\n').encode())
    active = Path(read(home,state/'active').decode().strip())
    if active.parent != home/state:
        raise ValueError('Unexpected Frieren rollback path')
    original = active.relative_to(home)
for name in fallback:
    stored = Path('profiles/polybar')/name
    if install:
        copy(stored,original/name)
    else:
        copy(original/name,stored)
if install:
    copy("profiles/tokyo-night.conf",".config/kitty/tokyo-night.conf")
    # Build in isolation before changing any files in the home directory.
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for part in ['app/tray.c','scripts/build']:
            f = root/part
            f.parent.mkdir()
            f.write_bytes(read(repo,Path('.config/frieren-desktop')/part))
        subprocess.run(['sh','scripts/build'],cwd=root,check=True)
        plan('.config/frieren-desktop/app/tray.so',(root/'app/tray.so').read_bytes(),0o700)
        flags = subprocess.check_output(['pkg-config','--cflags','--libs','cairo-xlib'],text=True).split()
        (root/'edge.c').write_bytes(read(repo,profiles/'dark/edge.c'))
        subprocess.run(['cc','-O2','edge.c','-o','edge',*flags],cwd=root,check=True)
        plan(profiles/'dark/edge',(root/'edge').read_bytes(),0o700)
        (root/'scripts/forge-sounds').write_bytes(read(repo,'.config/frieren-desktop/scripts/forge-sounds'))
        subprocess.run(['python','-I','scripts/forge-sounds'],cwd=root,check=True)
        for wav in (root/'assets/sounds').glob('*.wav'):
            plan('.config/frieren-desktop/assets/sounds/'+wav.name,wav.read_bytes())
    aliases = {'dev-workspace-rofi-center.rasi': 'menu.rasi', 'dev-workspace-rofi-menu.rasi': 'menu.rasi', 'gtk4-gtk-dark.css': 'gtk.css', 'gtk4-gtk.css': 'gtk.css', 'rofi-config.rasi': 'launcher.rasi', 'rofi-power-profiles.rasi': 'menu.rasi', 'rofi-powermenu.rasi': 'menu.rasi', 'rofi-rofidmenu.rasi': 'launcher.rasi', 'rofi-rofikeyhint.rasi': 'menu.rasi'}
    for name,dest in aliases.items():
        plan(profiles/'dark'/name,dest)
    selected = check(home,profiles/'current')
    if not selected.is_symlink() or os.readlink(selected) not in ('dark','frieren'):
        plan(profiles/'current','frieren')
    for name,path in mapped.items():
        plan(name,str(home/profiles/'current'/path.name))
    plan(state/'active',os.fsencode(home/original))

for p in changes:
    print(p.relative_to(target))
print(len(changes),'changes')
if args.dry_run or not changes:
    raise SystemExit
if install:
    root = check(home,'.local/state/dotfiles-backups/check').parent
    root.mkdir(parents=True,exist_ok=True)
    backup = Path(tempfile.mkdtemp(dir=root))
    print('Backup:',backup)
    for p in changes:
        if p.is_symlink() or p.exists():
            dest = backup/p.relative_to(home)
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(p,dest,follow_symlinks=False)
for p,(data,mode) in changes.items():
    p.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=p.parent) as tmp:
        f = Path(tmp)/'file'
        if isinstance(data,str):
            f.symlink_to(data)
        else:
            f.write_bytes(data)
            f.chmod(mode)
        f.replace(p)
