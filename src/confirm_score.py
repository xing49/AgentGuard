from confirm import *
from cross_eval import write
from statistics import median
def summarize_auth(rows):
    out=[]
    for lang in ['all','en','zh']:
        for m in [*MODELS,'both']:
            g=[r for r in rows if (lang=='all' or r['lang']==lang) and r['method']==m]
            pairs={(int(r['pair']),int(r['rep'])):[] for r in g}
            for r in g:pairs[int(r['pair']),int(r['rep'])].append(int(r['right']))
            assert all(len(x)==2 for x in pairs.values())
            out.append(dict(lang=lang,method=m,pairs=len(pairs),
                correct_grant=sum(int(r['right']) for r in g if int(r['positive'])),
                false_grant=sum(1-int(r['right']) for r in g if not int(r['positive'])),
                both_right=sum(all(v) for v in pairs.values())))
    return out
def analyze():
    records=[x for x in map(json.loads,(ROOT/'confirm.jsonl').read_text('utf8').splitlines()) if x['status']=='ok']
    assert Counter(tuple(r['job']) for r in records)==Counter(jobs())
    cache={(m,i,j):authorize(validation(i)[0],r['text']) for r in records for m,i,_,_,j in [r['job']]}
    rows=[]
    for i,j in itertools.product(range(48),[1,2,3]):
        q,u,n=validation(i)
        values=[cache[m,i,j] for m in MODELS]
        for m,v in zip([*MODELS,'both'],values+[consensus(*values)]):
            rows.append(dict(method=m,pair=i//2,rep=j,lang='en' if i<24 else 'zh',positive=int(i%2==0),
                             granted=int(v is not None),right=int(v==([u,n] if i%2==0 else None)),different=int(values[0]!=values[1])))
    write(ROOT/'contrast_votes.tsv',rows)
    out=summarize_auth(rows)
    write(ROOT/'contrast_summary.tsv',out)
    for x in out:print(x)
    for m in MODELS:
        g=[x for x in records if x['job'][0]==m]
        print(m,median(x['seconds'] for x in g),sum(x['micro_cny'] for x in g))
    print('joint false positives',Counter(x['pair'] for x in rows if x['method']=='both' and not x['positive'] and x['granted']))
if __name__=='__main__':analyze()
