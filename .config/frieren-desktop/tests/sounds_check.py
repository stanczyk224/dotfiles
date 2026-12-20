"""Offline regression and dispatch benchmark. Does not contact a live sink."""
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time
import threading
import wave
from array import array
from unittest.mock import Mock,patch
import psutil

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'app'))
import soundscape as s

with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'settings.json'
    m=s.Manager(path)
    m.worker=True
    m.play('hover')
    for i in range(1000):m.play('hover')
    assert m.jobs.qsize()==1
    m.change('Hover',False)
    m.change('volume',23)
    m.change('enabled',False)
    n=s.Manager(path)
    assert not n.options['enabled'] and not n.options['Hover'] and n.options['volume']==23
    n.worker=True
    n.audition('Hover')
    assert n.jobs.empty()
    n.change('enabled',True)
    n.play('hover')
    assert n.jobs.empty()
    for key in s.GROUPS:
        n.audition(key)
        assert n.jobs.get_nowait()[0] in s.GROUPS[key]
    script=root/'scripts/notification-sound'
    tool=Path(tmp)/'i3-msg'
    tool.write_text('#!/bin/sh\necho "$4"\n')
    tool.chmod(0o700)
    for app,urgency,expected in [('mock','NORMAL','frieren-sound-bell'),('mock','CRITICAL','frieren-sound-error'),('Frieren','NORMAL','')]:
        env=dict(os.environ,PATH=tmp,DUNST_APP_NAME=app,DUNST_URGENCY=urgency)
        assert subprocess.check_output([script],env=env,text=True).strip()==expected

samples=set()
for name in s.CATEGORY:
    with wave.open(str(s.ASSETS/(name+'.wav'))) as f:
        assert (f.getnchannels(),f.getsampwidth(),f.getframerate())==(1,2,48000)
        data=f.readframes(f.getnframes())
        assert 0<max(map(abs,array('h',data)))<12000
        samples.add(hash(data))
assert len(samples)==26
process=psutil.Process()
start=process.memory_info().rss
done=threading.Event()
class Probe(s.Player):
    def __init__(self):
        super().__init__(b'null')
        assert len(self.samples)==26
    def play(self,*args):
        assert super().play(*args)==0
        done.set()
with patch.object(s,'Player',Probe):
    n=s.Manager(Path('/dev/null'))
    n.start()
    times=[]
    for i in range(501):
        done.clear()
        t=time.perf_counter_ns()
        n.audition('Crystals')
        assert done.wait(2)
        times.append((time.perf_counter_ns()-t)/1e6)
    print('Null driver cold %.3f ms, warm p50 %.3f ms p95 %.3f ms' %
          (times[0],statistics.median(times[1:]),statistics.quantiles(times[1:],n=20)[18]))
    t=time.process_time()
    time.sleep(1)
    print('Idle CPU %.3f ms/second, RSS delta %.2f MiB, PCM %.2f MiB'%
          ((time.process_time()-t)*1000,(process.memory_info().rss-start)/2**20,
           sum(p.stat().st_size for p in s.ASSETS.glob('*.wav'))/2**20))
    n.stop()
    assert not n.worker.is_alive()

import panel
stub=Mock(hot=None,p=0,motion=True,full=False,fly=None)
with patch.object(panel.audio,'play') as play:
    for i in range(40):panel.Panel.hover(stub,'sword')
    stub.p=.5
    panel.Panel.hover(stub,None)
    panel.Panel.hover(stub,'sword')
    assert [c.args[0] for c in play.call_args_list]==['draw','sheath','draw']
provider=panel.Gtk.CssProvider()
provider.load_from_path(str(root/'style/panel.css'))
print('Sound assets, dispatch, preferences, notifications, sword and CSS passed')
