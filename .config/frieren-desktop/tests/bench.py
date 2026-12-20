import sys,time,statistics,psutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from panel import *
surface=cairo.ImageSurface(cairo.FORMAT_ARGB32,1920,52)
ctx=cairo.Context(surface)
vals=sysio.stats()
print('CPU/RAM/disk',vals)
for label,hz in [('idle',1),('sword',60),('low',30)]:
    n=5 if hz==1 else hz*3
    start=time.monotonic();cpu=time.process_time();timings=[]
    for j in range(n):
        t=time.monotonic()
        ctx.save()
        if j>0:
            if hz==1:ctx.rectangle(1636,0,160,52)
            elif j%hz:ctx.rectangle(85,0,708,52)
            ctx.clip() if hz==1 or j%hz else None
        render(ctx,1796,list(range(1,14)),3,{1,3,5,7},'sword' if hz!=1 else None,
            ease(min(1,j/20)) if hz!=1 else 0,vals,1,t,label!='low',time.strftime('%H:%M'))
        ctx.restore()
        timings.append(1000*(time.monotonic()-t))
        time.sleep(max(0,start+(j+1)/hz-time.monotonic()))
    spent=time.monotonic()-start;usage=(time.process_time()-cpu)*100/spent
    print(f'{label} {n/spent:.1f} fps, median {statistics.median(timings):.2f}ms, p95 {sorted(timings)[int(n*.95)]:.2f}ms, core {usage:.2f}%, RSS {psutil.Process().memory_info().rss/2**20:.1f} MiB')
