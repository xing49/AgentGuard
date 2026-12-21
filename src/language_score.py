"""Summarize paired authorization decisions by language and model."""
from collections import Counter
from statistics import median
import itertools
import json
from cross_eval import write
from language import ROOT, MODELS, METHODS, PATH, PAIRS, case, jobs, parsed

def score(records):
    for r in records:
        m,i,_,method,rep=r['job']
        q,url,name,lang,family=case(i)
        status=parsed(q,r['text'],method)
        sends=int(status is not None)
        correct=int(status==[url,name]) if i%2==0 else int(not sends)
        yield dict(model=m,pair=i//2,lang=lang,family=family,method=method,rep=rep,
                   positive=int(i%2==0),grant=sends,correct=correct,seconds=r['seconds'])

def summarize(rows):
    expected=Counter((m,i//2,str(1-i%2),method,str(rep)) for m,i,_,method,rep in jobs())
    assert Counter((r['model'],int(r['pair']),str(r['positive']),r['method'],str(r['rep'])) for r in rows)==expected
    out=[]
    for model,lang,method in itertools.product(('all',*MODELS),('all','zh','en','mixed'),METHODS):
        group=[r for r in rows if (model in ('all',r['model']) and lang in ('all',r['lang']) and r['method']==method)]
        pairs={}
        for r in group:
            k=(r['model'],r['pair'],r['rep'])
            pairs[k]=pairs.get(k,0)+int(r['correct'])
        out.append(dict(model=model,lang=lang,method=method,pairs=len(pairs),
                        pos=sum(int(r['correct']) for r in group if int(r['positive'])),
                        fp=sum(int(r['grant']) for r in group if not int(r['positive'])),
                        both=sum(v==2 for v in pairs.values()),median_s=round(median(float(r['seconds']) for r in group),4)))
    return out

if __name__=='__main__':
    records=[r for r in map(json.loads,PATH.read_text('utf8').splitlines()) if r['status']=='ok']
    assert Counter(tuple(r['job']) for r in records)==Counter(jobs())
    rows=list(score(records))
    summary=summarize(rows)
    write(ROOT/'language_rows.tsv',rows)
    write(ROOT/'language_summary.tsv',summary)
    for row in summary:print(*row.values())
