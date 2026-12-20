"""Isolated smoke tests. No real desktop, Docker daemon, remote HTTP or user projects."""
import os, sys, unittest, tempfile, shutil, json, subprocess as sp, time, wave, hashlib
from pathlib import Path

LIB=Path(__file__).parent
ORIGINAL=Path.home()
class Environment(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.h=h=Path(self.tmp.name)
        self.b=b=h/'.local/bin'
        b.mkdir(parents=True)
        (h/'.local/lib').mkdir()
        shutil.copytree(LIB,h/'.local/lib/dev-workspace')
        shutil.copytree(ORIGINAL/'.config/dev-workspace',h/'.config/dev-workspace',ignore=shutil.ignore_patterns('todo.md'))
        for name in 'stockflow dashboard study rice network hackerman music dev stanczyk restore focus sable morning'.split():
            shutil.copy2(ORIGINAL/'.local/bin'/name,b/name)
        self.env=dict(os.environ,HOME=str(h),PATH=str(b)+':/usr/bin',XDG_CONFIG_HOME=str(h/'.config'),XDG_STATE_HOME=str(h/'.local/state'))
        self.s=h/'.local/state/dev-workspace'
        self.s.mkdir(parents=True)
        self.mock('notify-send','exit 0')
        self.mock('docker','echo fake')
        self.mock('dunstctl','if [ "$1" = is-paused ]; then cat "$HOME/pause"; else echo "$2" > "$HOME/pause"; fi')
        self.mock('rofi','cat >/dev/null; exit 1')
        (h/'pause').write_text('false')
        self.mock('curl','touch "$HOME/http"')
        for name in 'kitty firefox obsidian i3-msg'.split():
            (b/name).write_text(MOCK)
            (b/name).chmod(0o700)

    def mock(self,name,cmd):
        path=self.b/name
        path.write_text('#!/bin/sh\n'+cmd+'\n')
        path.chmod(0o700)

    def call(self,*args,text='',ok=True):
        result=sp.run(args,env=self.env,cwd=self.h,capture_output=True,input=text,text=True,timeout=30)
        self.assertEqual(result.returncode==0,ok,(args,result.stderr))
        return result.stdout

    def waitfor(self,path,value):
        for _ in range(100):
            if path.exists() and path.read_text().strip()==value:
                return
            time.sleep(.05)
        self.fail('timeout '+path.name)

    def test_focus(self):
        for kill,prev in ((False,'false'),(True,'false'),(False,'true')):
            (self.h/'pause').write_text(prev)
            with sp.Popen(['focus','1'],env=self.env,stdout=sp.DEVNULL) as p:
                try:
                    self.waitfor(self.h/'pause','true')
                    time.sleep(.2)
                    self.assertIn('Фокус',self.call('focus','status'))
                    self.assertIn('уже',self.call('focus','25'))
                    if kill:
                        p.kill()
                    else:
                        self.call('focus','stop')
                    p.wait(4)
                    self.waitfor(self.h/'pause',prev)
                finally:
                    if p.poll() is None:
                        p.kill()
            time.sleep(.15)
        self.assertIn('0 мин',self.call('focus','stats'))

    def test_snapshots(self):
        z=self.h/'.zshrc'
        z.write_text('setopt AUTO_CD\n')
        (self.h/'.config/starship.toml').write_text('password="example"')
        self.call('restore','--backup')
        d=next((self.s/'snapshots').iterdir())
        self.assertFalse((d/'files/.config/starship.toml').exists())
        z.write_text('setopt BEEP\n')
        self.assertIn('.zshrc',self.call('restore','--preview'))
        self.call('restore','--apply',text='нет\n')
        self.assertIn('BEEP',z.read_text())
        self.call('restore','--apply',text='ДА\n')
        self.assertIn('AUTO_CD',z.read_text())
        self.call('restore','--export')
        self.assertTrue(list(self.s.glob('*.tar.gz')))
        (d/'files/.zshrc').write_text('corrupt')
        self.call('restore','--preview',d.name,ok=False)

    def test_menus_and_morning(self):
        self.call('stanczyk')
        p=self.h/'Projects/test'
        p.mkdir(parents=True)
        (p/'build.gradle').touch()
        self.call('dev')
        self.call('rice')
        self.assertIn('Ташкент',self.call('morning','--compact','--offline'))
        self.assertFalse((self.h/'http').exists())
        self.call('morning')
        self.assertTrue((self.h/'http').exists())

    def test_books(self):
        folder=self.h/'Documents/Books/Java'
        folder.mkdir(parents=True)
        book=folder/"O’Reilly - Test (2).PDF"
        book.touch()
        (folder/'notes.txt').touch()
        self.mock('rofi', """cat > "$HOME/list"
if grep -q 'Sable AI' "$HOME/list"; then
    awk '/Читать/{print NR-1}' "$HOME/list"
else
    echo 0
fi""")
        self.mock('zathura','[ "$#" = 1 ] && echo "$1" > "$HOME/book"')
        self.call('stanczyk')
        self.waitfor(self.h/'book',str(book))
        self.assertEqual((self.h/'list').read_text().splitlines(),['O’Reilly Test (2)  ·  PDF  ·  Java'])

    def test_layout(self):
        p=self.h/'Projects/Java/Stock-Flow-AI'
        p.mkdir(parents=True)
        (p/'gradlew').write_text('#!/bin/sh\ntouch "$HOME/boot"')
        (p/'gradlew').chmod(0o700)
        for name in ['stockflow','study','dashboard','music','network','hackerman']:
            self.call(name)
            self.call(name)
        state=json.loads((self.h/'tree').read_text())
        self.assertEqual(len(state['wins']),23)
        self.assertEqual(set(n['ws'] for n in state['wins']),{'7','8','9','11','12','13'})
        self.assertFalse((self.h/'boot').exists())
        self.call('hackerman','stop')
        self.assertEqual((self.s/'cinema').read_text(),'stop')

    def test_sable(self):
        import sable
        from unittest.mock import patch
        from contextlib import redirect_stdout
        from io import StringIO
        for file in ['.env','.ssh/id_rsa','/tmp/secret.log']:
            with self.assertRaises(SystemExit):
                sable.logtext(file)
        sample=self.h/'app.log'
        sample.write_text('token=example')
        with self.assertRaises(SystemExit):
            sable.logtext(sample)
        sample.write_text('java.lang.NullPointerException')
        self.assertIn('Exception',sable.logtext(sample))
        profile=self.h/'.config/dev-workspace/sable.md'
        profile.write_text('Sable "test"')
        with patch.object(sable,'persona',profile):
            self.assertIn('Sable "test"',sable.instructions())
            profile.write_text('new style')
            self.assertIn('new style',sable.instructions())
        import hub
        with patch.object(hub,'menu',return_value=9),patch.object(hub,'terminal') as terminal:
            hub.center()
            terminal.assert_called_once_with('sable',[hub.BIN/'sable'],hold=False)
        self.mock('codex',"""case "$1" in
        login) echo 'Logged in using ChatGPT' >&2 ;;
        exec)
          echo "$@" >> "$HOME/flags"
          cat >> "$HOME/prompts"
          echo >> "$HOME/prompts"
          echo '{"type":"item.completed","item":{"type":"agent_message","text":"SELECT 1;"}}'
          echo '{"type":"turn.completed"}' ;;
        *) exit 1 ;;
        esac""")
        result=self.call('sable',text='first question\nsecond question\n/clear\nthird question\n/exit\n')
        self.assertEqual(result.count('SELECT 1;'),3)
        flags=(self.h/'flags').read_text()
        for flag in ('developer_instructions=', '--sandbox read-only','approval_policy="never"','--ephemeral','--disable shell_tool'):
            self.assertEqual(flags.count(flag),3)
        prompts=(self.h/'prompts').read_text()
        self.assertEqual(prompts.count('first question'),2)
        self.assertEqual(prompts.count('SELECT 1;'),1)
        self.assertEqual(self.call('sable','explain',text='SQL').strip(),'SELECT 1;')
        self.call('sable','ask','password=example',ok=False)
        self.mock('codex','echo "Logged in using an API key" >&2')
        self.call('sable','status',ok=False)

    def test_discovery(self):
        from unittest.mock import patch
        import hub
        for folder,marker in [('p','pyproject.toml'),('j','pom.xml'),('js','package.json'),('java','gradlew'),('repo','.git')]:
            p=self.h/'Development'/folder
            p.mkdir(parents=True)
            (p/marker).touch()
        with patch.object(hub,'HOME',self.h):
            self.assertEqual(len(list(hub.projects())),5)
        self.assertEqual(hub.task(self.h/'Development/java',True),['./gradlew','test'])

    def test_panel(self):
        self.mock('ip','echo "default via 0.0.0.0 dev lo"')
        self.mock('ss','echo "tcp simulated"')
        self.mock('ping','echo "time=2.8 ms"')
        for role in ('connections','bandwidth','totals','latency'):
            script='import panels; panels.time.sleep=lambda n: exit(0); panels.network("'+role+'")'
            out=self.call(sys.executable,'-B','-c',f'import sys;sys.path.insert(0,{str(LIB)!r});'+script)
            self.assertIn('NETWORK',out)

    def test_focus_complete(self):
        script="""import focus
def test(label,mins,paused):
    print(label,mins)
focus.countdown=test
focus.main(['25'])
"""
        for i in range(4):
            out=self.call(sys.executable,'-B','-c',f'import sys;sys.path.insert(0,{str(LIB)!r});'+script)
            self.assertIn('Перерыв '+('15' if i==3 else '5'),out)
        self.assertIn('100 мин',self.call('focus','stats'))

    def test_music(self):
        p=self.h/'Music'
        p.mkdir()
        track=p/'sample.wav'
        with wave.open(str(track),'wb') as f:
            f.setparams((1,2,8000,0,'NONE',''))
            f.writeframes(bytes(32000))
        stamp=track.stat().st_mtime_ns
        self.mock('mpv','exec /usr/bin/mpv "$@" --ao=null --loop-playlist=no --end=0.4')
        out=self.call(sys.executable,'-B',str(LIB/'launch.py'),'panel','player')
        self.assertIn('sample',out)
        self.assertIn('[null]',out)
        self.assertEqual(stamp,track.stat().st_mtime_ns)

MOCK="""#!/usr/bin/python3
from pathlib import Path
import json,sys,re
name=Path(sys.argv[0]).name
a=sys.argv[1:]
p=Path.home()/'tree'
d=json.loads(p.read_text()) if p.exists() else dict(ws='1',wins=[])
wins=d['wins']
if name=='i3-msg':
 if a[-1]=='get_version': print('{}');sys.exit()
 if a[-1]=='get_workspaces': print('[]');sys.exit()
 if a[-1]=='get_tree':
    print(json.dumps(dict(type='root',nodes=[dict(type='workspace',name=w['ws'],nodes=[w],floating_nodes=[]) for w in wins],floating_nodes=[])));sys.exit()
 cmd=a[0]
 if cmd.startswith('workspace'):d['ws']=cmd.split()[-1]
 if cmd.startswith('['):
    n=wins[int(cmd.split('=')[1].split(']')[0])-1]
    if 'mark' in cmd:n['marks'].append(cmd.split()[-1])
    if 'move' in cmd:n['ws']=cmd.split()[-1]
    if 'focus' in cmd:d['ws']=n['ws']
 print('[{"success":true}]')
else:
 c=a[1] if name=='kitty' else name
 wins.append(dict(type='con',id=len(wins)+1,window=len(wins)+1,nodes=[],floating_nodes=[],marks=[],ws=d['ws'],window_properties={'class':c}))
temp=p.with_suffix('.tmp')
temp.write_text(json.dumps(d))
temp.replace(p)
"""
if __name__=='__main__':
    unittest.main()
