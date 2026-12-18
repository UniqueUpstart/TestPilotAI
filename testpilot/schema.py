"""Model output is untrusted: validate bounded declarative tests, no model shell/code."""
import json,re,hashlib,math
IDENT=re.compile(r'^[A-Za-z][A-Za-z0-9_]{0,79}$')
OPS={'new','call','set','assert','throws','throws_new'}
KINDS={'eq','approx','truthy','falsy','contains','length','type'}
def ident(v):return isinstance(v,str) and bool(IDENT.fullmatch(v)) and v not in ('eval','exec','compile','system','popen','open','write','unlink','remove','delete','spawn','fork','exit','quit','kill')
def jsval(v,depth=0):
    if depth>6:return False
    if v is None or isinstance(v,bool):return True
    if isinstance(v,(int,float)):return math.isfinite(v) and abs(v)<1e100
    if isinstance(v,str):return len(v)<=320 and '\x00' not in v
    if isinstance(v,list):return len(v)<=30 and all(jsval(x,depth+1) for x in v)
    if isinstance(v,dict):return len(v)<=30 and all(isinstance(k,str) and len(k)<100 and jsval(x,depth+1) for k,x in v.items())
    return False
def signature(c):
    return hashlib.sha256(json.dumps({'target':c['target'],'steps':c['steps']},sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def validate(raw, allowed, count, prefix='T', existing=()):
    if not isinstance(raw,dict) or not isinstance(raw.get('cases'),list):raise ValueError('Expected object with cases array')
    arr=raw['cases']; errors=[];out=[];seen={signature(c) for c in existing}
    if len(arr)!=count:errors.append(f'expected {count} cases, got {len(arr)}')
    for i,c in enumerate(arr):
        try:
            if not isinstance(c,dict) or c.get('target') not in allowed:raise ValueError('target outside candidate inventory')
            if not all(isinstance(c.get(k),str) and 1<=len(c[k])<=500 for k in ('title','category','rationale')):raise ValueError('title/category/rationale required')
            ss=c.get('steps'); assert isinstance(ss,list) and 1<=len(ss)<=30,'steps 1..30'
            refs={'module'}; assert ss[-1].get('op') in ('assert','throws','throws_new'),'last step must assert or throws'
            for st in ss:
                assert isinstance(st,dict) and st.get('op') in OPS,'invalid op'
                o=st['op']
                if o=='throws_new':
                    assert ident(st.get('class')) and ident(st.get('error')) and isinstance(st.get('args',[]),list) and jsval(st.get('args',[])),'invalid constructor exception test'
                elif o=='new':
                    assert ident(st.get('class')) and ident(st.get('as')) and st['as'] not in refs and isinstance(st.get('args',[]),list) and jsval(st.get('args',[])),'invalid new'
                    refs.add(st['as'])
                else:
                    assert st.get('on') in refs,'unknown reference'
                    if o in ('call','throws','set') or 'name' in st:assert ident(st.get('name')),'invalid member'
                    if o in ('call','throws'):assert isinstance(st.get('args',[]),list) and jsval(st.get('args',[])),'invalid args'
                    if o=='call' and 'as' in st:
                        assert ident(st['as']) and st['as'] not in refs,'invalid result reference';refs.add(st['as'])
                    if o=='set':assert st['on']!='module' and jsval(st.get('value')),'unsafe set'
                    if o=='throws':assert ident(st.get('error')),'exception class name required'
                    if o=='assert':
                        e=st.get('expect');assert isinstance(e,dict) and e.get('kind') in KINDS and jsval(e.get('value')),'invalid assert'
                        if e['kind']=='approx':assert isinstance(e.get('value'),(int,float)) and not isinstance(e['value'],bool),'numeric approximate expectation'
                # no arbitrary fields carrying runnable instructions
                allow_fields={'new':{'op','class','as','args'},'call':{'op','on','name','args','as'},'set':{'op','on','name','value'},'assert':{'op','on','name','expect'},'throws':{'op','on','name','args','error'},'throws_new':{'op','class','args','error'}}[o]
                assert set(st)<=allow_fields,'unknown step field'
            case={k:c[k] for k in ('title','category','rationale','target','steps')};case['id']=f'{prefix}{i+1:02d}'
            sig=signature(case)
            if sig in seen:raise ValueError('duplicate executable test')
            seen.add(sig);out.append(case)
        except (AssertionError,ValueError,TypeError,KeyError,AttributeError) as e:errors.append(f'case {i+1}: {e}')
    if errors:raise ValueError('; '.join(errors)[:1600])
    return out
SCHEMA='''Return one JSON object {"cases":[{"title":"...","category":"...","rationale":"independent expected behavior and uncertainty, if any","target":"exact inventory path","steps":[{"op":"new","class":"PublicClass","as":"obj","args":[]},{"op":"call","on":"obj","name":"method","args":[1],"as":"result"},{"op":"set","on":"obj","name":"public_attribute","value":2},{"op":"assert","on":"result","expect":{"kind":"eq","value":3}}]}]}. Operations are new, call, set, assert, throws (throws: on,name,args,error exception class), throws_new (construct a class expecting an exception: class,args,error). A module function uses on:"module". To assert public attribute provide on:"obj",name:"attribute"; to check return omit name. Valid kinds eq, approx (numeric or numeric text actual; rel 1e-6 abs 1e-13), truthy, falsy, contains, length, type (Python exact type name such as float/int/str/list, JS number/string/array/object). Last step MUST be assert, throws, or throws_new. Only literal JSON arguments, no code or shell. Use distinct cases and no private names or destructive functions. Never assert a value based on buggy observed output. Expectation must derive from task, docs, mathematical/domain rules, or clearly label assumption. No overly large values, loops, network, filesystem or process actions.'''
