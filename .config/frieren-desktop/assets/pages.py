from atelier import *
import calendar,datetime
def page(c,side,p):
    c.save();c.translate(360,210);c.scale(side*p,1)
    poly(c,[(0,-193),(328,-205),(350,-191),(350,187),(335,200),(0,196)],B,G,2)
    for d in [0,4,8]:
        poly(c,[(2,-174),(306,-191+d),(336-d,-176),(336-d,173),(307,187-d),(2,178)],N,G,.85)
    for y in [-151,150]:
        line(c,[(12,y),(306,y),(316,y*.95)],D,1)
        diamond(c,167,y,6,G,None,.5)
        for x in [27,303]:spark(c,x,y,6)
    for x in (12,317):line(c,[(x,-142),(x,142)],D,.8)
    c.restore()
def book(c,p,items,selected,term,fx=True):
    if p<.08:return
    page(c,-1,p);page(c,1,p)
    for y in range(64,400,72):
        poly(c,[(352,y-3),(368,y-3),(368,y+3),(352,y+3)],grad(y-3,6,G,IV,G))
    if p<.92:return
    text(c,195,48,'The Star Archive',18,G,font='DejaVu Serif')
    text(c,522,48,'Incantations',18,G,font='DejaVu Serif')
    text(c,62,90,'Search',13,G,0)
    c.save();c.rectangle(118,70,207,32);c.clip()
    visible=term[-26:]
    c.set_font_size(14)
    while c.text_extents(visible).x_advance>192:visible=visible[1:]
    text(c,120,90,visible,14,W,0)
    caret=123+c.text_extents(visible).x_advance
    line(c,[(caret,77),(caret,93)],M,1.5)
    c.restore()
    line(c,[(60,102),(326,102)],D)
    diamond(c,62,102,3,M)
    c.save();c.translate(194,208)
    if fx:light(c,0,0,106,M,.32)
    for radius in (62,74,88):circle(c,radius,radius*.41,M if radius==74 else G)
    for i in range(12):
        c.rotate(pi/6)
        line(c,[(0,-57),(49,28),(-49,28),(0,-57)],D,.8)
        c.save();c.translate(0,-81);c.scale(.5,.5);rune(c,i);c.restore()
    if items:rune_index=selected%13
    else:rune_index=0
    c.scale(2.5,2.5);rune(c,rune_index,W);c.restore()
    text(c,193,333,(items[selected][1] if items else 'No matches'),13,M)
    text(c,193,385,'↑ ↓   Select      Enter   Cast      Esc   Close',11,G)
    start=selected//9*9
    for i,(name,_,_) in enumerate(items[start:start+9]):
        y=84+i*31
        if start+i==selected:
            poly(c,[(384,y),(396,y-14),(654,y-14),(666,y),(654,y+14),(396,y+14)],B,G)
            light(c,403,y,18)
        c.save();c.translate(404,y);c.scale(.68,.68);rune(c,i+start,M);c.restore()
        c.save();c.rectangle(418,y-13,231,26);c.clip();text(c,423,y+5,name,14,W if start+i==selected else S,0);c.restore()
    text(c,523,385,f'{selected+1 if items else 0}  /  {len(items)}',12,G)
def calendar_page(c,year,month):
    popup_frame(c,334,306)
    today=datetime.date.today()
    text(c,167,33,calendar.month_name[month]+'   '+str(year),17,G,font='DejaVu Serif')
    for x,label in [(28,'‹'),(306,'›')]:text(c,x,34,label,26,M)
    for i,label in enumerate('Mo Tu We Th Fr Sa Su'.split()):text(c,38+i*43,67,label,12,G)
    for j,row in enumerate(calendar.monthcalendar(year,month)):
        for i,day in enumerate(row):
            if not day:continue
            x=38+i*43;y=93+j*31
            if today==datetime.date(year,month,day):
                light(c,x,y,19);diamond(c,x,y,16,B,M)
            text(c,x,y+5,str(day),13,W)
    text(c,167,286,today.strftime('%A  ·  %d %B %Y'),13,M)
