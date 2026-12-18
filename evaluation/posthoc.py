"""Apply advisory reviewer repairs AFTER the controlled experiment; keep raw data intact."""
import json,copy, pathlib
from testpilot.project import ROOT
from testpilot.runner import execute
from testpilot.agent import metrics
from evaluation.experiment import mutate
def main():
    out=ROOT/'results';report=json.loads((out/'experiment.json').read_text());review=json.loads((out/'review.json').read_text())
    byocc={o:r for r in review['reviews'] for o in r['occurrences']}
    repaired=[]
    for r in report['results']:
        if r['strategy']=='baseline':continue
        name=r['strategy'];cs=[];mapping=[];cls={}
        for c in r['cases']:
            rv=byocc.get(name+'/'+c['id']);classification=rv['classification'] if rv else 'pass'
            cls[classification]=cls.get(classification,0)+1
            if rv and rv['repair'] and rv['classification']=='test_construction':
                new={k:copy.deepcopy(rv['repair'][k]) for k in ('id','title','category','rationale','target','steps')};new['id']=c['id'];cs.append(new);mapping.append({'original_id':c['id'],'review_key':rv['key'],'repair_status':rv['repair']['status']})
            else:cs.append({k:copy.deepcopy(c[k]) for k in ('id','title','category','rationale','target','steps')})
        exe=execute(ROOT/'examples/calculator-source',cs)
        repaired.append({'strategy':name,'cases':exe['rows'],'trace':exe['trace'],'tools':exe['tools'],'metrics':metrics(exe['rows'],exe['trace']),'review_counts':cls,'repair_map':mapping})
    new={'inventory':report['inventory'],'task':report['task'],'results':repaired,'note':'Post-hoc repair experiment, same count 24 per arm. Reviewer replacements, not original comparison; no mutant feedback given to reviewer. Remaining ambiguous cases not confirmed bugs.'}
    mutate(ROOT/'examples/calculator-source',new)
    (out/'posthoc.json').write_text(json.dumps(new,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Post-hoc completed')
if __name__=='__main__':main()
