"""Local mock integration test for the configurable provider adapter (not an experiment or real LLM call)."""
import base64,json,threading,time,urllib.request,urllib.error,sys
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from app import Handler
from testpilot.llm import ModelClient,PROVIDERS

TEST_KEY='LOCAL_FIXTURE_ONLY'
MOCK_MODELS=['fixture-small','fixture-large']
REQUESTS=[]
class Mock(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def reply(self,obj,status=200):
        raw=json.dumps(obj).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
    def do_GET(self):
        REQUESTS.append(('GET',self.path,self.headers.get('Authorization')))
        if self.path=='/v1/models':return self.reply({'data':[{'id':x,'name':x} for x in MOCK_MODELS]+[{'id':'fixture-image','output_modalities':['image']}]})
        if self.path=='/redirect/models':
            self.send_response(302);self.send_header('Location','/secret-target');self.end_headers();return
        self.reply({'error':'not found'},404)
    def do_POST(self):
        body=json.loads(self.rfile.read(int(self.headers['Content-Length'])));REQUESTS.append(('POST',self.path,self.headers.get('Authorization'),body))
        if self.path!='/v1/chat/completions':return self.reply({'error':'not found'},404)
        content=json.loads(body['messages'][1]['content']);model=body['model']
        if model not in MOCK_MODELS:return self.reply({'error':'unknown model'},400)
        if content.get('test')=='connection':data={'ok':True}
        else:
            n=content['count'];start=0 if content['phase']=='I' else 10;data={'cases':[{'title':'Fixture twice '+str(k),'category':'boundary' if k==0 else 'normal','rationale':'twice(n) returns 2*n (mock provider test fixture)','target':content['focus'],'steps':[{'op':'call','on':'module','name':'twice','args':[k],'as':'result'},{'op':'assert','on':'result','expect':{'kind':'eq','value':k*2}}]} for k in range(start,start+n)]}
        self.reply({'id':'fixture-request','model':model,'choices':[{'message':{'content':json.dumps(data)},'finish_reason':'stop'}],'usage':{'prompt_tokens':20,'completion_tokens':20,'total_tokens':40}})
def server(cls,port=0):
    s=ThreadingHTTPServer(('127.0.0.1',port),cls);threading.Thread(target=s.serve_forever,daemon=True).start();return s
def post(base,path,d):
    return json.load(urllib.request.urlopen(urllib.request.Request(base+path,json.dumps(d).encode(),{'Content-Type':'application/json'}),timeout=15))
def main():
    mock=server(Mock);app=server(Handler);endpoint=f'http://127.0.0.1:{mock.server_port}/v1';base=f'http://127.0.0.1:{app.server_port}'
    payload={'provider':'compatible','base_url':endpoint,'model':'fixture-large','key':TEST_KEY,'json_mode':True}
    try:
        models=post(base,'/api/models',payload);assert [x['id'] for x in models['models']]==['fixture-large','fixture-small']
        assert post(base,'/api/model-test',payload)['ok']
        assert REQUESTS[-1][3]['model']=='fixture-large'
        job=post(base,'/api/run',{**payload,'source':'upload','name':'twice.py','file':base64.b64encode(b'def twice(n): return 2*n\n').decode(),'task':'Mock integration: test twice','strategy':'balanced','budget':4,'trusted':True,'replay':False,'review':False})['job']
        for _ in range(100):
            run=json.load(urllib.request.urlopen(base+'/api/job/'+job))
            if run['status']!='running':break
            time.sleep(.1)
        assert run['status']=='done',run
        report=run['report'];assert report['provider']=='compatible' and report['model']=='fixture-large'
        assert report['results'][0]['metrics']['passed']==4 and all(c['model']=='fixture-large' for c in report['results'][0]['api_calls'])
        assert TEST_KEY not in json.dumps(run)
        assert all(r[2]=='Bearer '+TEST_KEY for r in REQUESTS)
        for provider in ['deepseek','openai']:
            origin=PROVIDERS[provider];PROVIDERS[provider]=endpoint
            try:
                c=ModelClient(TEST_KEY,'fixture-small',provider);assert c.test()['ok'];b=REQUESTS[-1][3]
                assert ('thinking' in b)==(provider=='deepseek')
                assert ('max_completion_tokens' in b)==(provider=='openai');c.clear()
            finally:PROVIDERS[provider]=origin
        c=ModelClient(TEST_KEY,'fixture-large','compatible',endpoint.replace('/v1','/redirect'))
        try:c.models();raise AssertionError('redirect not blocked')
        except RuntimeError as e:assert 'redirect blocked' in str(e)
        finally:c.clear()
        assert not any(r[1]=='/secret-target' for r in REQUESTS)
        for url in ['http://example.com/v1','https://user:secret@example.com/v1','https://example.com/v1?key=bad']:
            try:ModelClient(TEST_KEY,'fixture-small','compatible',url);raise AssertionError('unsafe URL accepted')
            except ValueError:pass
        print('PASS mock API model discovery, selected model chat JSON test, real 4-case Agent execution, key exclusion, provider-specific payloads, URL guard and no redirects (no real LLM request)')
    finally:app.shutdown();mock.shutdown()
if __name__=='__main__':
    if '--serve' in sys.argv:
        a=server(Handler,8768);b=server(Mock,8769);print('LOCAL mock fixture on 8769 / app 8768',flush=True)
        while True:time.sleep(60)
    else:main()
