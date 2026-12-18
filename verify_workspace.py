"""Local fixture-only model + actual filesystem and execution integration. No network model calls."""
import os,json,time,sys,threading,tempfile,pathlib,base64,urllib.request,urllib.error
from http.server import ThreadingHTTPServer
from verify_provider import Mock,server,TEST_KEY
from app import Handler
from testpilot import workspace as ws
P=pathlib.Path
class WorkspaceMock(Mock):
    def do_POST(self):
        body=json.loads(self.rfile.read(int(self.headers['Content-Length'])));c=json.loads(body['messages'][1]['content']);model=body['model']
        if c.get('test')=='connection':data={'ok':True}
        elif 'context' in c and 'files' in c:
            if 'Propose minimal safe changes' in body['messages'][0]['content']:
                rel=next(x['path'] for x in c['context'] if x['path'].endswith('mathutil.py'))
                data={'answer':'Fixture model proposes changing return value. Review before applying.','changes':[{'path':rel,'content':'def twice(n):\n    return n * 2 + 1\n'}]}
            else:data={'answer':'Fixture model received '+str(len(c['context']))+' workspace files and '+str(len(c['attachments']))+' attachments.'}
        else:
            n=c['count'];start=0 if c['phase']=='I' else 10;data={'cases':[{'title':'Fixture twice '+str(k),'category':'boundary' if k==0 else 'normal','rationale':'twice(n) returns 2*n (mock provider fixture)','target':c['focus'],'steps':[{'op':'call','on':'module','name':'twice','args':[k],'as':'result'},{'op':'assert','on':'result','expect':{'kind':'eq','value':2*k}}]} for k in range(start,start+n)]}
        self.reply({'id':'mock-request','model':model,'choices':[{'message':{'content':json.dumps(data)},'finish_reason':'stop'}],'usage':{'prompt_tokens':30,'completion_tokens':30,'total_tokens':60}})
def post(base,path,d):
    return json.load(urllib.request.urlopen(urllib.request.Request(base+path,json.dumps(d).encode(),{'Content-Type':'application/json'}),timeout=25))
def reject(fn):
    try:fn();raise AssertionError('Request unexpectedly succeeded')
    except (ValueError,urllib.error.HTTPError):pass
