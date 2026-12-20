import random, shutil, subprocess as sp, sys, time, os
import psutil
from core import STATE,LIB,BLUE,MINT,RESET,PURPLE,write,run

mode=STATE/'cinema'
def select(args):
    value=args[0] if args else 'night'
    if value not in ('night','forest','stop'):
        sys.exit('hackerman [night|forest|stop]')
    write(mode,value)
    return value=='stop'

def command(role,style):
    if role=='planet':
        return ['ascii-earth','--spin','--fps','4','--step','2','--palette','green' if style=='forest' else 'blue','--no-labels']
    if role=='digits':
        return [sys.executable,'-B',LIB/'clock.py']
    if role=='rain' and style=='forest' and shutil.which('cbonsai'):
        return ['cbonsai','-l','-i','0.4','-I']
    if role=='rain' and shutil.which('cmatrix'):
        return ['cmatrix','-u','9','-C','green' if style=='forest' else 'blue']

def panel(role):
    child=None
    old=''
    rows=[]
    try:
        while (style:=mode.read_text())!='stop':
            if old!=style:
                if child and child.poll() is None:
                    child.terminate()
                    child.wait(timeout=2)
                cmd=command(role,style)
                child=sp.Popen(cmd) if cmd and shutil.which(cmd[0]) else None
                old=style
            if child and child.poll() is None:
                time.sleep(.4)
                continue
            w,h=shutil.get_terminal_size()
            if role=='simulation':
                rows.append(f'{time.strftime("%T")}  SIM   '+random.choice(['render frame','load shader','sync clock','map stars','compile palette'])+'   OK')
                head=f'SIMULATION    CPU {psutil.cpu_percent()}%   RAM {psutil.virtual_memory().percent}%'
            else:
                head='東京  /  NIGHT'
                rows.insert(0,''.join(random.choice('     01:.') for _ in range(min(w-2,110))))
            rows=rows[-max(1,h-3):] if role=='simulation' else rows[:max(1,h-3)]
            print('\033[2J\033[H'+PURPLE+head+'\n'+(BLUE if style=='night' else MINT)+'\n'.join(rows)+RESET,end='',flush=True)
            time.sleep(.9 if role=='simulation' else .25)
    finally:
        if child and child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=2)
            except sp.TimeoutExpired:
                child.kill()
                child.wait()
