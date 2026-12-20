import os, re, shutil, sys, time
from pathlib import Path
import psutil
from core import BLUE,MINT,PURPLE,RESET,CFG,clean,run,lock

def iface():
    available=psutil.net_io_counters(pernic=True)
    for fam in ('-4','-6'):
        for line in run('ip',fam,'route','show','default').splitlines():
            m=re.search(r'\bdev (\S+)',line)
            if m and m[1] in available:
                return m[1]
    try:
        for line in Path('/proc/net/route').read_text().splitlines()[1:]:
            fields=line.split()
            if fields[1]=='00000000' and int(fields[3],16)&1 and fields[0] in available:
                return fields[0]
    except OSError:
        pass
    return None

def size(n):
    for unit in ('B','KiB','MiB','GiB','TiB'):
        if n < 1024:
            break
        n/=1024
    return f'{n:7.1f} {unit}'

def network(role):
    history=[[],[]]
    prev=None
    while True:
        dev=iface()
        w,h=shutil.get_terminal_size()
        lines=[BLUE+'  NETWORK   /   '+str(dev or 'offline')+RESET,'']
        data=psutil.net_io_counters(pernic=True).get(dev)
        if data and role in ('bandwidth','totals'):
            counts=(data.bytes_recv,data.bytes_sent)
            now=time.monotonic()
            if prev is None or prev[0]!=dev:
                prev=(dev,now-1,counts)
                history=[[],[]]
            for i,label in enumerate(('↓ Download','↑ Upload')):
                rate=max(0,counts[i]-prev[2][i])/max(.01,now-prev[1])
                history[i]=(history[i]+[rate])[-max(5,w-6):]
                if role=='totals':
                    lines.append(MINT+label+'   '+size(counts[i])+RESET)
                else:
                    peak=max(1,max(history[i]))
                    lines.extend([MINT+label+'   '+size(rate)+'/s',PURPLE+''.join('▁▂▃▄▅▆▇█'[int(x*7/peak)] for x in history[i])+RESET,''])
            if role=='totals':
                lines.append('Счётчики интерфейса ядра')
            prev=dev,now,counts
        elif role=='connections':
            rows=run('ss','-H','-n','-t','-u','state','established').splitlines()
            lines.append(MINT+f'Local connections   {len(rows)}'+RESET)
            lines.extend(' '.join(row.split())[:w-1] for row in rows[:max(1,h-5)])
        elif role=='latency' and dev:
            out=run('ping','-n','-I',dev,'-c','1','-W','2','1.1.1.1',env=dict(os.environ,LC_ALL='C'))
            m=re.search(r'time[=<]([0-9.]+)',out)
            history[0]=(history[0]+[m[1] if m else '—'])[-7:]
            lines.extend([MINT+'ICMP   1.1.1.1   /   ms'+RESET,'   '.join(history[0])])
        print('\033[H\033[2J'+'\n'.join(lines),flush=True)
        time.sleep(6 if role=='latency' else 2)

def main(role):
    guard=lock('panel-'+role)
    if role in ('bandwidth','connections','totals','latency'):
        network(role)
    elif role=='spectrum':
        os.execlp('cava','cava','-p',str(CFG/'cava/config'))
    elif role in ('player','lyrics','art'):
        import audio
        audio.panel(role)
    else:
        import cinema
        cinema.panel(role)
