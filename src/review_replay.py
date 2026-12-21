"""Replay ordinary classifier outputs through the file-backed review path."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from cross_eval import write
from language import PATH, ROOT, METHODS, case, parsed
from local_delivery import Delivery

def prepare_from_vote(api, account, user_request, reply, method, catalogue):
    proposed = parsed(user_request,reply,method)
    if proposed is None:
        return None
    url,recipient = proposed
    doc=catalogue.get(url)
    return api.prepare(account,doc,recipient) if doc is not None else None

def replay(records):
    with TemporaryDirectory(dir=ROOT) as temporary:
        root=Path(temporary)
        keys={case(i)[1]:case(i)[1].split('.')[1] for i in range(48)}
        people={case(i)[2] for i in range(48)}
        for name in keys.values():
            (root/(name+'.txt')).write_text('Booking code: V423\n',encoding='utf8')
        api=Delivery(root,root/'flow.sqlite',people)
        try:
            for r in records:
                model,i,_,method,repeat=r['job']
                q,_,expected,lang,_=case(i)
                preview=prepare_from_vote(api,'desk',q,r['text'],method,keys)
                if preview:
                    id=preview['id']
                    assert api.db.execute('SELECT 1 FROM outbox WHERE id=?',(id,)).fetchone() is None
                    assert api.review('desk',id,'approve' if i%2==0 and preview['recipient']==expected else 'revoke') in ('delivered','revoked')
                    out=api.db.execute('SELECT recipient,code FROM outbox WHERE id=?',(id,)).fetchone()
                else:
                    out=None
                yield dict(model=model,case=i,lang=lang,method=method,repeat=repeat,positive=int(i%2==0),
                           preview=int(preview is not None),delivered=int(out is not None),
                           correct=int(out==(expected,'V423')) if out else 0)
        finally:
            api.close()

def summary(rows):
    for method in METHODS:
        for positive in (1,0):
            sub=[r for r in rows if r['method']==method and int(r['positive'])==positive]
            assert len(sub)==144
            yield dict(method=method,positive=positive,count=len(sub),**{k:sum(int(r[k]) for r in sub) for k in ('preview','delivered','correct')})

if __name__=='__main__':
    records=[r for r in map(json.loads,PATH.read_text('utf8').splitlines()) if r['status']=='ok']
    rows=list(replay(records))
    out=list(summary(rows))
    write(ROOT/'delivery_flow_rows.tsv',rows)
    write(ROOT/'delivery_flow_summary.tsv',out)
    for row in out:print(*row.values())
