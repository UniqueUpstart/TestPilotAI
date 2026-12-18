"""Python adapter: execute DSL in a fresh subprocess, only imported trusted SUT."""
import sys,json,pathlib,importlib.util,importlib,math,time,inspect,traceback
from collections import defaultdict
def val(v):
    try:json.dumps(v,allow_nan=False);return v
    except (TypeError,ValueError,OverflowError):return repr(v)[:600]
def match(a,e):
    k=e['kind'];v=e.get('value')
    if k=='eq':return a==v
    if k=='approx':
        try:return math.isclose(float(a),float(v),rel_tol=1e-6,abs_tol=1e-13)
        except (TypeError,ValueError,OverflowError):return False
    if k=='truthy':return bool(a)
    if k=='falsy':return not bool(a)
    if k=='contains':return v in a
    if k=='length':return len(a)==v
    if k=='type':return type(a).__name__==v
    return False
def load(p):
    parent=p.parent; parts=[p.stem]
    while (parent/'__init__.py').is_file():
        parts.insert(0,parent.name);parent=parent.parent
    sys.path.insert(0,str(parent))
    if len(parts)>1:return importlib.import_module('.'.join(parts))
    spec=importlib.util.spec_from_file_location('_testpilot_sut_'+p.stem,p);m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);return m
def main():
    payload=json.load(sys.stdin);root=pathlib.Path(payload['root']).resolve();paths={str((root/c['target']).resolve()) for c in payload['cases']}
    hits=defaultdict(set)
    def trace(frame,event,arg):
        if event=='line':
            f=frame.f_code.co_filename
            if f in paths:hits[f].add(frame.f_lineno)
        return trace
    rows=[]
    for case in payload['cases']:
        t=time.perf_counter();actual=None;expect=None;where=0
        try:
            sys.settrace(trace);mod=load((root/case['target']).resolve());refs={'module':mod}
            status='PASS'
            for i,s in enumerate(case['steps']):
                where=i+1;op=s['op']
                if op=='new':refs[s['as']]=getattr(mod,s['class'])(*s.get('args',[]))
                elif op=='set':setattr(refs[s['on']],s['name'],s['value'])
                elif op=='call':
                    result=getattr(refs[s['on']],s['name'])(*s.get('args',[]))
                    if inspect.isawaitable(result):
                        import asyncio;result=asyncio.run(result)
                    if 'as' in s:refs[s['as']]=result
                elif op=='assert':
                    actual=getattr(refs[s['on']],s['name']) if 'name' in s else refs[s['on']];expect=s['expect']
                    if not match(actual,expect):status='FAIL';break
                elif op in ('throws','throws_new'):
                    expect={'kind':'exception','value':s['error']}
                    try:
                        (getattr(mod,s['class']) if op=='throws_new' else getattr(refs[s['on']],s['name']))(*s.get('args',[]));actual='no exception'
                    except Exception as e:actual=type(e).__name__
                    if actual!=s['error']:status='FAIL';break
            actual=val(actual)
        except Exception as e:status='ERROR';actual=type(e).__name__+': '+str(e)[:400]
        finally:sys.settrace(None)
        rows.append({'id':case['id'],'status':status,'actual':actual,'expected':expect,'step':where,'ms':round((time.perf_counter()-t)*1000,3)})
    # framing allows project stdout to be ignored by controller
    print('\nTESTPILOT_RESULT '+json.dumps({'rows':rows,'trace':{str(pathlib.Path(k).relative_to(root)):sorted(v) for k,v in hits.items()}},ensure_ascii=False,default=str))
if __name__=='__main__':main()
