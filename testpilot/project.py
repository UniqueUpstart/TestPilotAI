"""Safe acquisition and static inspection; never execute during discovery."""
import ast, hashlib, json, pathlib, re, zipfile, shutil, subprocess, os
from collections import Counter
ROOT=pathlib.Path(__file__).resolve().parent.parent
SKIP={'.git','node_modules','__pycache__','build','dist','.venv','venv','target','.idea','.vscode','coverage','.pytest_cache'}
SUFFIX={'.py','.js','.cjs','.mjs','.ts','.java','.cpp','.cc','.c','.h','.hpp','.json','.toml','.ini','.cfg','.md','.txt','.html','.css','.qss','.xml','.yaml','.yml','.gradle','.go','.rs'}
PRIVATE=re.compile(r'(^|[/\\])(?:\.env(?:\..*)?|id_rsa|id_ed25519|secrets?\.[^/]+|credentials?\.[^/]+|.*\.(?:pem|key|p12|pfx))$',re.I)
def clean_rel(s):
    p=pathlib.PurePosixPath(s.replace('\\','/'))
    return str(p) if not p.is_absolute() and '..' not in p.parts and not any(x in SKIP for x in p.parts) and not PRIVATE.search(str(p)) else None
def text_file(p):
    return p.suffix.lower() in SUFFIX or p.name in ('Makefile','Dockerfile','README','LICENSE')
def acquire(source,dst):
    """Copies only source/config/doc files; ZIP limits, no symlinks or path escape."""
    src=pathlib.Path(source); dst=pathlib.Path(dst);dst.mkdir(parents=True,exist_ok=True)
    count=0; total=0
    def write(rel,raw):
        nonlocal count,total
        rel=clean_rel(rel)
        if not rel or not text_file(pathlib.Path(rel)):return
        if len(raw)>512_000:return
        count+=1;total+=len(raw)
        if count>2500 or total>35_000_000:raise ValueError('Project exceeds source budget')
        out=dst/rel;out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(raw)
    if src.is_dir():
        for p in sorted(src.rglob('*')):
            if p.is_file() and not p.is_symlink() and clean_rel(p.relative_to(src).as_posix()) and text_file(p) and p.stat().st_size<=512_000:
                write(p.relative_to(src).as_posix(),p.read_bytes())
    elif src.suffix.lower()=='.zip':
        with zipfile.ZipFile(src) as z:
            for it in z.infolist():
                rel=clean_rel(it.filename)
                if not rel or it.is_dir() or it.file_size>512_000 or not text_file(pathlib.Path(rel)) or (it.external_attr>>16)&0o170000==0o120000:continue
                write(rel,z.read(it))
    elif src.is_file():write(src.name,src.read_bytes())
    else:raise FileNotFoundError(source)
    if not count:raise ValueError('No supported source files found')
    return dst
def redact(s):
    s=re.sub(r'(?i)(?:sk-|ghp_|github_pat_|AIza)[A-Za-z0-9_-]{16,}','[REDACTED]',s)
    return re.sub(r'(?im)(\b(?:api[_-]?key|secret|access[_-]?token|password)\s*[:=]\s*)["\']?[^\s"\']{12,}["\']?',r'\1[REDACTED]',s)
def scan(root,focus=None):
    root=pathlib.Path(root).resolve(); files=[]; pieces=[]; docs=[]
    bylang=Counter()
    for p in sorted(root.rglob('*')):
        if not p.is_file() or p.is_symlink():continue
        rel=p.relative_to(root).as_posix(); ext=p.suffix.lower(); lang={'.py':'Python','.js':'JavaScript','.mjs':'JavaScript','.cjs':'JavaScript','.ts':'TypeScript','.java':'Java','.cpp':'C++','.cc':'C++','.c':'C'}.get(ext)
        try: txt=p.read_text(encoding='utf-8-sig')
        except UnicodeError:continue
        if lang:bylang[lang]+=1
        syms=[];imports=[];err=None
        if ext=='.py':
            try:
                tree=ast.parse(txt)
                for n in tree.body:
                    if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):syms.append(n.name+'()')
                    if isinstance(n,ast.ClassDef):
                        syms.append(n.name+' class: '+', '.join(m.name+'()' for m in n.body if isinstance(m,(ast.FunctionDef,ast.AsyncFunctionDef)) and not m.name.startswith('_')))
                    if isinstance(n,ast.Import):imports.extend(a.name for a in n.names)
                    if isinstance(n,ast.ImportFrom):imports.append(n.module or '')
            except SyntaxError as e:err=str(e)
        elif lang=='JavaScript':
            syms=re.findall(r'\b(?:function|class)\s+([A-Za-z_$][\w$]*)',txt)[:30]
            imports=re.findall(r"""(?:require\s*\(\s*|from\s*)["']([^"']+)["']""",txt)[:30]
        is_test=bool(re.search(r'(^|/)(tests?|__tests__)/|(^|/)(test_[^/]+|[^/]+(?:_test|\.test|\.spec)\.[^.]+)$',rel,re.I))
        row={'path':rel,'language':lang or 'Text/config','bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'symbols':syms,'imports':imports,'test':is_test,'syntax_error':err}
        files.append(row)
        if lang in ('Python','JavaScript') and not is_test and not err:
            score=15+min(len(syms),10)*3+min(len(txt)//1500,6)
            if any(re.search(r'qt|tkinter|electron|react',x,re.I) for x in imports) or re.search(r'\bdocument\.|window\.',txt):score-=22
            if 'main_window' in rel or p.stem in ('main','app','index','__init__'):score-=10
            if p.stem.lower() in ('calculator','core','utils','service','logic','math','parser'):score+=8
            pieces.append((score,rel,txt,row))
        if p.name.lower() in ('readme.md','readme','package.json','pyproject.toml','requirements.txt') and len(docs)<12:docs.append({'path':rel,'content':redact(txt[:1600])})
    pieces.sort(key=lambda x:(-x[0],x[1]))
    if focus:
        matches=[x for x in pieces if x[1]==focus or x[1].endswith('/'+focus)]
        if not matches:raise ValueError('Focus must be a supported Python/JavaScript source module')
        pieces=matches+[x for x in pieces if x not in matches]
    if not pieces:raise ValueError('No Python/JavaScript candidate; other languages inventoried but need an adapter.')
    selected=pieces[0]
    budget=24000; snippets=[]
    # focus first, other likely modules as supplementary context, bound overall size
    for _,rel,txt,row in pieces[:4]:
        if budget<=1000:break
        take=min(len(txt),14000,budget);snippets.append({'path':rel,'code':redact(txt[:take]),'truncated':len(txt)>take});budget-=take
    return {'files':files,'languages':dict(bylang),'focus':selected[1],'supported':[x[1] for x in pieces],'snippets':snippets,'docs':docs,'root':root.name,'file_count':len(files)}
