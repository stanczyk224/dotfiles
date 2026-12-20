"""Local Markdown storage. Filenames are titles. No database or remote services."""
import datetime as dt
import json
import os
from pathlib import Path
import re
import tempfile

STATE = Path.home()/'.local/state/frieren-desktop'
NOTES = Path.home()/"Documents/Obsidian Vault/Adventurer's Journal"
PREFS = STATE/'widgets.json'
OFF = STATE/'widgets.disabled'
DEFAULTS = {
    'clock':[644,152,416,472], 'journal':[1336,145,526,744],
    'clock_locked':False,'journal_locked':False,'visible':True,
    'opacity':88,'font':15,'motion':55,'twelve':False,
    'accent':'#55CBEF','gold':'#D9BC82','base':'#0B172D','current':'StockFlow AI'
}
TEMPLATE = """# {project}

## Last completed task


## Current task


## Next steps


## Checklist
- [ ] 

## Notes

"""

def atomic(path,text):
    path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,delete=False) as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    try:
        os.replace(f.name,path)
    finally:
        Path(f.name).unlink(missing_ok=True)

def settings(path=PREFS):
    values=DEFAULTS.copy()
    if path.is_file():
        incoming=json.loads(path.read_text())
        for k,default in DEFAULTS.items():
            v=incoming.get(k)
            if type(v)!=type(default):continue
            if isinstance(v,list) and (len(v)!=4 or any(type(n)!=int for n in v)):continue
            if k in ('accent','gold','base') and not re.fullmatch('#[0-9a-fA-F]{6}',v):continue
            values[k]=v
    for name,a,b in [('opacity',35,100),('font',12,21),('motion',0,100)]:
        values[name]=max(a,min(b,values[name]))
    return values

def persist(values,path=PREFS):
    atomic(path,json.dumps(values,indent=2,ensure_ascii=False)+'\n')

def bounds(rect,kind,width,height,bar):
    x,y,w,h=rect
    mw,mh=(372,416) if kind=='clock' else (468,462)
    w=min(width,max(mw,w));h=min(height-bar,max(mh,h))
    return [max(0,min(x,width-w)),max(bar,min(y,height-h)),w,h]

def toggle_box(line):
    return re.sub(r'^(\s*[-*+] \[)([ xX])(\])',
                  lambda m:m[1]+('x' if m[2]==' ' else ' ')+m[3],line,count=1)

class Library:
    def __init__(self,root=NOTES):
        self.root=root
        root.mkdir(mode=0o700,parents=True,exist_ok=True)
        self.title=None
        self.original=None

    def titles(self):
        return sorted((p.stem for p in self.root.glob('*.md') if p.is_file()
                       and not p.is_symlink() and not p.name.startswith('.')),key=str.casefold)

    def path(self,name):
        if not name.strip() or name.startswith('.') or '/' in name or any(ord(c)<32 for c in name):
            raise ValueError('Choose a plain note name without slashes.')
        p=self.root/(name+'.md')
        if p.is_symlink():raise ValueError('Linked notes are read-only.')
        return p

    def load(self,name):
        p=self.path(name)
        text=p.read_bytes().decode('utf-8')
        self.title,self.original=name,text
        return text

    def select(self,preferred):
        titles=self.titles()
        if not titles:return self.create('StockFlow AI','StockFlow AI · Java backend')
        return self.load(preferred if preferred in titles else titles[0])

    def create(self,name,project=None,body=None):
        name=name.strip()
        p=self.path(name)
        if name.casefold() in {s.casefold() for s in self.titles()}:raise ValueError('That note exists.')
        content=TEMPLATE.format(project=project or name) if body is None else body
        with p.open('x',encoding='utf8') as f:f.write(content)
        return self.load(name)

    def unchanged(self):
        p=self.path(self.title)
        return p.exists() and p.read_bytes()==self.original.encode('utf8')

    def save(self,text):
        if text==self.original:return False
        if not self.unchanged():
            name='Recovered '+dt.datetime.now().strftime('%Y-%m-%d %H-%M-%S-%f')
            self.create(name,body=text)
            return True
        atomic(self.path(self.title),text)
        self.original=text
        return False

    def rename(self,name):
        name=name.strip()
        if name==self.title:return
        if not self.unchanged():raise ValueError('Note changed outside. Switch notes to reload.')
        source,target=self.path(self.title),self.path(name)
        if name.casefold() in {s.casefold() for s in self.titles()}:raise ValueError('That note exists.')
        os.link(source,target)
        source.unlink()
        self.title=name

    def delete(self):
        if not self.unchanged():raise ValueError('Note changed outside. Switch notes to reload.')
        trash=self.root/'.trash'
        trash.mkdir(mode=0o700,exist_ok=True)
        if trash.is_symlink():raise ValueError('Invalid trash folder.')
        dest=trash/dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        dest.mkdir(mode=0o700)
        src=self.path(self.title)
        src.rename(dest/src.name)
        self.title=self.original=None
        if not self.titles():return self.create('New adventure')
        return self.load(self.titles()[0])

    def stamp(self):
        return dt.datetime.fromtimestamp(self.path(self.title).stat().st_mtime).strftime('%d %b %Y  ·  %H:%M:%S')
