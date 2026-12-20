import sys, os, time, importlib, subprocess as sp
from core import STATE, LIB, lock, notify, run
os.umask(0o077)
cmd,*args=sys.argv[1:]
try:
    if cmd=='stanczyk' and args==['--check']:
        import shutil,importlib.util
        for tool in 'i3-msg kitty rofi zathura dunstctl notify-send mpv playerctl cava ascii-earth ping ip ss curl git lazygit lazydocker nvim btop ffmpeg codex docker psql thunar'.split():
            print('✓' if shutil.which(tool) else '!',tool)
        print('✓' if importlib.util.find_spec('psutil') else '!', 'python-psutil')
        for tool in 'cmatrix cbonsai posting'.split():
            print('✓' if shutil.which(tool) else '·',tool,'(опция)')
    elif cmd in ('stanczyk','dev'):
        import hub
        guard=lock(cmd)
        if cmd=='dev':
            hub.dev()
        elif args==['--books']:
            hub.books()
        else:
            hub.center()
    elif cmd in ('music','hackerman','network'):
        guard=lock('layout')
        if cmd=='hackerman':
            import cinema
            if cinema.select(args):
                sys.exit()
        elif cmd=='music' and args:
            import audio
            audio.control(args[0])
            sys.exit()
        if not run('i3-msg','-t','get_version'):
            sys.exit('Нет связи с i3 IPC.')
        sys.exit(sp.call([sys.executable,'-EsB',LIB/'layout.py',cmd,str(os.path.expanduser('~'))]))
    elif cmd in ('focus','morning','sable','restore'):
        importlib.import_module(cmd).main(args)
    elif cmd=='panel':
        import panels
        panels.main(args[0])
    else:
        sys.exit(2)
except KeyboardInterrupt:
    pass
except SystemExit as e:
    if isinstance(e.code,str) and not sys.stderr.isatty():
        notify(e.code[:120])
    raise
except Exception as e:
    with (STATE/'errors.log').open('a') as f:
        print(time.strftime('%F %T'),cmd if cmd.isalpha() else '-',type(e).__name__,file=f)
    if not sys.stderr.isatty():
        notify('Ошибка запуска. Проверьте зависимости.')
    sys.exit('Ошибка: '+type(e).__name__+'. Проверьте зависимости и доступ.')
