"""Replay frozen online plans (no API key), validate both language runners and HTTP integration."""
import json,threading,urllib.request,urllib.error,base64,io,zipfile,time,tempfile,pathlib
from app import Handler,ThreadingHTTPServer,evidence
from testpilot.project import ROOT,acquire,scan
from testpilot.runner import execute,clean_env
from testpilot.schema import validate
def sig(rows):return [(c['id'],c['status'],c['actual'],c['step']) for c in rows]
for proj,name in [('calculator-source','experiment.json'),('inventory-js','cross_project.json')]:
    r=json.loads((ROOT/'results'/name).read_text())
    for x in r['results']:
        a=execute(ROOT/'examples'/proj,x['cases'])
        assert sig(a['rows'])==sig(x['cases']),(proj,x['strategy'])
        print('PASS replay',proj,x['strategy'],len(x['cases']))
# independent JS constructor - new generic operation added after original experiment
fixture={'title':'Invalid constructor quantity','category':'constructor','rationale':'README requires nonnegative integer','target':'inventory.cjs','steps':[{'op':'throws_new','class':'Stock','args':[-1],'error':'RangeError'}]}
c=validate({'cases':[fixture]},['inventory.cjs'],1,'J')
a=execute(ROOT/'examples/inventory-js',c);assert a['rows'][0]['status']=='PASS'
print('PASS JavaScript constructor exception repair')
bad={**fixture,'steps':[{'op':'shell','cmd':'echo no'}]}
try:validate({'cases':[bad]},['inventory.cjs'],1,'J');raise AssertionError('invalid op accepted')
except ValueError:pass
assert not any('KEY' in k or 'TOKEN' in k for k in clean_env(ROOT))
with tempfile.TemporaryDirectory() as t:
    z=pathlib.Path(t)/'fixture.zip'
    with zipfile.ZipFile(z,'w') as f:f.writestr('../evil.py','evil');f.writestr('proj/mathutil.py','def double(x): return x*2');f.writestr('proj/.env','SECRET_KEY=DO_NOT_EXPORT')
    dest=acquire(z,pathlib.Path(t)/'safe');assert not (pathlib.Path(t)/'evil.py').exists() and not list(dest.rglob('.env'));assert scan(dest)['focus']=='proj/mathutil.py'
print('PASS schema guard, credential-free worker environment, ZIP path and secret-file exclusion')
srv=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=srv.serve_forever,daemon=True).start();url='http://127.0.0.1:'+str(srv.server_port)
def get(path):return json.load(urllib.request.urlopen(url+path,timeout=10))
def post(path,d):
    return json.load(urllib.request.urlopen(urllib.request.Request(url+path,json.dumps(d).encode(),{'Content-Type':'application/json'}),timeout=15))
with urllib.request.urlopen(url+'/') as res:assert b'TestPilot AI' in res.read()
assert len(get('/api/evidence/calculator')['results'])==4
assert len(get('/api/evidence/calculator')['review']['repairs'])==8
assert post('/api/inspect',{'source':'calculator'})['focus'].endswith('python/calculator.py')
buf=io.BytesIO()
with zipfile.ZipFile(buf,'w') as z:z.writestr('testproj/sample.py','def triple(n): return n*3')
assert post('/api/inspect',{'source':'upload','name':'sample.zip','file':base64.b64encode(buf.getvalue()).decode()})['focus']=='testproj/sample.py'
try:post('/api/run',{'source':'calculator','replay':True,'strategy':'balanced'});raise AssertionError('untrusted accepted')
except urllib.error.HTTPError as e:assert e.code==400
j=post('/api/run',{'source':'calculator','replay':True,'strategy':'balanced','trusted':True})['job']
for i in range(100):
    job=get('/api/job/'+j)
    if job['status']!='running':break
    time.sleep(.15)
assert job['status']=='done',job
assert sig(job['report']['results'][0]['cases'])==sig(evidence('calculator')['results'][-1]['cases'])
srv.shutdown()
print('PASS HTTP home, evidence, review, inspect, ZIP, trust guard, replay job/poll')
