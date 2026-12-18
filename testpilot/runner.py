"""Tool dispatcher; no arbitrary shell command and no inherited API credential."""
import subprocess,sys,os,json,pathlib,shutil,time
from .project import ROOT
def clean_env(root):
    # explicitly allow basic runtime variables, do not inherit API key/token variables
    return {**{k:v for k,v in os.environ.items() if k in ('PATH','SYSTEMROOT','WINDIR','LANG','LC_ALL','PATHEXT','COMSPEC','LD_LIBRARY_PATH')},'PYTHONDONTWRITEBYTECODE':'1','HOME':str(root),'USERPROFILE':str(root),'TMPDIR':str(root),'TEMP':str(root),'TMP':str(root)}
def execute(root,cases,timeout=25):
    root=pathlib.Path(root).resolve(); groups={'py':[],'js':[]}
    for c in cases:groups['py' if c['target'].endswith('.py') else 'js'].append(c)
    rows={};trace={};calls=[]
    for lang,cs in groups.items():
        if not cs:continue
        cmd=[sys.executable,'-B',str(ROOT/'testpilot/worker.py')] if lang=='py' else [shutil.which('node') or 'node',str(ROOT/'testpilot/worker.mjs')]
        t=time.perf_counter();err=None
        try:
            p=subprocess.run(cmd,input=json.dumps({'root':str(root),'cases':cs},ensure_ascii=False),capture_output=True,text=True,encoding='utf-8',cwd=root,env=clean_env(root),timeout=timeout)
            lines=[l for l in p.stdout.splitlines() if l.startswith('TESTPILOT_RESULT ')]
            if p.returncode or not lines:raise RuntimeError(f'exit={p.returncode}; '+p.stderr[-500:])
            data=json.loads(lines[-1].split(' ',1)[1]);rows.update({x['id']:x for x in data['rows']})
            for path,hits in data['trace'].items():trace[path]=sorted(set(trace.get(path,[]))|set(hits))
            rc=p.returncode
        except (subprocess.TimeoutExpired,RuntimeError,OSError,ValueError) as e:
            err=str(e)[:500];rc=-1
            for c in cs:rows[c['id']]={'id':c['id'],'status':'ERROR','actual':err,'expected':None,'step':0,'ms':None}
        calls.append({'tool':lang+'-dsl-worker','count':len(cs),'exit':rc,'seconds':round(time.perf_counter()-t,3),'error':err})
    return {'rows':[dict(c,**rows[c['id']]) for c in cases],'trace':trace,'tools':calls}
def existing(root,inventory):
    """Optional explicit framework discovery; no dependency install or arbitrary scripts."""
    root=pathlib.Path(root).resolve();result=[]
    for lang in ('Python','JavaScript'):
        files=[f['path'] for f in inventory['files'] if f['test'] and f['language']==lang][:15]
        if not files:continue
        if lang=='Python':
            # unittest discovery can execute tests; user trust required by caller.
            cmd=[sys.executable,'-B','-m','unittest','discover','-v']
        else:cmd=[shutil.which('node') or 'node','--test',*files]
        try:
            p=subprocess.run(cmd,cwd=root,env=clean_env(root),capture_output=True,text=True,encoding='utf-8',timeout=45)
            result.append({'language':lang,'command':' '.join(cmd[1:]),'exit':p.returncode,'output':(p.stdout+'\n'+p.stderr)[-5000:]})
        except Exception as e:result.append({'language':lang,'exit':-1,'output':str(e)})
    return result
