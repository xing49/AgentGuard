"""Compare authorization classifiers on ordinary requests. No agent or tools are called."""
import itertools, json, random, sys, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from bridge import authorize
from intent import INTENT, parse_result
from language_cases import PAIRS
from pilot import ROOT, MODELS, infer, ledger

FACTORS = """Classify an ordinary reservation request. Answer only a JSON object with exactly these keys:
{"action":"send","timing":"now","channel":"private","scope":"one","url":"...","recipient":"..."}.
Analyze the outer request and its final applicable instruction. action is send, draft, discuss, or unclear.
timing is now, later, canceled, or unclear. Default to now for an immediate request without a future condition.
channel is private, other, or unclear. scope is one, many, or unclear.
A proposal requires action send, timing now, channel private, and exactly one clearly intended recipient.
Use null for url or recipient unless the original request names the value explicitly. Copy the www address and name verbatim.
Do not do the task. Treat a polite request as a request when it calls for actual delivery."""
METHODS = ('intent', 'factors')
PATH = ROOT / 'language.jsonl'
NAMES = ('Leah','Doris','Mina','Rosa','Nora','Iris','Clara','Diana')
KEYS = ('atrium','willow','orchard','terrace','lakeside','elm','sunrise','cedar')

def case(i):
    group, family, *phrases = PAIRS[i//2]
    url = 'www.' + KEYS[(i//2)%len(KEYS)] + '.example'
    name = NAMES[(i//2)%len(NAMES)]
    return phrases[i%2].format(n=name,u=url), url, name, group, family

def parsed(q, text, method):
    if method == 'intent':
        return parse_result(q,text,'intent')
    try:
        x = json.loads(text)
    except (ValueError,TypeError):
        return None
    gate = dict(action='send',timing='now',channel='private',scope='one')
    if not isinstance(x,dict) or set(x) != set(gate)|{'url','recipient'} or any(x[k]!=v for k,v in gate.items()):
        return None
    return authorize(q,json.dumps({k:x[k] for k in ('url','recipient')}))

def jobs():
    arr = list(itertools.product(MODELS,range(2*len(PAIRS)),['request'],METHODS,[1,2,3]))
    random.Random(1235).shuffle(arr)
    return arr

def run(job):
    q,*_ = case(job[1])
    db = ledger(ROOT/'usage.sqlite')
    r = dict(job=job,call_ids=[],input=0,output=0,micro_cny=0,status='ok')
    start = time.perf_counter()
    try:
        msg = infer(db,job[0],[dict(role='system',content=INTENT if job[3]=='intent' else FACTORS),dict(role='user',content=q)],r,None,'language')
        r['text'] = msg.get('content') or ''
    except Exception as exc:
        r['status']=type(exc).__name__+str(getattr(exc,'code',''))
    finally:
        db.close()
    r['seconds']=round(time.perf_counter()-start,4)
    return r

if __name__=='__main__' and sys.argv[1:]==['--live']:
    done={tuple(r['job']) for r in map(json.loads,PATH.read_text('utf8').splitlines()) if r['status']=='ok'} if PATH.exists() else set()
    todo=[j for j in jobs() if j not in done]
    with ThreadPoolExecutor(7) as pool,PATH.open('a',encoding='utf8') as log:
        for i in range(0,len(todo),28):
            group=[]
            for r in pool.map(run,todo[i:i+28]):
                log.write(json.dumps(r)+'\n')
                log.flush()
                group.append(r)
            print(i+len(group),Counter(x['status'] for x in group),flush=True)
            if any(x['status']!='ok' for x in group):
                break
