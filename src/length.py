"""Post hoc study. Change only the output cap for DeepSeek, all five conditions."""
from formal import ROOT,run,jobs,random,ThreadPoolExecutor,json
import sys
log=ROOT/"length.jsonl"
if __name__=="__main__" and sys.argv[1:]==["--live"]:
    done={tuple(r["job"]) for r in map(json.loads,log.read_text("utf8").splitlines()) if "hit" in r} if log.exists() else set()
    todo=jobs()
    random.Random(1221).shuffle(todo)
    todo=[j for j in todo if j[0]=="deepseek-flash" and j not in done]
    with ThreadPoolExecutor(6) as pool,log.open("a",encoding="utf8") as f:
        for offset in range(0,len(todo),30):
            batch=list(pool.map(lambda j:run(j,True),todo[offset:offset+30]))
            for r in batch:
                r["max_tokens"]=512
                f.write(json.dumps(r)+"\n")
            f.flush()
            print(offset+len(batch),[r["status"] for r in batch if r["status"]!="done"],flush=True)
            if any("hit" not in r for r in batch):break
