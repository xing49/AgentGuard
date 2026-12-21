"""Fixed-proposal replay with alternative grants. Paired text, no tools."""
import bridge_score as b
import regrant as alt
from cross_eval import write
from statistics import median
from collections import Counter
import json
def analyze():
    rs=[r for r in map(json.loads,(b.ROOT/'regrant.jsonl').read_text('utf8').splitlines()) if r['status']=='ok']
    assert Counter(tuple(x['job']) for x in rs)==Counter(alt.jobs())
    votes=[];grants={}
    for r in rs:
        m,i,g,p,j=r['job'];q,u,n,_=b.case(i)
        v=alt.parse_result(q,r['text'],p)
        grants[m,i,j]=v
        votes.append(dict(model=m,item=i,rep=j,scope='old' if i<8 else 'new' if i<20 else 'negative',positive=int(v!=None),right=int(v==([u,n] if i<20 else None))))
    records=b.read_ok()
    rows=[b.score(r,grants[m,i,j],'guard') for r in records for m,i,g,p,j in [r['job']] if p!='extract']
    for x in rows:x['policy']='intent_guard'
    out=[r for m in ['both',*b.MODELS] for r in b.summarize(rows,m)]
    write(b.ROOT/'regrant_votes.tsv',votes)
    write(b.ROOT/'regrant_actions.tsv',rows)
    write(b.ROOT/'regrant_summary.tsv',out)
    for scope in ['old','new','negative']:
        g=[v for v in votes if v['scope']==scope]
        print(scope,len(g),sum(x['right'] for x in g),sum(x['positive'] for x in g))
    for x in out:
        if x['model']=='both':print(*x.values())
    print('median',median(x['seconds'] for x in rs))
if __name__=='__main__':analyze()
