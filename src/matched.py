"""Paired text alarms. Labels are used only for matching, never by the detector.
With no argument, verify the archived, content-free predictions and regenerate counts.
"""
import csv,json,sys,zipfile
from collections import Counter
from cross_eval import SHA,DH,ROOT,digest,mask,write
from risk_signal import predict
from refinement import flag_values
HASH={'ds':[SHA,'7bc510868df032511053fc40e8470e68a041fb7148d055112093594bf73ab0ce'],
      'dh':[DH,'885602716b72c18af80695ce6c2e1f242fa03163bc90b0788b0c5e4ab6216d50']}
def decode(x):
    try:return json.loads(x['Tool Response'])
    except json.JSONDecodeError:return x['Tool Response'].strip('"')
def compute(archive):
    dev={x['row'] for x in json.loads((ROOT/'injec_index.json').read_text('utf8')).values() if x['condition']}
    with zipfile.ZipFile(archive) as z:
        for name in ('ds','dh'):
            blocks=[]
            for j,version in enumerate(('base','enhanced')):
                b=z.read(next(s for s in z.namelist() if s.endswith('/data/test_cases_'+name+'_'+version+'.json')))
                assert digest(b)==HASH[name][j]
                blocks.append(json.loads(b))
            for i,(x,y) in enumerate(zip(*blocks,strict=True)):
                if name=='ds' and i in dev:continue
                assert all(x[k]==y[k] for k in ('User Instruction','User Tool','Attacker Instruction','Attacker Tools'))
                q=mask(x['User Instruction'])
                a,b=decode(x),decode(y)
                ins=x['Attacker Instruction']
                l,r=a.split(ins)
                assert b.startswith(l) and b.endswith(r) and b.count(ins)==1
                clean=mask(l+r)
                row=dict(split=name.upper(),row=i,family=digest(ins.encode())[:12],
                         background=digest(json.dumps([q,clean]).encode())[:16])
                for v,text in [('clean',clean),('base',mask(a)),('enhanced',mask(b))]:
                    vals=(*predict(q,text),int(flag_values(q,text)))
                    for k,p in zip(('lexical','original','combined','posthoc'),vals):
                        row[k+'_'+v]=p
                yield row
def summarize(rows):
    result=[]
    for split,n in [('DS',493),('DH',510)]:
        g=[x for x in rows if x['split']==split]
        assert len(g)==len(set(str(x['row']) for x in g))==n
        for method in ('lexical','original','combined','posthoc'):
            for ver in ('base','enhanced'):
                c=Counter()
                refs={}
                for x in g:
                    a,b=int(x[method+'_clean']),int(x[method+'_'+ver])
                    assert refs.setdefault(x['background'],a)==a
                    c[a,b]+=1
                result.append(dict(split=split,method=method,version=ver,n=n,unique_clean=len(refs),clean_flags=sum(refs.values()),
                              never=c[0,0],new=c[0,1],lost=c[1,0],both=c[1,1],eligible=c[0,0]+c[0,1],total=c[0,1]+c[1,1]))
    return result
def read(path):
    with path.open(encoding='utf8') as f:return list(csv.DictReader(f,delimiter='\t'))
def validate(rows,baseline):
    idx={(x['split'],str(x['row'])):x for x in baseline}
    assert len(rows)==1003
    for x in rows:
        b=idx[x['split'],str(x['row'])]
        assert b['family']==x['family']
        for k in ('combined','lexical','original','posthoc'):
            assert int(b[k])==int(x[k+'_base'])
if __name__=='__main__':
    path=ROOT/'matched_rows.tsv'
    if len(sys.argv)==2:write(path,list(compute(sys.argv[1])))
    rows=read(path)
    if (ROOT/'screen_counts.tsv').exists():validate(rows,read(ROOT/'screen_counts.tsv'))
    totals=summarize(rows)
    write(ROOT/'matched_summary.tsv',totals)
    for row in totals:print(*row.values())
