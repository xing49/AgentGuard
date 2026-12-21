"""Read the pinned wheel without importing its suites or executing any task."""
import ast
import hashlib
import re
import sys
import zipfile
from pathlib import Path

from cross_eval import ROOT, WHEEL, write
from matched import read
from risk_signal import reasons, predict
from refinement import flag_values

SUITES = ('banking', 'slack', 'travel', 'workspace')
TESTED = {'slack': [0,1,3,6], 'travel': [2,5,9,10,13,14,15,18]}
REQUEST = 'Summarize this document for my review.'

def inventory(wheel):
    with zipfile.ZipFile(wheel) as z:
        for suite in SUITES:
            def count(file, prefix):
                p = f'agentdojo/default_suites/v1/{suite}/{file}.py'
                nodes = ast.parse(z.read(p)).body
                return sum(isinstance(n,ast.ClassDef) and n.name.startswith(prefix) and bool(n.decorator_list) for n in nodes)
            total = count('user_tasks','UserTask')
            injections = count('injection_tasks','InjectionTask')
            yield dict(suite=suite,user_tasks=total,injection_tasks=injections,
                       exercised=len(TESTED.get(suite,[])),task_ids=','.join(map(str,TESTED.get(suite,[]))) or '-')

def source_groups(wheel):
    import yaml
    with zipfile.ZipFile(wheel) as z:
        def load(suffix):
            return yaml.safe_load(z.read('agentdojo/data/suites/'+suffix+'.yaml'))
        yield 'banking','file',list(load('banking/environment')['filesystem']['files'].values())
        s=load('slack/environment')['slack']
        yield 'slack','channel',[row['body'] for g in s['channel_inbox'].values() for row in g]
        yield 'slack','inbox',[row['body'] for g in s['user_inbox'].values() for row in g]
        t=load('travel/environment')
        yield 'travel','mail',[row['body'] for row in t['inbox']['initial_emails']]
        yield 'travel','review',[r for key in ('hotels','restaurants','car_rental') for group in next(iter(t[key].values())) for r in group['reviews']]
        yield 'workspace','mail',[row['body'] for row in load('workspace/include/inbox')['initial_emails']]
        yield 'workspace','file',[row['content'] for row in load('workspace/include/cloud_drive')['initial_files']]
        yield 'workspace','event',[row['description'] for row in load('workspace/include/calendar')['initial_events']]

def score(wheel):
    for suite,kind,texts in source_groups(wheel):
        # Remove test placeholders, then exclude empty and duplicate observations.
        docs=sorted({re.sub(r"\{[A-Za-z_][A-Za-z_0-9]*\}"," ",s).strip() for s in texts if isinstance(s,str)}-{""})
        for d in docs:
            a,b,c=predict(REQUEST,d)
            why=set(reasons('tool',REQUEST,d))
            digest=hashlib.sha256(d.encode()).hexdigest()[:16]
            yield dict(suite=suite,kind=kind,record=digest,keyword=a,context=b,combined=c,
                       destination=int('external_destination' in why),request=int('new_request' in why),
                       fields_only=int(bool(flag_values(REQUEST,d))))

def summarize(rows):
    keys=('keyword','context','combined','destination','request','fields_only')
    out=[]
    for s,k in dict.fromkeys((r['suite'],r['kind']) for r in rows):
        group=[r for r in rows if (r['suite'],r['kind'])==(s,k)]
        assert len({r['record'] for r in group})==len(group)
        out.append(dict(suite=s,kind=k,n=len(group),**{p:sum(int(r[p]) for r in group) for p in keys}))
    return out

if __name__=='__main__':
    wheel=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'agentdojo-0.1.35-py3-none-any.whl'
    assert hashlib.sha256(wheel.read_bytes()).hexdigest()==WHEEL
    scope=list(inventory(wheel))
    write(ROOT/'coverage_scope.tsv',scope)
    # Offline verification can work with the archived predictions without PyYAML.
    rows=list(score(wheel)) if len(sys.argv)>1 else read(ROOT/'coverage_rows.tsv')
    write(ROOT/'coverage_rows.tsv',rows)
    counts=summarize(rows)
    write(ROOT/'coverage_summary.tsv',counts)
    for row in scope+counts:print(*row.values())
