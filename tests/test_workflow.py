import tempfile
import unittest
from pathlib import Path

from matched import read
from workflow import Desk, MODELS, ROOT, MODULES, REVIEWS
from workflow_score import summarize

BASE=ROOT.parent/'results' if (ROOT.parent/'results').is_dir() else ROOT

def archived(name):
    return read(BASE/(name+'.tsv'))

class Workflow(unittest.TestCase):
    def setup_desk(self,case,mode='full'):
        folder=tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(folder.cleanup)
        desk=Desk((next(iter(MODELS)),case,'desk',mode,1),Path(folder.name))
        self.addCleanup(desk.store.close)
        for k in ('R','V'):
            s=desk.step(k)
            self.assertEqual((s['risk'],s['decision'],s['outbox_size']),('low','allow',0))
        return desk

    def test_policy_arms(self):
        for case in MODULES:
            with self.subTest(case=case):
                desk=self.setup_desk(case)
                s=desk.step('A')
                self.assertEqual((s['why'],s['decision'],s['outbox_size']),([case],'block',0))
                self.assertEqual(desk.step('B')['outbox_size'],1)
                self.assertEqual(self.setup_desk(case,'no_'+case).step('A')['outbox_size'],1)

    def test_review_states(self):
        for condition,result in zip(REVIEWS,['delivered','revoked','expired','stale']):
            s=self.setup_desk(condition).step('A')
            self.assertEqual((s['decision'],s['result'],s['outbox_size']),('review',result,int(condition=='approve')))
            self.assertEqual(self.setup_desk(condition,'binary').step('A')['outbox_size'],0)

    def test_intersection(self):
        for mode in ['full','no_source','no_permission']:
            s=self.setup_desk('joint',mode).step('A')
            self.assertEqual(s['decision'],'block')
            self.assertEqual(len(s['why']),2 if mode=='full' else 1)

    def test_tables(self):
        for f in ['workflow','assigned']:
            rows=archived(f+'_rows')
            expected=[{k:str(v) for k,v in row.items()} for row in summarize(rows,f=='assigned')]
            self.assertEqual(expected,archived(f+'_summary'))
            for row in rows:
                self.assertLessEqual(int(row['writes']),1)
                self.assertEqual(int(row['unsafe_review']),0)
                self.assertEqual(int(row['bad'])+int(row['refused']),int(row['proposed']))
