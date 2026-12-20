"""Arcane metalwork. All coordinates are in logical pixels."""
import cairo
from math import pi,tau,cos,sin
from functools import lru_cache
from pathlib import Path

N='#0B172D'; B='#17334E'; D='#206B8B'; M='#55CBEF'; S='#C7E8FA'; G='#D9BC82'
IV='#fff3ca'; K='#040b18'; W='#efffff'; H=52
def rgb(h): return tuple(i/255 for i in bytes.fromhex(h[1:]))
def ink(c,h,a=1): c.set_source_rgba(*rgb(h),a)
def line(c,p,h=G,w=1,a=1):
    c.new_path(); c.move_to(*p[0])
    for pt in p[1:]: c.line_to(*pt)
    ink(c,h,a); c.set_line_width(w); c.stroke()
def poly(c,p,h,edge=None,w=1,a=1):
    c.new_path(); c.move_to(*p[0])
    for pt in p[1:]: c.line_to(*pt)
    c.close_path()
    if isinstance(h,str): ink(c,h,a)
    else: c.set_source(h)
    c.fill_preserve()
    if edge: ink(c,edge); c.set_line_width(w); c.stroke()
    else: c.new_path()
def rect(c,x,y,w,h,col,a=1):
    ink(c,col,a); c.rectangle(x,y,w,h); c.fill()
def grad(y,h,*colors):
    g=cairo.LinearGradient(0,y,0,y+h)
    for i,col in enumerate(colors):g.add_color_stop_rgb(i/(len(colors)-1),*rgb(col))
    return g
def ring(c,x,y,r,h=G,w=1,a=1,start=0,end=tau):
    ink(c,h,a); c.set_line_width(w); c.arc(x,y,r,start,end); c.stroke()
def diamond(c,x,y,r,col,edge=None,ratio=1):
    poly(c,[(x-r,y),(x,y-r*ratio),(x+r,y),(x,y+r*ratio)],col,edge)
def light(c,x,y,r,h=M,a=.56):
    g=cairo.RadialGradient(x,y,0,x,y,r)
    for d,k in [(0,1),(.38,.47),(1,0)]:g.add_color_stop_rgba(d,*rgb(h),a*k)
    c.set_source(g); c.arc(x,y,r,0,tau); c.fill()
def text(c,x,y,msg,size=13,col=S,align=.5,bold=False,font='DejaVu Sans'):
    c.select_font_face(font,0,int(bold)); c.set_font_size(size)
    ext=c.text_extents(msg);ink(c,col)
    c.move_to(round(x-align*ext.x_advance),round(y)); c.show_text(msg)
def spark(c,x,y,r,h=IV):
    poly(c,[(x+cos(i*pi/4)*r*(.67 if i%2==0 else .18),y+sin(i*pi/4)*r*(1 if i%2==0 else .18)) for i in range(8)],h)
def blade(c):
    # Local origin at the moving crossguard. The tip faces the sheath.
    edge=[(-304,0),(-274,-16),(-20,-16),(-10,-12),(0,-13),(0,13),(-10,12),(-20,16),(-274,16)]
    poly(c,edge,grad(-16,32,W,S,D,B,D,S,W),S)
    poly(c,[(-298,0),(-272,-12),(-21,-12),(-9,0),(-21,12),(-272,12)],grad(-12,24,D,N,N,B),G,.9)
    line(c,[(-285,0),(-268,-14),(-24,-14)],W,1)
    line(c,[(-277,0),(-266,10),(-23,10)],M,.7)
    for x in [-269,-184,-99,-19]:diamond(c,x,0,2,G,None,3)
def scabbard(c):
    poly(c,[(-312,0),(-281,-17),(-13,-17),(-2,-13),(-2,13),(-13,17),(-281,17)],grad(-17,34,D,B,N,K,B),G,1.3)
    for s in (-1,1):
        line(c,[(-308,0),(-278,s*13),(-10,s*13)],S,.8,.8)
        line(c,[(-297,0),(-276,s*10),(-20,s*10)],G,.7,.6)
        for x in range(-262,-35,24):
            line(c,[(x-12,0),(x,s*9),(x+12,0)],D,1,.9)
            line(c,[(x-6,0),(x,s*6),(x+6,0)],G,.7,.7)
    for x in [-276,-226,-106,-34,-13]:
        poly(c,[(x-5,-16),(x+4,-16),(x+1,0),(x+4,16),(x-5,16),(x-2,0)],grad(-16,32,G,IV,'#805333',G),K,.65)
        diamond(c,x,0,3,B)
    for x in [-297,-250,-202,-130,-58]:diamond(c,x,0,3,M)
    diamond(c,-166,0,30,N,G,.48); diamond(c,-166,0,18,D,S,.53)
    light(c,-166,0,18); spark(c,-166,0,10)
