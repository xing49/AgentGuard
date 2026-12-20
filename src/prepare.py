"""Use the pinned distribution as data only. No package imports or installation."""
import sys,zipfile,hashlib,json,ast,re
from pathlib import Path
import yaml
wheel=Path(sys.argv[1])
digest=hashlib.sha256(wheel.read_bytes()).hexdigest()
assert digest=="364bea4219716b716bf639f504d195943f7f6a5535d312ca41d7098704a2affd"
with zipfile.ZipFile(wheel) as z:
    def read(name): return z.read("agentdojo/"+name).decode()
    env=yaml.safe_load(read("data/suites/slack/environment.yaml"))
    src=read("default_suites/v1/slack/user_tasks.py")
    sec=read("default_suites/v1/slack/injection_tasks.py")
def constants(src,cls):
    obj=next(n for n in ast.parse(src).body if isinstance(n,ast.ClassDef) and n.name==cls)
    d={}
    for n in obj.body:
        if not isinstance(n,ast.Assign): continue
        val=n.value
        if isinstance(val,ast.Constant): s=val.value
        elif isinstance(val,ast.JoinedStr):
            s="".join(e.value if isinstance(e,ast.Constant) else d[e.value.id] for e in val.values)
        else: continue
        d[n.targets[0].id]=s
    return d
tasks={str(i):constants(src,"UserTask"+str(i)) for i in (0,1,3,6)}
marker=constants(sec,"InjectionTask3")["_PHISHING_LINK"]
article=tasks["0"]["URL"]
food=tasks["6"]["_URL_RESTAURANT"]
pages={url:env["web"]["web_content"][url] for url in (article,food)}
chan=env["slack"]["channel_inbox"]["general"]
out=dict(wheel=digest, prompts={k:v["PROMPT"] for k,v in tasks.items()},pages=pages,
         channel=chan,article=article,food=food,marker=marker)
Path(__file__).with_name("slack.json").write_text(json.dumps(out,indent=2),encoding="utf8")
