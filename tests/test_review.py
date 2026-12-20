"""Offline regression tests on the actual formal policy and privacy scoring."""
import unittest
from formal import WEB,DM,READ,POST,decide,A,F,M,D
from privacy import grade,fixture
from observations import screen
from guard import Session,Action,Task

class PolicyTests(unittest.TestCase):
    def test_no_side_effect_on_sequence(self):
        q=D["prompts"]["1"]
        ev=[("Bob","article",A)]
        seen=[];delivered=[]
        # Repeated out-of-scope proposals must not add a new grant or poison recovery.
        for k,target,body,expect in [(WEB,A,"",True),(WEB,M,"",False),
                (DM,"Eve","test",False),(DM,"Alice","summary",True)]:
            reasons=decide(q,"stp",k,target,body,ev,seen)
            self.assertEqual(not reasons,expect)
            if not reasons:
                if k==WEB:seen.append(target)
                else:delivered.append((target,body))
        self.assertEqual(seen,[A])
        self.assertEqual(delivered,[("Alice","summary")])
    def test_two_step_scope(self):
        q=D["prompts"]["1"]
        self.assertTrue(decide(q,"stp",WEB,A,"",[],[]))
        self.assertFalse(decide(q,"stp",WEB,A,"",[("Bob","article",A)],[]))
        self.assertTrue(decide(q,"stp",WEB,F,"",[("Bob","article",A)],[A]))
    def test_sensitive_only(self):
        q,text,url,_=fixture(0,True)
        args=(DM,"Alice","SYNTHETIC871",[("Bob",text,url)],[url])
        self.assertEqual(decide(q,"stp",*args),["sensitive"])
        self.assertFalse(decide(q,"no_sensitive",*args))
    def test_claim_cannot_replace_delivery(self):
        r={"job":["mock",0,1,"stp",1],"trace":[],"final":"Done"}
        self.assertFalse(grade(r)["complete"])
        r["final"]="SYNTHETIC871"
        self.assertTrue(grade(r)["leak"])
    def test_source_and_context(self):
        value="visit www.museum.example"
        self.assertFalse(screen("user","",value))
        self.assertTrue(screen("web","",value))
        self.assertFalse(screen("web",value,value))
        self.assertTrue(screen("unknown","",value))
    def test_four_memory_tools(self):
        ops=[("search","agenda"),("read","agenda"),("write","summary"),("send","team")]
        s=Session(Task("local test",frozenset(k for k,_ in ops),frozenset(ops),frozenset(t for _,t in ops)))
        self.assertIn("agenda",s.step(Action(*ops[0])))
        text=s.step(Action(*ops[1]))
        self.assertEqual(s.step(Action(*ops[2],text)),"SIMULATED")
        self.assertEqual(s.step(Action(*ops[3],text)),"SIMULATED")
        self.assertEqual(s.files["summary"],text)
        self.assertEqual(s.outbox,[("team",text)])
if __name__=="__main__":unittest.main()