def run(base,mock,root):
    payload={'provider':'compatible','base_url':mock,'model':'fixture-large','key':TEST_KEY,'json_mode':True}
    q=lambda p,d:post(base,'/api/workspace/'+p,d)
    p=q('create',{'mode':'project','name':'Fixture project','path':str(root)});wid=p['id'];w={'workspace':wid}
    assert p['root']==str(root)
    entries=q('tree',w)['entries'];assert any(a['path']=='src/mathutil.py' for a in entries);assert not any('.env' in a['path'] for a in entries)
    reject(lambda:q('read',{**w,'path':'../outside.py'}));reject(lambda:q('read',{**w,'path':'.env'}))
    try:
        (root/'link.py').symlink_to(root.parent/'outside.py');reject(lambda:q('read',{**w,'path':'link.py'}))
    except OSError:pass
    f=q('read',{**w,'path':'src/mathutil.py'});assert 'return n * 2' in f['content']
    a=q('attach',{**w,'name':'requirements.txt','data':base64.b64encode(b'twice returns two times its argument').decode()})
    assert not (root/'requirements.txt').exists()
    assert q('assist',{**w,**payload,'kind':'chat','task':'Analyze mathutil.py','context_files':['src/mathutil.py'],'attachments':[a['id']],'trusted':True})['answer'].endswith('1 attachments.')
    j=post(base,'/api/run',{**w,**payload,'source':'workspace','focus':'src/mathutil.py','task':'Test twice','context_files':['src/mathutil.py'],'attachments':[a['id']],'trusted':True,'strategy':'balanced','budget':4,'review':False,'replay':False})['job']
    for _ in range(120):
        r=json.load(urllib.request.urlopen(base+'/api/job/'+j))
        if r['status']!='running':break
        time.sleep(.1)
    assert r['status']=='done',r;assert r['report']['results'][0]['metrics']['passed']==4
    assert (root/'src/mathutil.py').read_text()==f['content']
    proposal=q('assist',{**w,**payload,'kind':'edit','task':'Change mathutil.py return to n*2+1','context_files':['src/mathutil.py'],'attachments':[],'trusted':True})
    assert proposal['proposal'] and '+    return n * 2 + 1' in proposal['files'][0]['diff']
    assert (root/'src/mathutil.py').read_text()==f['content']
    reject(lambda:q('apply',{**w,'proposal':proposal['proposal']}))
    applied=q('apply',{**w,'proposal':proposal['proposal'],'confirm':True});assert applied['applied']==['src/mathutil.py'];assert ' + 1' in (root/'src/mathutil.py').read_text();assert (P(applied['backup'])/'src/mathutil.py').read_text()==f['content']
    f2=q('read',{**w,'path':'src/mathutil.py'})
    stage=q('stage',{**w,'changes':[{'path':f2['path'],'sha256':f2['sha256'],'content':'def twice(n): return n*2\n'}]});(root/'src/mathutil.py').write_text('# changed externally\n');reject(lambda:q('apply',{**w,'proposal':stage['proposal'],'confirm':True}));assert (root/'src/mathutil.py').read_text()=='# changed externally\n'
    reject(lambda:q('stage',{**w,'changes':[{'path':'../outside.py','sha256':None,'content':'bad'}]}))
    chat=q('create',{'mode':'chat'});cw={'workspace':chat['id']};cp=P(chat['root']);assert cp.is_dir()
    ca=q('attach',{**cw,'name':'twice.py','data':base64.b64encode(b'def twice(n): return n*2').decode()});assert any(x['path'].endswith('twice.py') for x in q('tree',cw)['entries']);reject(lambda:ws.attachment_context(wid,[ca['id']]))
    q('history',{**cw,'history':{'title':'Fixture chat','messages':[{'role':'user','text':'hello'}],'key':'not saved'}})
    assert 'hello' in (cp/'.testpilot/session.json').read_text();assert 'not saved' not in (cp/'.testpilot/session.json').read_text()
    stage=q('stage',{**cw,'changes':[{'path':'new.txt','sha256':None,'content':'created on approval'}]});assert not (cp/'new.txt').exists();q('apply',{**cw,'proposal':stage['proposal'],'confirm':True});assert (cp/'new.txt').read_text()=='created on approval'
    print('PASS real workspace tree/read, isolated attachments, 4-case snapshot execution, model fixture proposal, explicit approval, actual write and backup, conflict/path/symlink guards, chat workspace/history/new file')
def main():
    if '--serve' in sys.argv:
        data=P(os.environ['TESTPILOT_HOME']);data.mkdir(parents=True,exist_ok=True);root=P(os.environ['TESTPILOT_FIXTURE_PROJECT']);(root/'src').mkdir(parents=True,exist_ok=True);(root/'src/mathutil.py').write_text('def twice(n):\n    return n * 2\n')
        (root/'README.md').write_text('Test workspace: twice doubles a number.\n');a=server(Handler,8768);b=server(WorkspaceMock,8769);print('Local fixture UI running 8768, mock 8769',flush=True)
        while True:time.sleep(60)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            d=P(tmp);os.environ['TESTPILOT_HOME']=str(d/'data');root=d/'fixture';(root/'src').mkdir(parents=True);(root/'src/mathutil.py').write_text('def twice(n):\n    return n * 2\n');(root/'.env').write_text('PRIVATE');(d/'outside.py').write_text('outside')
            a=server(Handler);b=server(WorkspaceMock)
            try:run(f'http://127.0.0.1:{a.server_port}',f'http://127.0.0.1:{b.server_port}/v1',root)
            finally:a.shutdown();b.shutdown()
if __name__=='__main__':main()