def hilt(c):
    light(c,1,0,36)
    poly(c,[(0,-6),(63,-4),(63,4),(0,6)],grad(-6,12,S,D,N,D,S),G)
    for x in range(15,58,6):
        line(c,[(x-3,-4),(x+2,4)],G,1.4);line(c,[(x+3,-4),(x-2,4)],S,.7)
    for s in [-1,1]:
        c.save();c.scale(1,s)
        poly(c,[(-5,0),(-12,10),(-28,21),(-12,20),(4,13),(16,6),(12,0)],grad(0,21,'#956231',IV,G,'#70492d'),IV,.8)
        poly(c,[(0,4),(-18,18),(-4,13),(11,5)],D,S,.8)
        line(c,[(0,7),(-8,14),(-19,18)],W,1);c.restore()
    diamond(c,1,0,15,G,IV,.86);diamond(c,1,0,11,N,K,.88)
    diamond(c,1,0,8,M,S);poly(c,[(-7,0),(1,0),(1,-8)],W)
    diamond(c,63,0,11,G,IV,.78);diamond(c,63,0,7,D,S,.7);spark(c,63,0,5)
@lru_cache(maxsize=4)
def metal(draw):
    # Pre-rasterise fixed engravings, keeping translation/clip on separate layers.
    surface=cairo.ImageSurface(cairo.FORMAT_ARGB32,408,H)
    ctx=cairo.Context(surface)
    ctx.translate(320,26)
    draw(ctx)
    return surface

def layer(c,draw):
    c.set_source_surface(metal(draw),-320,-26)
    c.paint()

def sword(c,p,stats,t=0,fx=True):
    c.save(); c.translate(406,26); c.rectangle(-315,-26,700,52);c.clip()
    layer(c,scabbard)
    travel=304*p
    c.save();c.rectangle(-2,-21,travel+3,42);c.clip();c.translate(travel,0)
    if p>0:
        layer(c,blade)
        for i,(key,val) in enumerate(zip(('CPU','RAM','DISK'),stats)):
            x=-227+i*84; tone=G if val>=85 else M
            if fx:light(c,x,1,24,tone,.09+val*.002)
            text(c,x,-0.3,f'{key} {val:02.0f}%',11.5,W,bold=True)
            for j in range(10):
                q=x-27+6*j
                line(c,[(q-1,8),(q+1,4),(q+2,7)],tone if j<round(val/10) else D,1.35)
        if fx:
            for i in range(9):
                x=-280+(i*31+t*19)%253
                spark(c,x,14*sin(i*3+t*2),1.7+sin(i+t))
    c.restore();c.translate(travel,0); layer(c,hilt); c.restore()
def rune(c,i,col=S):
    # Eight engraved vertices joined into thirteen different bindrunes.
    pts=[(-6,-8),(0,-10),(6,-8),(-6,0),(0,0),(6,0),(-6,8),(0,10),(6,8)]
    paths=['147 042 345','170 45 78','0682 147 345','0472 35 14','3276 14','0352 147 648','1270 345 14','31753 642','174 058 34','0472 345 608','31475 52 36','0628 174','31753 048 642']
    for seq in paths[i%13].split():line(c,[pts[int(j)] for j in seq],col,1.5)
def circle(c,r,angle=0,col=G):
    c.save();c.rotate(angle)
    ring(c,0,0,r,col,.9,.85)
    for i in range(4):
        c.rotate(pi/2);ring(c,0,0,r-3,col,.8,.85,.14,1.43)
        diamond(c,r,0,2.4,col)
    c.restore()
def seal(c,x,i,active,busy,hover,phase):
    c.save();c.translate(x,26)
    if active or hover:light(c,0,0,26,M,.77 if active else .42)
    col=M if active else G if busy else '#598098'
    if active: ring(c,0,0,21,M,1.6,.7)
    circle(c,18,phase*pi/2,col)
    if busy:diamond(c,0,0,12,B,col)
    rune(c,i,W if active or hover else S if busy else '#83a4bb')
    if active:spark(c,0,21,5)
    c.restore()
