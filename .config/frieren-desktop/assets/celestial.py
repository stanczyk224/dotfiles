"""Local-time watch dial. Moon is a mean lunation approximation."""
from atelier import *
import datetime as dt

PHASES=['New moon','Waxing crescent','First quarter','Waxing gibbous',
        'Full moon','Waning gibbous','Last quarter','Waning crescent']
EPOCH=dt.datetime(2000,1,6,18,14,tzinfo=dt.timezone.utc).timestamp()

def lunar(stamp):
    cycle=((stamp-EPOCH)/(86400*29.530588))%1
    return cycle,PHASES[int(cycle*8+.5)%8],round(50*(1-cos(cycle*tau)))

def moon(c,x,y,r,cycle,gold):
    c.save();c.translate(x,y)
    light(c,0,0,r*2.4,gold,.28)
    ink(c,'#272847');c.arc(0,0,r,0,tau);c.fill()
    if cycle>.5:c.scale(-1,1)
    # Semi-circle and an elliptical terminator, sampled on the same latitudes.
    arc=[(r*cos(i*pi/48-pi/2),r*sin(i*pi/48-pi/2)) for i in range(49)]
    poly(c,arc+[(x*cos(tau*cycle),y) for x,y in reversed(arc)],grad(-r,2*r,IV,gold))
    ring(c,0,0,r,gold,1)
    c.restore()

def outline(c,w,h,kind):
    b=15
    pts=[(b,0),(w-b,0),(w,b),(w,h-b),(w-b,h),(b,h),(0,h-b),(0,b)]
    c.move_to(*pts[0])
    for pt in pts[1:]:c.line_to(*pt)
    c.close_path()

def frame(c,w,h,kind,opts):
    gold,accent=opts['gold'],opts['accent']
    c.save();outline(c,w,h,kind);c.clip()
    rect(c,0,0,w,h,opts['base'],opts['opacity']/100)
    light(c,w*.82,h*.16,min(h,w)*.78,'#593176',.35)
    light(c,w*.06,h*.85,min(w,h)*.63,D,.24)
    for d,col in [(1,gold),(5,D)]:
        c.save();c.translate(d,d);outline(c,w-2*d,h-2*d,kind);ink(c,col);c.set_line_width(1.2);c.stroke();c.restore()
    for x,u in [(0,1),(w,-1)]:
        for y,v in [(0,1),(h,-1)]:
            c.save();c.translate(x,y);c.scale(u,v)
            line(c,[(5,42),(9,20),(20,9),(48,5)],gold,1)
            diamond(c,15,15,4,B,gold);diamond(c,15,15,2,accent)
            c.restore()
    for y in [49,h-13]:
        line(c,[(18,y),(w-18,y)],gold,.8,.72)
        for k in (-1,0,1):diamond(c,w/2+12*k,y,5 if not k else 2,accent if not k else gold,gold,.68)
    if kind=='journal':
        # A quiet embossing behind the writing area and three brass sewing stations.
        c.save();c.translate(w-54,h-85)
        c.push_group()
        for r in (61,93,115):circle(c,r,.28,gold)
        for i in range(12):
            c.rotate(tau/12)
            line(c,[(0,-86),(30,-43),(-30,43),(0,-86)],accent)
            c.save();c.translate(0,-104);c.scale(.68,.68);rune(c,i,gold);c.restore()
        spark(c,0,0,39,gold)
        c.pop_group_to_source();c.paint_with_alpha(.115);c.restore()
        line(c,[(29,129),(w-24,129)],D,.8,.78)
        diamond(c,w/2,129,5,B,gold,.65)
        line(c,[(16,65),(16,h-40)],gold,.8,.55)
        for i in range(3):
            y=102+i*(h-175)/2
            poly(c,[(2,y-4),(18,y-4),(23,y),(18,y+4),(2,y+4)],grad(y-4,8,'#805136',IV,gold,'#5D4132'),K,.7)
    c.restore()

@lru_cache(maxsize=1)
def still_dial(width,height,when,a,g,font,twelve):
    """The clock text and engraved brass change at most once per second."""
    image=cairo.ImageSurface(cairo.FORMAT_ARGB32,width,height)
    c=cairo.Context(image)
    c.translate(width/2,height/2)
    scale=min(width/396,height/392)
    c.scale(scale,scale)
    f=font/15
    cycle,label,pct=lunar(when.timestamp())
    light(c,0,0,184,a,.13)
    for r,col,angle in [(176,g,0),(165,a,.09),(134,g,.2)]:
        circle(c,r,angle,col)
    for j in range(60):
        c.save();c.rotate(j*tau/60)
        line(c,[(0,-173),(0,-167 if j%5==0 else -171)],g if j%5==0 else S,1,.8)
        if j%5==0:
            c.translate(0,-149);c.scale(.83,.83)
            rune(c,j//5,a if j==0 else g)
        c.restore()
    sec=when.second*tau/60-pi/2
    x,y=165*cos(sec),165*sin(sec)
    light(c,x,y,18,a,.75);spark(c,x,y,8,W)
    moon(c,0,-90,18,cycle,g)
    text(c,0,-51,when.strftime('%A').upper(),min(15,12*f),g,bold=True)
    clock=when.strftime('%I:%M' if twelve else '%H:%M')
    point=min(56,max(44,50*f))
    c.select_font_face('DejaVu Serif',0,1);c.set_font_size(point)
    advance=c.text_extents(clock).x_advance
    text(c,-20,10,clock,point,W,bold=True,font='DejaVu Serif')
    text(c,advance/2+4,8,when.strftime('%S'),22,a,bold=True)
    line(c,[(-86,26),(86,26)],g,.8);diamond(c,0,26,4,a,g)
    text(c,0,51,when.strftime('%d %B %Y'),min(18,15*f),S,font='DejaVu Serif')
    zone=when.strftime('%Z') or when.strftime('%z')
    text(c,0,75,(when.strftime('%p  ·  ') if twelve else '')+zone,12,a)
    text(c,0,105,f'{label}  ·  {pct}%',min(13,11*f),g)
    return image

def dial(c,width,height,when,t,opts):
    a,g=opts['accent'],opts['gold']
    image=still_dial(width,height,when.replace(microsecond=0),a,g,opts['font'],opts['twelve'])
    c.save()
    c.set_source_surface(image,0,0);c.paint()
    c.translate(width/2,height/2)
    scale=min(width/396,height/392)
    c.scale(scale,scale)
    for j in range(16):
        angle=j*2.4+t*.062
        radius=185+4*sin(t+j)
        spark(c,cos(angle)*radius,sin(angle)*radius,2.4+1.2*sin(t+j*2),S)
    for i in range(2):
        c.save();c.rotate(t*(.11 if not i else -.08)+i*1.42)
        c.scale(1,.64);ring(c,0,0,164,D,1,.6);c.restore()
    for r,col,angle in [(176,g,t*.067),(165,a,-t*.12),(134,g,t*.04)]:
        for j in range(3):
            at=angle+tau*j/3
            ring(c,0,0,r,col,1.4,.93,at-.21,at+.21)
            diamond(c,r*cos(at),r*sin(at),3,col)
    c.restore()
