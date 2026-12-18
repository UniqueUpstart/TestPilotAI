"""Frozen experiment protocol. The evaluator, not the live Agent, knows mutant edits."""
import argparse, getpass, pathlib, tempfile, json, csv, sys, os, time, traceback, math, shutil
from testpilot.project import acquire,scan,ROOT
from testpilot.agent import compare,run_agent
from testpilot.llm import DeepSeek
from testpilot.runner import execute
from testpilot.schema import validate
from evaluation.previous_baseline import baseline
from evaluation.mutations import MUTANTS
TASK="""Test the selected scientific calculator core using math and user-facing calculator behavior as independently specified oracle. Supported functions: arithmetic + - × ÷ and powers, precedence and parentheses, scientific functions sin/cos/tan, log/ln/sqrt/factorial/abs; DEG/RAD modes, pi and e constants, invalid math displays an error, decimal/large/small numeric display, clear/delete/continuous operations. Test normal, boundary, invalid, and state interaction. Use actual Calculator public methods for UI-like sequences and calculate for display; evaluate_expression for pure expression if useful. Avoid arbitrary Python expressions and expensive operations; no security probing. Scientific notation entered directly is an assumption unless it follows from previously formatted output; tangent singularity handling may be ambiguous, label it. Use independent mathematical expectations, not the source implementation. Test focus only. """
def base_cases(target):
    rows=[]
    method={'num':'input_number','op':'input_operator','calc':'calculate','clear':'clear_all','entry':'clear_entry','delete':'delete_last','toggle':'toggle_mode','func':'input_function','const':'input_constant'}
    for c in baseline:
        steps=[{'op':'new','class':'Calculator','as':'c','args':[]}]
        if c['mode']=='rad':steps.append({'op':'call','on':'c','name':'toggle_mode','args':[]})
        if 'expr' in c:steps.extend([{'op':'set','on':'c','name':'current','value':c['expr']},{'op':'call','on':'c','name':'calculate','args':[]}])
        else:steps.extend({'op':'call','on':'c','name':method[a[0]],'args':a[1:]} for a in c['actions'])
        steps.append({'op':'assert','on':'c','name':'current','expect':{'kind':'approx' if isinstance(c['expected'],(float,int)) else 'eq','value':c['expected']}})
        rows.append({'title':c['id']+' '+(c.get('expr') or str(c.get('actions'))),'category':c['group'],'target':target,'rationale':'Fixed EP/BVA independent mathematical or standard calculator state oracle.','steps':steps})
    return validate({'cases':rows},[target],24,prefix='T')
def mutate(root,report):
    target=report['inventory']['focus'];path=pathlib.Path(root)/target;source=path.read_text(encoding='utf-8-sig')
    for r in report['results']:
        r['mutants']=[]
        orig={c['id']:c['status'] for c in r['cases']}
        for mid,desc,old,new in MUTANTS:
            if mid=='M04':r['mutants'].append({'id':mid,'description':desc,'status':'EXCLUDED','witness':[]});continue
            if old not in source:raise ValueError('Mutation anchor missing: '+mid)
            with tempfile.TemporaryDirectory(dir=ROOT/'tmp') as t:
                clone=pathlib.Path(t)/'project';shutil.copytree(root,clone)
                (clone/target).write_text(source.replace(old,new,1),encoding='utf-8')
                out=execute(clone,r['cases'])
                witnesses=[c['id'] for c in out['rows'] if orig[c['id']]=='PASS' and c['status']=='FAIL']
                errors=[c['id'] for c in out['rows'] if orig[c['id']]=='PASS' and c['status']=='ERROR']
                r['mutants'].append({'id':mid,'description':desc,'status':'KILLED' if witnesses else 'SURVIVED','witness':witnesses,'mutant_errors':errors})
        m=r['metrics'];m['killed']=sum(x['status']=='KILLED' for x in r['mutants']);m['eligible']=sum(x['status']!='EXCLUDED' for x in r['mutants'])
        print('MUTATION',r['strategy'],m,flush=True)
def save(report,out):
    out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=True)
    (out/'experiment.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    with open(out/'cases.csv','w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['strategy','id','title','category','target','steps','expected','actual','status','ms'])
        for r in report['results']:
            for c in r['cases']:w.writerow([r['strategy'],c['id'],c['title'],c['category'],c['target'],json.dumps(c['steps'],ensure_ascii=False),json.dumps(c['expected'],ensure_ascii=False),json.dumps(c['actual'],ensure_ascii=False),c['status'],c['ms']])
    with open(out/'mutants.csv','w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['strategy','id','description','status','witness','errors'])
        for r in report['results']:
            for m in r.get('mutants',[]):w.writerow([r['strategy'],m['id'],m['description'],m['status'],','.join(m['witness']),','.join(m.get('mutant_errors',[]))])
def main():
    p=argparse.ArgumentParser();p.add_argument('--archive',required=True);p.add_argument('--model',default='deepseek-flash');p.add_argument('--out',default=str(ROOT/'results'));a=p.parse_args()
    key=getpass.getpass('DeepSeek API key (hidden, not stored): ');client=DeepSeek(key,a.model);del key
    (ROOT/'tmp').mkdir(exist_ok=True);out=pathlib.Path(a.out)
    try:
        project=ROOT/'examples/calculator-source'
        if not project.exists():acquire(a.archive,project)
        inv=scan(project);focus=inv['focus'];print('Project focus:',focus,'languages:',inv['languages'],flush=True)
        assert focus.endswith('/python/calculator.py') or focus=='python/calculator.py',focus
        report=compare(project,TASK,client,base_cases(focus),focus,budget=24,progress=lambda s:print(s,flush=True),checkpoint=lambda r:save(r,out))
        report['experiment_environment']=f'Python {sys.version.split()[0]} / {sys.platform}'
        report['model']=a.model;save(report,out)
        mutate(project,report);save(report,out)
        # second unrelated project with generic engine, same planner/runner, no calculator-specific adapter.
        js=run_agent(ROOT/'examples/inventory-js','Test the inventory/checkout API according to README contract. Probe boundary discounts, numeric rounding, invalid items, stock state. Use CommonJS exported functions/classes. No external side effects.',client,budget=12,mode='balanced',progress=lambda s:print('JS',s,flush=True))
        (out/'cross_project.json').write_text(json.dumps(js,ensure_ascii=False,indent=2),encoding='utf-8')
        (out/'api_usage.json').write_text(json.dumps(client.calls,ensure_ascii=False,indent=2),encoding='utf-8')
        print('COMPLETED online experiment and cross-project verification',flush=True)
    finally:client.clear();del client
if __name__=='__main__':main()