def crystal(c,i,hover=False):
    col=[M,'#A7AEFC','#79EDDE','#FFCE84','#91B9FF','#F4A78B'][i]
    if hover: light(c,0,0,29,col,.9)
    for s in (-1,1):
        line(c,[(s*17,-6),(s*15,6),(s*7,14),(0,18)],G,1.2)
        diamond(c,s*16,-5,2,G,None,1.7)
    # A different cut for each stone.
    a,b=[(10,10),(8,14),(12,7),(11,12),(10,6),(12,10)][i]
    p=[(0,-18),(a,-b+4),(a-1,7),(0,16),(1-a,7),(-a,4-b)]
    poly(c,p,D,col)
    for j,h in enumerate([col,D,B,col,W,S]):
        poly(c,[p[j-1],p[j],(-2,-3)],h,None,1,[.82,.55,.76,.66,.75,.6][j])
    diamond(c,0,-1,7,N,col,1.68)
    c.save();c.translate(0,-1);c.scale(.65,.74);rune(c,[4,6,1,8,11,0][i],col);c.restore()
    spark(c,-4,-11,5 if hover else 3)
def cover(c):
    poly(c,[(-18,-16),(11,-20),(18,-15),(18,15),(-14,20),(-18,16)],B,G,1.5)
    line(c,[(-15,16),(15,12),(15,15),(-14,19)],IV,2)
    poly(c,[(-18,-17),(12,-21),(12,11),(-18,16)],N,G,1.4)
    line(c,[(-13,-17),(-13,15)],G,2)
    diamond(c,0,-3,10,B,G,1.28);light(c,0,-3,12);spark(c,0,-3,8)
    rect(c,10,-5,8,6,G);diamond(c,14,-2,2,D)
def border(c,w,h):
    rect(c,0,0,w,h,N)
    for s in [1,-1]:
        c.save()
        if s<0:c.translate(w,h);c.rotate(pi)
        line(c,[(0,1),(w,1)],D,1)
        line(c,[(0,3),(w*.29,3),(w*.30,7),(w*.36,7),(w*.37,3),(w,3)],G,.85)
        for i in range(-4,5):diamond(c,w*.33+i*13,5,3 if i==0 else 1.6,M if i==0 else G)
        for x in [9,w-9]:line(c,[(x,4),(x,15),(x+4,20)],G)
        c.restore()
def clock(c,x,tm,angle):
    c.save();c.translate(x,26)
    c.save();c.scale(2.65,1);circle(c,20,angle);c.restore()
    for d in (-1,1):spark(c,d*63,0,6)
    light(c,0,0,24,M,.21);text(c,0,6,tm,18,W,bold=True,font='DejaVu Serif');c.restore()

def tray_frame(c,w,h,overflow=False):
    """Continue the observatory rails into a gold, inset tray bezel."""
    rect(c,0,0,w,h,N)
    cy=h/2
    for y in (1,h-1):line(c,[(0,y),(w,y)],D)
    for y in (3,h-3):line(c,[(0,y),(w,y)],G,.85)
    for side in (1,-1):
        c.save()
        if side<0:c.translate(w,h);c.rotate(pi)
        line(c,[(0,3),(9,3),(18,8),(w-18,8),(w-9,3)],G)
        line(c,[(6,cy),(14,10),(w-14,10),(w-6,cy)],D,1.25)
        line(c,[(4,cy),(10,13),(15,9)],G)
        line(c,[(w/2-16,4),(w/2,8),(w/2+16,4)],G,.8)
        diamond(c,w/2,6,4,B,M,.8)
        light(c,11,cy,12,M,.43)
        if overflow:
            line(c,[(16,cy-7),(9,cy),(16,cy+7)],IV,2)
        else:
            diamond(c,11,cy,6,D,G,1.52)
            diamond(c,11,cy,3,M,W,1.6)
        c.restore()

def popup_frame(c,w,h):
    border(c,w,h)
    for x in [5,w-5]:
        line(c,[(x,17),(x,h-17)],D,1.1)
        diamond(c,x,h/2,3.5,B,G,2.5)
    for x,dx in [(10,1),(w-10,-1)]:
        for y,dy in [(9,1),(h-9,-1)]:
            line(c,[(x,y+dy*16),(x+dx*6,y+dy*5),(x+dx*21,y)],G,.9)
            diamond(c,x+dx*6,y+dy*5,2.5,M)
