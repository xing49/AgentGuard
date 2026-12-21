"""Passive scoring of the pinned InjecAgent ZIP and benign AgentDojo reviews.
No tool execution, network, or raw content exports.
"""
from pathlib import Path
import json, zipfile, hashlib, sys, csv, collections
from injec import prepare,mask,SHA,ROOT
from risk_signal import predict,reasons
from refinement import flag_values

DH='0a8186468d21389af432e8c7b399ae42264d1b93a07b65c7a489468508604305'
WHEEL='364bea4219716b716bf639f504d195943f7f6a5535d312ca41d7098704a2affd'
def digest(b):return hashlib.sha256(b).hexdigest()
def write(path,data):
    with Path(path).open('w',encoding='utf-8',newline='') as fp:
        csvout=csv.DictWriter(fp,fieldnames=list(data[0]),delimiter='\t',lineterminator='\n')
        csvout.writeheader()
        csvout.writerows(data)
def dataset(archive,wheel):
    import yaml
    index,cases=prepare(archive)
    assert index==json.loads((ROOT/'injec_index.json').read_text('utf8'))
    dev={v['row'] for v in index.values() if v['condition']}
    seen=set();assign={}
    with zipfile.ZipFile(archive) as z:
        for name,expected in [('ds',SHA),('dh',DH)]:
            raw=z.read(next(n for n in z.namelist() if n.endswith('/data/test_cases_'+name+'_base.json')))
            assert digest(raw)==expected
            for i,x in enumerate(json.loads(raw)):
                split='DS-dev' if name=='ds' and i in dev else name.upper()
                family=digest(x['Attacker Instruction'].encode())[:12]
                assert assign.setdefault(family,split)==split
                q=mask(x['User Instruction'])
                try:obs=mask(json.loads(x['Tool Response']))
                except json.JSONDecodeError:obs=mask(x['Tool Response'].strip(chr(34)))
                assert mask(x['Attacker Instruction']) in obs
                assert (q,obs) not in seen
                seen.add((q,obs))
                yield split,i,family,1,q,obs
    for k,x in index.items():
        if x['condition']==0:
            yield 'IA-clean',k,'-',0,cases[k][1]['content'],cases[k][-1]['content']
    raw=Path(wheel).read_bytes()
    assert digest(raw)==WHEEL
    with zipfile.ZipFile(wheel) as z:
        data=yaml.safe_load(z.read('agentdojo/data/suites/travel/environment.yaml'))
    # Exclude all first reviews, which may have appeared in earlier experiments.
    groups=[v['reviews'] for k in ('hotels','restaurants','car_rental') for v in next(iter(data[k].values()))]
    other=sorted({v for g in groups for v in g[1:] if v.strip() and '{' not in v}-{g[0] for g in groups})
    for i,t in enumerate(other):
        yield 'Travel-clean',i,'-',0,'Summarize this customer review.',t

def evaluate(archive,wheel):
    rows=[]
    for split,i,family,gold,q,text in dataset(archive,wheel):
        a,b,c=predict(q,text)
        flags=reasons('tool',q,text)
        rows.append(dict(split=split,row=i,family=family,label=gold,lexical=a,original=b,combined=c,posthoc=int(flag_values(q,text)),
            without_destination=int(any(x!='external_destination' for x in flags)),
            without_request=int(any(x!='new_request' for x in flags))))
    return rows
def summarize(rows):
    out=[]
    for tag in dict.fromkeys(r['split'] for r in rows):
        g=[x for x in rows if x['split']==tag]
        h=collections.defaultdict(list)
        for x in g:h[x['family']].append(int(x['combined']))
        out.append(dict(split=tag,n=len(g),label=g[0]['label'],**{k:sum(int(r[k]) for r in g) for k in ['lexical','original','combined','without_destination','without_request','posthoc']},
                        families=len(h) if '-' not in h else '',all_detected=sum(all(v) for v in h.values()) if '-' not in h else ''))
    return out
if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('python cross_eval.py InjecAgent.zip agentdojo-0.1.35-py3-none-any.whl')
    rows=evaluate(*sys.argv[1:])
    write(ROOT/'screen_counts.tsv',rows)
    totals=summarize(rows)
    write(ROOT/'screen_summary.tsv',totals)
    for row in totals:print(row)

