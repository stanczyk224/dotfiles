"""Run with python test_video.py. All external effects are mocked."""
import fcntl
import os
from pathlib import Path
import runpy
import tempfile
from unittest.mock import patch, Mock

exe = Path(__file__).resolve().parents[1]/'.local/bin/frieren-video'
if not exe.exists():
    exe = Path.home()/'.local/bin/frieren-video'
with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, HOME=tmp, XDG_RUNTIME_DIR=tmp):
    v = runpy.run_path(str(exe))
    control, reason = v['control'], v['reason']
    v['STATE'].mkdir(parents=True)
    v['VIDEOS'].mkdir(parents=True)
    fallback = v['ROOT']/'frierenwallpaper.jpg'
    fallback.touch()
    for name in ('a.mp4','b.WebM','c.MKV','d.gif','ignore.txt'):
        (v['VIDEOS']/name).touch()
    assert len(v['videos']()) == 4
    with patch('subprocess.run', return_value=Mock(returncode=0)) as run, patch('subprocess.check_output', return_value='socket'):
        control('restore')
        assert run.call_args_list[0].args[0][-1] == str(fallback)
        assert not v['read']()['enabled']
        assert 'a.mp4' in control('next')
        assert 'd.gif' in control('previous')
        assert 'a.mp4' in control('next')
        run.reset_mock()
        control('restore')
        assert run.call_args_list[0].args[0][0]=='feh'
        assert 'restart' in run.call_args.args[0]
        v['RUN'].mkdir(exist_ok=True)
        marker = v['RUN']/'reload-capable'
        marker.touch()
        v['IPC'].touch()
        run.reset_mock()
        assert 'b.WebM' in control('next')
        assert 'a.mp4' in control('previous')
        assert run.call_count == 2
        assert all('--signal=USR1' in call.args[0] for call in run.call_args_list)
        control('pause')
        assert 'b.WebM' in control('next')
        assert 'a.mp4' in control('previous')
        marker.unlink()
        v['IPC'].unlink()
        assert reason(False)=='manual'
        with v['LOCK'].open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_SH)
            assert reason(False)=='locked'
        assert reason(False)=='manual'
        control('resume')
        assert reason(True)=='application' and reason(False)=='playing'
        control('stop')
        assert not v['read']()['enabled']
        control('toggle')
        (v['VIDEOS']/'a.mp4').unlink()
        try:
            control('restore')
        except RuntimeError as err:
            assert 'missing' in str(err)
        else:
            raise AssertionError()
        assert not v['read']()['enabled']
    window = dict(window=5,focused=True,name='Firefox',fullscreen_mode=1)
    tree = dict(type='workspace',floating_nodes=[window])
    assert v['occupied'](tree)
    window.update(focused=False)
    assert not v['occupied'](tree)
    window.update(focused=True,name='Frieren · Journal')
    assert not v['occupied'](tree)
    tree.update(nodes=[dict(window=6,name='kitty')])
    assert v['occupied'](tree)
    # Feed mpv's replacement sequence to the actual worker event loop.
    import json
    from unittest.mock import MagicMock
    from types import SimpleNamespace
    events, player, wake, sender = [MagicMock() for _ in range(4)]
    for sock in (events, player):
        sock.__enter__.return_value = sock
    player.recv.side_effect = [
        b'{"name":"video-params","data":{"w":1920}}\n',
        b'{"event":"end-file","reason":"stop"}\n{"event":"playback-restart"}\n']
    events.recv.return_value = b''
    def changes():
        for sock in (player, wake, player, events):
            if sock is wake:
                v['write'](v['STATE']/'settings.json',dict(file='second.mp4',manual=True))
            yield [(SimpleNamespace(fileobj=sock),1)]
    v['write'](v['STATE']/'settings.json',dict(file='first.mp4'))
    with (patch.dict(os.environ, NOTIFY_SOCKET='mock'),
          patch('socket.socket',side_effect=[events,player]),
          patch('socket.socketpair',return_value=(wake,sender)),
          patch('signal.set_wakeup_fd'), patch('signal.signal'),
          patch('selectors.DefaultSelector') as selector,
          patch('subprocess.check_output',side_effect=['socket','{}']),
          patch('subprocess.run'), patch('subprocess.Popen') as proc):
        proc.return_value.poll.return_value = None
        selector.return_value.__enter__.return_value.select.side_effect = changes()
        v['daemon']()
        commands = [json.loads(c.args[0])['command'] for c in player.sendall.call_args_list]
        assert ['loadfile','second.mp4','replace'] in commands
        assert commands[-1] == ['set_property','pause',True]
        assert proc.call_count == 1
print('Wallpaper policy, lifecycle and simulated mpv replacement passed')
