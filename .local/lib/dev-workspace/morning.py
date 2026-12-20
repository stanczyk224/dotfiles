import calendar, os, random, time, sys, re
from datetime import datetime
from pathlib import Path
import psutil
from core import CFG,STATE,HOME,BLUE,MINT,PURPLE,RESET,run,clean,write
from focus import summary,zone
from hub import projects
from panels import size

def weather(offline):
    cache=STATE/'weather.txt'
    age=time.time()-cache.stat().st_mtime if cache.exists() else float('inf')
    if not offline and age>1800:
        value=run('curl','-q','-fsS','--max-time','2','--max-filesize','1024',
                  'https://wttr.in/Tashkent?format=%c+%t+%w',timeout=3)
        if value and len(value)<100 and '\n' not in value:
            write(cache,clean(value))
            age=0
    if not cache.exists():
        return 'нет данных'
    return clean(cache.read_text())+(' (кеш)' if age else '')

def git_rows(compact):
    env=dict(os.environ,GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0',GIT_NO_LAZY_FETCH='1',
             GIT_ALLOW_PROTOCOL='',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
    for p in projects():
        if not (p/'.git').exists():
            continue
        git=['git','--no-pager','-C',str(p),'-c','core.fsmonitor=false','-c','core.hooksPath=/dev/null']
        commits=run(*git,'log','-1' if compact else '-3','--format=%h  %cs',env=env)
        state=run(*git,'status','--porcelain=v1','-z','--no-renames','-uall','--ignore-submodules=all',env=env)
        print(MINT+clean(p.name)+RESET,' • изменений',state.count('\0'))
        if commits:
            print(commits)

def main(args):
    if set(args)-{'--offline','--compact'}:
        sys.exit('morning [--offline] [--compact]')
    compact='--compact' in args
    now=datetime.now(zone)
    print(BLUE+'☀  Ташкент   '+now.strftime('%d.%m.%Y   %H:%M')+RESET,weather('--offline' in args))
    if not compact:
        print(calendar.month(now.year,now.month))
    mem=psutil.virtual_memory()
    print(f'Uptime {(time.time()-psutil.boot_time())/3600:.1f} ч   RAM {mem.percent}%   {size(mem.available)} свободно')
    seen=set()
    for p in (Path('/'),HOME,HOME/'Development'):
        if p.exists() and p.stat().st_dev not in seen:
            seen.add(p.stat().st_dev)
            d=psutil.disk_usage(p)
            print('Диск',os.path.basename(str(p)) or '/',d.percent,'%   свободно',size(d.free))
    print('Docker',run('docker','--host','unix:///var/run/docker.sock','info','--format','{{.ServerVersion}}',timeout=2) or 'недоступен')
    print(PURPLE+summary()[0]+RESET)
    git_rows(compact)
    todo=CFG/'todo.md'
    if todo.is_file() and not todo.is_symlink():
        tasks=[x for x in todo.read_text().splitlines() if x.startswith(('- [ ] ','* [ ] '))]
        for task in tasks[:3 if compact else 20]:
            print(clean(task))
    print(BLUE+random.choice((CFG/'quotes.txt').read_text().splitlines())+RESET)
