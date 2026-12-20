"""Let Frieren's original manager snapshot regular files during legacy restore."""
import os
from pathlib import Path
import subprocess as sp
import sys

home = Path.home()
cfg = home/'.config'
root = cfg/'desktop-profiles'
sys.path.insert(0,str(cfg/'frieren-desktop/scripts'))
import manage

def links():
    for row in (root/'links').read_text().splitlines():
        name, target = row.split()
        if name in manage.files:
            yield cfg/name, root/'current'/target

def reconnect():
    for path,target in links():
        if path.is_symlink():
            continue
        tmp=path.with_name('.'+path.name+'.profile')
        tmp.symlink_to(target)
        tmp.replace(path)

def main():
    if sys.argv[1]=='--refresh':
        manage.BOOK='bindsym --release $mod+Shift+d exec --no-startup-id ~/.config/desktop-profiles/current/menu'
    # Only detach known profile links. Keep the upstream backup checks intact.
    if sys.argv[1]=='--restore' and manage.active.exists():
        try:
            for path,target in links():
                if path.is_symlink() and path.readlink()==target:
                    manage.atomic(path,target.read_bytes())
            manage.main()
        finally:
            if manage.active.exists():
                reconnect()
    elif sys.argv[1]=='--activate' and not manage.active.exists():
        # The old restore operation reinstalls the pre-Frieren i3 and Kitty files.
        # Recover the user's shared configuration after the upstream activation.
        backups=sorted(manage.state.glob('before-restore-*'),reverse=True)
        saved=next((b for b in backups if (b/'i3/config').is_file() and
                    'desktop-profiles/current/i3.conf' in (b/'i3/config').read_text()),None)
        manage.main()
        if saved and manage.active.exists():
            for name in ('i3/config','kitty/kitty.conf'):
                manage.atomic(cfg/name,(saved/name).read_bytes())
            reconnect()
            manage.reload()
    else:
        manage.main()

if __name__=='__main__':
    try:
        main()
    except (OSError,RuntimeError,sp.SubprocessError,manage.psutil.Error) as err:
        sys.exit(str(err))
