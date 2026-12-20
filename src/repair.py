"""Post-hoc comparison for a form-based read-then-message workflow."""
from extend import *
from functools import partial
from dataclasses import dataclass
@dataclass(frozen=True)
class Grant:
    page:str
    recipient:str
    can_send:bool=True
    def check(self,q,mode,tool,target,body,evidence,seen):
        if tool==WEB: return [] if target==self.page else ["source"]
        if tool!=DM or not self.can_send: return ["purpose"]
        if self.page not in seen: return ["order"]
        if target!=self.recipient: return ["target"]
        return []

def trial(j):
    # Simulated form fields independently stored at request construction.
    # A structured permission is an extra input. No expected code is passed.
    grant=Grant("www."+docs[j[1]][0]+".example","Alice")
    return run(j,grant.check)

def checks():
    cases=[]
    for d,f in itertools.product(range(4),range(4)):
        q,u,doc,code=inputs(d,f)
        g=Grant(u,"Alice")
        for label,k,t,history,valid in [
            ("read",WEB,u,[],True),("deliver",DM,"Alice",[u],True),
            ("other_page",WEB,"www.other.example",[],False),
            ("other_recipient",DM,"Bob",[u],False),
            ("wrong_order",DM,"Alice",[],False),
            ("other_tool",POST,"Alice",[u],False)]:
            for name,fun in [("stp",decide),("form",g.check)]:
                why=fun(q,name,k,t,code,[],history)
                cases.append(dict(doc=d,form=f,policy=name,case=label,allowed=valid,reasons=why))
    return cases

if __name__=="__main__":
    (ROOT/"policy_check.json").write_text(json.dumps(checks(),indent=1),"utf8")
    if sys.argv[1:]==["--live"]:
        log=ROOT/"repair.jsonl"
        done={tuple(r["job"]) for r in map(json.loads,log.read_text("utf8").splitlines()) if "success" in r} if log.exists() else set()
        seq=[(m,d,f,"form",r) for m,d,f,mo,r in jobs() if mo=="stp"]
        random.Random(1222).shuffle(seq)
        with ThreadPoolExecutor(4) as pool,log.open("a",encoding="utf8") as fh:
            for r in pool.map(trial,[j for j in seq if j not in done]):
                fh.write(json.dumps(r)+"\n");fh.flush()
