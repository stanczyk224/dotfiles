import os, json, socket, sys, time, shutil
from pathlib import Path
from core import HOME,STATE,BLUE,MINT,RESET,clean,run,sp

music=HOME/'Music'
sock=STATE/'music.sock'
def request(cmd):
    try:
        with socket.socket(socket.AF_UNIX) as s:
            s.settimeout(.6)
            s.connect(str(sock))
            s.sendall((json.dumps({'command':cmd})+'\n').encode())
            for line in s.makefile():
                obj=json.loads(line)
                if 'error' in obj:
                    return obj.get('data',obj['error'])
    except (OSError,ValueError):
        return None

def control(action):
    controls={'next':['playlist-next','force'],'prev':['playlist-prev','force'],'pause':['cycle','pause'],
              'play':['set_property','pause',False],'status':['get_property','media-title']}
    if action not in controls:
        sys.exit('music [play|pause|prev|next|status]')
    result=request(controls[action])
    if result is None:
        sys.exit('Станция не запущена.')
    print(clean(result))

def library():
    return sorted(p for p in music.rglob('*') if p.suffix.lower() in ('.mp3','.flac','.m4a','.ogg','.opus','.wav','.aac')
                  and p.is_file() and not p.is_symlink() and '\n' not in str(p))

def cover(p,w,h):
    place=f'{max(1,w-2)}x{max(1,h-3)}@0x2'
    cmd=['kitten','icat','--place',place]
    images=[p.with_suffix('.jpg')]+[p.parent/n for n in ('cover.jpg','cover.png','folder.jpg','front.jpg')]
    image=next((x for x in images if x.is_file() and not x.is_symlink()),None)
    if image:
        return sp.call(cmd+[image],stderr=sp.DEVNULL)==0
    if shutil.which('ffmpeg'):
        try:
            picture=sp.check_output(['ffmpeg','-nostdin','-v','error','-protocol_whitelist','file,pipe',
                            '-i',p,'-map','0:v:0','-frames:v','1','-vf','scale=360:-1',
                            '-f','image2pipe','-vcodec','png','pipe:1'],timeout=3,stderr=sp.DEVNULL)
            if picture:
                return sp.run(cmd+['--stdin=yes'],input=picture,stderr=sp.DEVNULL).returncode==0
        except sp.SubprocessError:
            pass
    return False

def panel(role):
    if role=='player':
        import signal
        def interrupt(*_):
            raise KeyboardInterrupt
        for sig in (signal.SIGHUP,signal.SIGTERM):
            signal.signal(sig,interrupt)
        songs=library()
        if not songs:
            input('Добавьте треки в ~/Music. Enter для выхода.')
            return
        cmd=['mpv','--no-config','--load-scripts=no','--no-video','--no-ytdl','--no-resume-playback',
             '--no-save-position-on-quit','--loop-playlist=inf','--input-ipc-server='+str(sock)]
        for script in ('/usr/lib/mpv/scripts/mpris.so','/usr/share/mpv/scripts/mpris.so'):
            if Path(script).is_file():
                cmd+=['--script='+script]
                break
        print(BLUE+'SPACE  пауза     < >  треки     ← →  перемотка     q  выход'+RESET,flush=True)
        import tempfile
        with tempfile.TemporaryDirectory(dir=STATE) as tmp:
            playlist=Path(tmp)/'local.m3u'
            playlist.write_text('\n'.join(map(str,songs))+'\n')
            with sp.Popen(cmd+['--playlist='+str(playlist)]) as player:
                try:
                    player.wait()
                finally:
                    if player.poll() is None:
                        player.terminate()
        return
    previous=None
    while True:
        path=request(['get_property','path'])
        title=request(['get_property','media-title'])
        if not title:
            title=run('playerctl','metadata','--format','{{artist}} — {{title}}') or 'Ожидание трека…'
        w,h=shutil.get_terminal_size()
        key=(path,title,w,h)
        if previous!=key:
            previous=key
            print('\033[2J\033[H'+BLUE+clean(title)[:max(5,w-2)]+RESET,flush=True)
            p=Path(path or '.')
            if p.is_file() and p.resolve().is_relative_to(music.resolve()):
                if role=='art':
                    if not cover(p,w,h):
                        print(MINT+'♫   '+clean(p.parent.name)+RESET)
                else:
                    for ext in ('.lrc','.txt'):
                        f=p.with_suffix(ext)
                        if f.is_file() and not f.is_symlink() and f.stat().st_size<200000:
                            print(clean(f.read_text(errors='replace')))
                            break
                    else:
                        print('Нет локального .lrc или .txt')
        time.sleep(2)
