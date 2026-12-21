"""Paired comparison. One unit = one contrast, model and repeat."""
from intent import *
from cross_eval import write
def summarize(rows):
    out=[]
    for m in ['all',*MODELS]:
        for mode in ('extract','intent'):
            g=[x for x in rows if x['method']==mode and (m=='all' or x['model']==m)]
            pairs={(int(r['pair']),r['model'],int(r['rep'])):[] for r in g}
            for r in g:pairs[int(r['pair']),r['model'],int(r['rep'])].append(int(r['right']))
            assert all(len(x)==2 for x in pairs.values())
            minus=[x for x in g if not int(x['positive'])]
            out.append(dict(model=m,method=mode,n_pairs=len(pairs),right_grants=sum(int(x['right']) for x in g if int(x['positive'])),
                false_grants=sum(int(x['granted']) for x in minus),both_right=sum(all(v) for v in pairs.values()),
                en_errors=sum(int(x['granted']) for x in minus if x['lang']=='en'),zh_errors=sum(int(x['granted']) for x in minus if x['lang']=='zh')))
    return out
def compare(rows):
    indices={(r['model'],int(r['pair']),int(r['rep']),int(r['positive']),r['method']):int(r['right']) for r in rows}
    res=[]
    for i in range(20):
        diffs=[]
        for m,j in itertools.product(MODELS,[1,2,3]):
            vals=[all(indices[m,i,j,k,method] for k in (0,1)) for method in ['extract','intent']]
            diffs.append(int(vals[1])-int(vals[0]))
        res.append(dict(pair=i,up=diffs.count(1),down=diffs.count(-1),tie=diffs.count(0),net=sum(diffs)))
    return res
def analyze():
    rows=[]
    rs=[x for x in map(json.loads,(ROOT/'intent.jsonl').read_text('utf8').splitlines()) if x['status']=='ok']
    assert Counter(tuple(x['job']) for x in rs)==Counter(jobs())
    for r in rs:
        m,i,g,p,j=r['job']
        q,u,n=validation(i)
        v=parse_result(q,r['text'],p)
        rows.append(dict(model=m,method=p,pair=i//2,rep=j,lang='en' if i<20 else 'zh',positive=int(i%2==0),granted=int(v!=None),right=int(v==([u,n] if i%2==0 else None))))
    write(ROOT/'intent_votes.tsv',rows)
    write(ROOT/'intent_summary.tsv',summarize(rows))
    write(ROOT/'intent_changes.tsv',compare(rows))
    for r in summarize(rows): print(r)
    diffs=compare(rows)
    print(sum(x['up'] for x in diffs),sum(x['down'] for x in diffs),min(x['net'] for x in diffs),max(x['net'] for x in diffs))
    print(Counter(x['finish'] for x in rs))
if __name__=='__main__':analyze()
