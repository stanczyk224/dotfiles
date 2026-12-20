"""Isolated validation. No live display, bus calls, session changes or real signals."""
import os, subprocess as sp, tempfile, shutil, runpy
from unittest.mock import patch
from pathlib import Path
root=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
    home=Path(tmp)
    cfg=home/'.config'
    base=cfg/'desktop-profiles'
    shutil.copytree(root,base,symlinks=True)
    (base/'current').unlink()
    (base/'current').symlink_to('frieren')
    for app,filename in [('i3','config'),('kitty','kitty.conf'),('kitty','current-theme.conf'),('frieren-desktop/style','kitty.conf')]:
        (cfg/app).mkdir(parents=True,exist_ok=True)
        shutil.copy2(root.parent/app/filename,cfg/app/filename)
    (home/'.local/state/frieren-video').mkdir(parents=True)
    (home/'.local/state/frieren-desktop').mkdir()
    os.environ.update(HOME=tmp,XDG_RUNTIME_DIR=tmp)
    mod=runpy.run_path(str(base/'switch'))
    main=mod['main']
    g=main.__globals__
    real_run=g['run']
    events=[]
    active=set()
    def run(*args,**opts):
        events.append(args)
        if args[0]=='i3':
            name=os.readlink(base/'current')
            log=real_run('i3','-V',*args[1:])
            assert str(base/name/'i3.conf') in log, log[-600:]
        if args[:2]==('i3-msg','reload'):
            return '[{"success":true}]'
    def start(pidfile,prog,*args):
        active.add(prog)
    def stop(pidfile,prog):
        active.discard(prog)
    g.update(run=run,start=start,stop=stop,reload_clients=lambda:None)
    def check(name):
        assert os.readlink(base/'current')==name
        assert active=={g['edge'] if name=='dark' else g['panel']}
        assert ('dunstctl','reload',base/name/'dunstrc') in events
        kitty=real_run('kitty','+runpy','from kitty.config import load_config; import os; c=load_config(os.path.expanduser("~/.config/kitty/kitty.conf")); print(c.background,c.background_image)')
        print(name,kitty)
        if name=='dark':
            assert 'Color(0, 0, 0)' in kitty and 'wall.jpg' not in kitty
        else:
            assert 'Color(11, 23, 45)' in kitty and 'wall.jpg' in kitty
    for op,name in [('login','frieren'),('dark','dark'),('dark','dark'),('login','dark'),('desktop-toggle','frieren'),('frieren','frieren'),('desktop-toggle','dark'),('frieren','frieren')]:
        events.clear()
        main(op)
        check(name)
    def fail(*args,**kwargs):
        if args[0]=='dunstctl' and args[-1]==base/'dark/dunstrc':
            raise RuntimeError('simulated failure')
        return run(*args,**kwargs)
    g.update(run=fail)
    try: main('dark')
    except RuntimeError as error: assert str(error)=='simulated failure'
    else: raise AssertionError('expected failure')
    check('frieren')
    print('Switch, repeat, login, toggle and rollback passed')

    # Exercise the real snapshot and restore code against a disposable configuration.
    import sys
    from unittest.mock import Mock
    original=root.parent.parent/'.local/state/frieren-desktop/active'
    backup=home/'.local/state/frieren-desktop/before-test'
    shutil.copytree(Path(original.read_text()),backup,ignore=shutil.ignore_patterns('new'))
    (backup.parent/'active').write_text(str(backup))
    shutil.copytree(root.parent/'frieren-desktop/scripts',cfg/'frieren-desktop/scripts')
    shutil.copytree(root.parent/'frieren-desktop/style',cfg/'frieren-desktop/style',dirs_exist_ok=True)
    (cfg/'frieren-desktop/app').mkdir()
    (cfg/'frieren-desktop/app/tray.so').touch()
    legacy=runpy.run_path(str(base/'legacy.py'))
    manage=legacy['manage']
    for path,target in legacy['links']():
        path.parent.mkdir(parents=True,exist_ok=True)
        path.symlink_to(target)
    shared=(cfg/'i3/config').read_bytes()
    with patch.multiple(manage,live=Mock(),bars=Mock(return_value=[]),start=Mock(),startbar=Mock(),stop_panel=Mock(),reload=Mock()):
        for op in ['--restore','--activate']:
            with patch.object(sys,'argv',['frieren',op]):
                legacy['main']()
        assert (cfg/'i3/config').read_bytes()==shared
        assert all(path.readlink()==target for path,target in legacy['links']())
    print('Legacy restore and reactivation passed')
