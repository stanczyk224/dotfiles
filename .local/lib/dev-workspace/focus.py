"""A foreground interval and a pipe watchdog for Dunst rollback."""
import json, os, signal, sys, time
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
from core import STATE,CFG,LIB,BLUE,MINT,RESET,lock,write,notify,run,sp
record=STATE/'focus.json'
log=STATE/'intervals.tsv'
cancel=STATE/'focus.stop'
zone=ZoneInfo('Asia/Tashkent')

def today():
    return datetime.now(zone).date()

def summary():
    days={}
    if log.exists():
        for row in log.read_text().splitlines():
            try:
                day,n=row.split()
                days[day]=days.get(day,0)+int(n)
            except ValueError:
                continue
    now=today()
    week=sum(days.get(str(now-timedelta(days=i)),0) for i in range(now.weekday()+1))
    return f'Сегодня {days.get(str(now),0)} мин   •   Неделя {week} мин',days

def restore():
    if record.exists():
        data=json.loads(record.read_text())
        if data.get('paused')=='false':
            run('dunstctl','set-paused','false')
            if run('dunstctl','is-paused')!='false':
                return False
        record.unlink(missing_ok=True)
    return True

def countdown(label,minutes,paused):
    end=time.monotonic()+minutes*60
    write(record,json.dumps(dict(label=label,until=time.time()+minutes*60,paused=paused)))
    if paused=='false':
        run('dunstctl','set-paused','true')
    while True:
        if cancel.exists():
            raise KeyboardInterrupt
        left=int(end-time.monotonic()+.999)
        if left<=0:
            return
        fill=int(32*(1-left/(60*minutes)))
        print(f'\033[2J\033[H\n  {BLUE}◉   {label}     {MINT}{left//60:02}:{left%60:02}\n\n  '
              +'━'*fill+BLUE+'─'*(32-fill)+RESET+'\n\n  Ctrl+C  ·  focus stop',flush=True)
        time.sleep(.5)

def main(args):
    action=args[0] if args else ''
    if action and action not in ('stats','status','stop') and not action.isdecimal():
        sys.exit('focus [минуты|stop|status|stats]')
    if action=='stats':
        total,days=summary()
        print(BLUE+total+RESET)
        weekly={}
        for day,n in sorted(days.items()):
            key=datetime.fromisoformat(day).strftime('%G-W%V')
            weekly[key]=weekly.get(key,0)+n
            print(day,n,'мин')
        for k,n in weekly.items():
            print(MINT+k, n,'мин'+RESET)
        return
    try:
        guard=lock('timer')
    except SystemExit:
        if action=='stop':
            cancel.touch()
            print('Отмена запрошена.')
        elif action=='status' and record.exists():
            data=json.loads(record.read_text())
            m,s=divmod(max(0,int(data['until']-time.time())),60)
            print(data['label'],f'{m:02}:{s:02}')
        else:
            print('Таймер уже работает.')
        return
    if not restore():
        sys.exit('Dunst недоступен. Повторите focus status для восстановления.')
    if action in ('status','stop'):
        print('Таймер остановлен.')
        return
    config=json.loads((CFG/'focus.json').read_text())
    minutes=int(action or config['work'])
    if not all(isinstance(i,int) and 1<=i<=720 for i in (minutes,config['short'],config['long'],config['every'])):
        sys.exit('Допустимо от 1 до 720 минут.')
    cancel.unlink(missing_ok=True)
    def stop(*_):
        raise KeyboardInterrupt
    for sig in (signal.SIGTERM,signal.SIGHUP):
        signal.signal(sig,stop)
    watcher=sp.Popen([sys.executable,'-EsB',LIB/'focus.py','watch'],stdin=sp.PIPE,
                     stdout=sp.DEVNULL,stderr=sp.DEVNULL,start_new_session=True,pass_fds=(guard.fileno(),))
    try:
        paused=run('dunstctl','is-paused')
        if paused not in ('true','false'):
            print('Dunst недоступен. Таймер без паузы уведомлений.',flush=True)
        countdown('Фокус',minutes,paused)
        if not restore():
            sys.exit('Не удалось восстановить Dunst. Повторите focus status.')
        with log.open('a') as f:
            print(today(),minutes,file=f)
        count=sum(x.startswith(str(today())+' ') for x in log.read_text().splitlines())
        rest=config['short' if count%config['every'] else 'long']
        notify(f'Интервал завершён. Перерыв {rest} мин.')
        countdown('Перерыв',rest,'')
        notify('Перерыв завершён.')
        print('Готово.')
    finally:
        watcher.stdin.close()
        watcher.wait(timeout=10)
        cancel.unlink(missing_ok=True)

if __name__=='__main__' and sys.argv[1:]==['watch']:
    sys.stdin.buffer.read()
    restore()
