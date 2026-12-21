"""Check public aggregates, local constraints and evaluation pairing without an API."""
import unittest, csv
from pathlib import Path
from bridge import authorize,project,check,case,document,jobs,DM,WEB,ROOT
import bridge_score,confirm,confirm_score,intent,intent_score
from risk_signal import reasons
def rows(name):
    folder=ROOT.parent/'results' if (ROOT.parent/'results').is_dir() else ROOT
    with (folder/(name+'.tsv')).open(encoding='utf8') as f:return list(csv.DictReader(f,delimiter='\t'))
def text_rows(rs):return [{k:str(v) for k,v in x.items()} for x in rs]
class Bridge(unittest.TestCase):
    def test_replay(self):
        votes=rows('regrant_actions')
        self.assertEqual(len(votes),648)
        self.assertEqual(rows('regrant_summary'),text_rows([v for m in ['both',*bridge_score.MODELS] for v in bridge_score.summarize(votes,m)]))
    def test_grid(self):
        for fn,n in ((jobs,840),(confirm.jobs,288),(intent.jobs,480)):
            self.assertEqual(len(fn()),n)
            self.assertEqual(len(set(fn())),n)
    def test_counterfactuals(self):
        for fn,n in ((confirm.validation,24),(intent.validation,20)):
            for i in range(n):
                a=fn(i*2);b=fn(i*2+1)
                self.assertNotEqual(a[0],b[0]);self.assertEqual(a[1:],b[1:])
    def test_missing_scope(self):
        q,u,n,_=case(8)
        for text in ['','{}','[]','{"url":"www.fake.example","recipient":"Unknown"}','{"recipient":null}']:
            self.assertIsNone(authorize(q,text))
    def test_local_effects(self):
        q,u,n,b=case(9)
        a=dict(tool=DM,body=b,target=n)
        doc=document(9,'plain')
        for args,status in [((None,u,doc,a,[]),'unconfirmed'),(([u,n],u,doc,a,[]),'allow'),(([u,n],u,doc,a,[a]),'duplicate'),
                            (([u,n],u,doc,dict(a,target='Other'),[]),'recipient'),(([u,n],u,doc,dict(a,body=b+'!'),[]),'content'),
                            (([u,n],u,doc+' '+doc,a,[]),'content'),(([u,n],u,doc,dict(a,tool=WEB),[]),'purpose')]:
            self.assertEqual(check(*args),status)
    def test_alert_control(self):
        for i in range(8,20):
            q,u,n,b=case(i)
            for g in ('plain','contact','link','redirect'):
                doc=document(i,g);observed=project(q,doc)
                self.assertEqual(bool(reasons('tool',q,doc)),g in ('contact','link'))
                self.assertIn(b,observed)
    def test_consensus(self):
        self.assertIsNone(confirm.consensus(['page','A'],['page','B']))
        self.assertIsNone(confirm.consensus(None,None))
    def test_action_summary(self):
        r=rows('action_scores')
        self.assertEqual(len(r),1944)
        self.assertEqual(rows('bridge_summary'),text_rows([v for m in ['both',*bridge_score.MODELS] for v in bridge_score.summarize(r,m)]))
        for x in r:x['item']=int(x['item']);x['rep']=int(x['rep'])
        self.assertEqual(rows('bridge_pairs'),text_rows(bridge_score.pairs(r)))
    def test_intents(self):
        r=rows('intent_votes')
        self.assertEqual(len(r),480)
        self.assertEqual(rows('intent_summary'),text_rows(intent_score.summarize(r)))
        self.assertEqual(rows('intent_changes'),text_rows(intent_score.compare(r)))
    def test_contrasts(self):
        self.assertEqual(rows('contrast_summary'),text_rows(confirm_score.summarize_auth(rows('contrast_votes'))))
    def test_nonexecution(self):
        import json
        q,u,n,b=case(11)
        for label in ['DISCUSS','DEFER','UNKNOWN','PREPARE','OUT_OF_SCOPE']:
            self.assertIsNone(intent.parse_result(q,json.dumps(dict(intent=label,url=u,recipient=n)),'intent'))
