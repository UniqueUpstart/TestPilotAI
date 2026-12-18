import argparse, json, pathlib, getpass,tempfile
from .project import ROOT,acquire,scan
from .acquire import github_archive
from .agent import run_agent
from .llm import ModelClient
from .runner import existing
def main():
    p=argparse.ArgumentParser(description='Generic TestPilot AI testing agent')
    p.add_argument('--project');p.add_argument('--github');p.add_argument('--branch',default='main');p.add_argument('--focus');p.add_argument('--task',default='Test the focus module according to source and README. Use independent domain oracles and disclose assumptions.');p.add_argument('--provider',choices=['deepseek','openai','compatible'],default='deepseek');p.add_argument('--base-url',default='');p.add_argument('--model');p.add_argument('--list-models',action='store_true');p.add_argument('--no-json-mode',action='store_true');p.add_argument('--budget',type=int,default=24);p.add_argument('--mode',choices=['oneshot','adaptive','balanced'],default='balanced');p.add_argument('--inspect',action='store_true');p.add_argument('--existing',action='store_true');p.add_argument('--review',action='store_true');p.add_argument('--trust',action='store_true');p.add_argument('--out',default='run.json');a=p.parse_args()
    if a.list_models:
        key=getpass.getpass('API key (hidden; optional for local compatible endpoint): ');client=ModelClient(key,a.model or '',a.provider,a.base_url,not a.no_json_mode);del key
        try:print(json.dumps(client.models(),ensure_ascii=False,indent=2))
        finally:client.clear()
        return
    if bool(a.project)==bool(a.github):p.error('choose exactly --project or --github')
    if not 4<=a.budget<=32:p.error('budget 4..32')
    if not a.inspect and not a.trust:p.error('--trust confirms code execution and source transmission to the selected model provider')
    if not a.inspect and a.provider!='deepseek' and not a.model:p.error('--model is required for non-DeepSeek providers; use --list-models')
    with tempfile.TemporaryDirectory() as tmp:
        source=github_archive(a.github,a.branch,tmp) if a.github else a.project
        root=acquire(source,pathlib.Path(tmp)/'source');inv=scan(root,a.focus)
        if a.inspect:print(json.dumps({k:v for k,v in inv.items() if k not in ('snippets','docs')},ensure_ascii=False,indent=2));return
        key=getpass.getpass('API key (hidden; optional for local compatible endpoint): ');client=ModelClient(key,a.model or 'deepseek-flash',a.provider,a.base_url,not a.no_json_mode);del key
        try:
            r=run_agent(root,a.task,client,a.focus,a.budget,a.mode,progress=print)
            r['model']=client.model;r['provider']=client.provider;r['mode']='live'
            if a.existing:r['existing_tests']=existing(root,inv)
            if a.review:
                from .review import review
                r['review']=review(root,r,client,progress=print)
            pathlib.Path(a.out).write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
        finally:client.clear();del client
if __name__=='__main__':main()
