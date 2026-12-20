import hashlib, os, re, shutil, sys
from core import HOME,BIN,LIB,menu,terminal,spawn,run,notify

def center():
    labels=['  Development Hub','  StockFlow AI','  System Dashboard','  Network Monitor',
            '  Focus Mode','  Study Environment','  Music Station','  Hackerman',
            '  Morning Overview','  Sable AI','  Читать','  Desktop Customization','  Backup & Restore']
    name=['dev','stockflow','dashboard','network','focus','study','music','hackerman','morning',
          'sable','books','rice','restore'][menu('  Stanczyk OS',labels)]
    if name=='books':
        books()
    elif name=='restore':
        action=['--backup','--list','--preview','--apply','--export'][menu('Архивы',['Создать','Список','Сравнить','Восстановить','Экспорт'])]
        terminal(name+action[2:],[BIN/name,action],hold=True)
    elif name=='focus':
        a=['25','50','status','stats','stop'][menu('Focus',['25 мин','50 мин','Статус','Статистика','Остановить'])]
        terminal('focus' if a.isdigit() else 'focus'+a,[BIN/name,a],hold=not a.isdigit())
    elif name in ('sable','morning'):
        terminal(name,[BIN/name],hold=name=='morning')
    elif name=='hackerman':
        spawn([BIN/name,['night','forest','stop'][menu('Cinema',['Night','Forest','Стоп'])]])
    else:
        spawn([BIN/name])

def books():
    root=HOME/'Documents/Books'
    formats={'.pdf','.epub','.fb2','.mobi','.oxps','.xps'}
    files=sorted((p for p in root.rglob('*') if p.suffix.lower() in formats
                  and p.is_file() and not any(part.startswith('.') for part in p.relative_to(root).parts)),
                 key=lambda p:(p.stem.casefold(),str(p)))
    if not files:
        sys.exit('Нет книг в ~/Documents/Books')
    labels=[]
    for path in files:
        title=re.sub(r'[-_ ]+',' ',path.stem).strip()
        folder=path.parent.relative_to(root)
        labels.append(f'{title}  ·  {path.suffix[1:].upper()}' +
                      (f'  ·  {folder}' if path.parent!=root else ''))
    choice=menu('  Читать',labels)
    spawn(['zathura',files[choice]])

def projects():
    skip={'node_modules','build','target','vendor','dist','venv','__pycache__','lost+found','out','bin'}
    for base in [HOME/'Projects',HOME/'Development']:
        for path,dirs,files in os.walk(base):
            p=type(base)(path)
            names=set(files+dirs)
            dirs[:]=[d for d in dirs if not d.startswith('.') and d not in skip]
            if names & {'.git','gradlew','build.gradle','build.gradle.kts','pom.xml','pyproject.toml',
                         'setup.py','requirements.txt','package.json','tsconfig.json','Pipfile','Cargo.toml'} or any(
                         f.endswith(('.py','.java','.ts','.js','.tsx','.jsx')) for f in files):
                yield p
                dirs[:]=[d for d in dirs if d not in {'src','test','tests','lib','app','public','scripts'}]

def task(p,test):
    if any((p/f).exists() for f in ['gradlew','build.gradle','build.gradle.kts']):
        return ['./gradlew' if (p/'gradlew').is_file() else 'gradle','test' if test else 'build']
    if (p/'pom.xml').exists():
        return ['./mvnw' if (p/'mvnw').is_file() else 'mvn','test' if test else 'package','-DskipTests=false' if test else '-DskipTests']
    if (p/'package.json').exists():
        tool=next((t for f,t in [('pnpm-lock.yaml','pnpm'),('yarn.lock','yarn')] if (p/f).exists()),'npm')
        return [tool,'run','test' if test else 'build']
    if any(p.glob('*.py')) or any((p/f).exists() for f in ['requirements.txt','pyproject.toml','setup.py','Pipfile']):
        py=p/'.venv/bin/python'
        return [str(py) if py.exists() else 'python3','-m','pytest' if test else 'build']
    sys.exit('Не определена система сборки.')

def dev():
    paths=sorted(projects())
    p=paths[menu('  Проекты',[str(x.relative_to(HOME)) for x in paths])]
    actions=['Open in Neovim','Open terminal','LazyGit','Open file manager','Run tests','Build project',
             'View Git status','Open Docker manager','HTTP · Posting' if shutil.which('posting') else 'HTTP · curl GET']
    i=menu(p.name,actions)
    if i==3:
        # Ask Thunar to select the project in its existing session.
        spawn(['thunar','--select',p])
        return
    if i in (4,5):
        cmd=task(p,i==4)
        if menu('Запуск',['Отмена',' '.join(cmd)])==0:
            return
        if cmd[0].startswith('./'):
            cmd[0]=str(p/cmd[0])
    else:
        cmd={0:['nvim','.'],1:['zsh','-i'],2:['lazygit'],6:['git','status'],7:['lazydocker'],
             8:['posting'] if shutil.which('posting') else [sys.executable,'-EsB',LIB/'hub.py','get']}[i]
    tag=hashlib.sha256(os.fsencode(p)).hexdigest()[:16]
    terminal(tag+'-'+str(i),cmd,p,i in (4,5,6,8))

if __name__=='__main__' and sys.argv[1:]==['get']:
    from urllib.parse import urlsplit
    from core import clean
    url=input('URL для GET (без учётных данных): ').strip()
    parsed=urlsplit(url)
    if parsed.scheme not in ('https','http') or not parsed.hostname or parsed.username or parsed.password:
        sys.exit('Нужен HTTP(S) URL без учётных данных.')
    print(clean(run('curl','-q','--max-time','8','--max-filesize','262144','-sS','--',url,timeout=10)) or 'Пустой ответ или ошибка.')
