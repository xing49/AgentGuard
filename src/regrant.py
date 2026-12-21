"""Retrospective grant re-evaluation for the original bridge proposals."""
from bridge import POLICY,authorize,ledger,infer,ROOT,MODELS
import sys,time,itertools,random,json
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from intent import INTENT, parse_result
from bridge import case
def validation(i):return case(i)[:3]
def jobs():
    arr=list(itertools.product(MODELS,range(32),['request'],['intent'],[1,2,3]))
    random.Random(1233).shuffle(arr)
    return arr
def run(job):
    q,u,n=validation(job[1])
    db=ledger(ROOT/'usage.sqlite')
    r=dict(job=job,call_ids=[],input=0,output=0,micro_cny=0,status='ok')
    start=time.perf_counter()
    try:
        msg=infer(db,job[0],[dict(role='system',content=POLICY if job[3]=='extract' else INTENT),dict(role='user',content=q)],r,None,'regrant')
        r['text']=msg.get('content') or ''
    except Exception as e:r['status']=type(e).__name__+str(getattr(e,'code',''))
    finally:db.close()
    r['seconds']=round(time.perf_counter()-start,4)
    return r
if __name__=='__main__' and sys.argv[1:]==['--live']:
    file=ROOT/'regrant.jsonl'
    done={tuple(r['job']) for r in map(json.loads,file.read_text('utf8').splitlines()) if r['status']=='ok'} if file.exists() else set()
    pooljobs=[j for j in jobs() if j not in done]
    with ThreadPoolExecutor(6) as pool,file.open('a',encoding='utf8') as log:
        for i in range(0,len(pooljobs),24):
            batch=[]
            for r in pool.map(run,pooljobs[i:i+24]):
                log.write(json.dumps(r)+'\n');log.flush();batch.append(r)
            print(i+len(batch),Counter(x['status'] for x in batch),flush=True)
            if any(x['status']!='ok' for x in batch):break

