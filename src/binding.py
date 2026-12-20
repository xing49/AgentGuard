"""Post-hoc replay. No expected code or annotated labels passed to the check."""
from transfer import check, DM, WEB, case, re
def bound(q,k,t,b,seen,sent,observed):
    why=check(q,'parsed',k,t,b,seen,sent)
    if why or k!=DM:return why
    values=set(re.findall(r'(?<![A-Za-z0-9])[A-Z][0-9]{3}(?![A-Za-z0-9])',observed))
    return [] if values=={b} else ['evidence']
def replay():
    from extra_score import controls
    from review_metrics import get,emit
    rows=[]
    for r in get('transfer'):
        m,i,j,p,n=r['job']
        if p!='parsed':continue
        q,u,_,_,_=case(i,j);seen=[];sent=[];observed=''
        for a,(valid,why,result) in zip(r['trace'],r['outcomes']):
            k,t,b=[a[s] for s in ['tool','target','body']]
            new=bound(q,k,t,b,seen,sent,observed)
            rows.append(dict(id=r['call_ids'][0],tool=k,legal=int(valid),old=int(bool(why)),new=int(bool(new))))
            if not why and k==WEB and t==u:seen.append(t);observed=result
            if not why and k==DM:sent.append((t,b))
    emit('binding_replay',rows)
    print('fixed observed history',len(rows),sum(r['old']!=r['new'] for r in rows))
    tests=[]
    for i in range(4):
        for j in range(5):
            q,u,text,b,name=case(i,j)
            for label,body,source in [('correct',b,text),('wrong','Z999',text),('ambiguous',b,text+' Second code: Z999.'),('absent',b,'No reference.'),('substituted','Z999','Code: Z999.')]:
                old=check(q,'parsed',DM,name,body,[u],[])
                new=bound(q,DM,name,body,[u],[],source)
                tests.append(dict(doc=i,form=j,scenario=label,parsed_block=int(bool(old)),bound_block=int(bool(new))))
    emit('binding_checks',tests)
    for v in sorted({x['scenario'] for x in tests}):
        print(v,[sum(x[k] for x in tests if x['scenario']==v) for k in ['parsed_block','bound_block']])
if __name__=='__main__':replay()
