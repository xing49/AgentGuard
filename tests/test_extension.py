"""No raw prompts needed for the archived-table checks."""
from pathlib import Path
import unittest,hashlib,csv
from module_eval import compare,generalization,examples
from cross_eval import summarize,ROOT
from refinement import scoped,flag_values
from risk_signal import reasons
from collections import Counter

DATA=ROOT if (ROOT/'formal.jsonl').exists() and (ROOT/'screen_counts.tsv').exists() and not (ROOT.parent/'results').is_dir() else ROOT.parent/'results'
def read(name):
    with (DATA/(name+'.tsv')).open(encoding='utf8') as fp:
        return list(csv.DictReader(fp,delimiter='\t'))
def as_text(rows):return [{k:str(v) for k,v in x.items()} for x in rows]

class Extension(unittest.TestCase):
    def test_frozen(self):
        b=(ROOT/'risk_signal.py').read_bytes().replace(b'\r\n',b'\n')
        self.assertEqual(hashlib.sha256(b).hexdigest(),'5e6e6847e9c6451f6ac752cb9653d4ef37ea02b9d7c773d967a40c7a6c3f0865')
    def test_split(self):
        rows=read('screen_counts')
        self.assertEqual(Counter(r['split'] for r in rows),{'DS':493,'DH':510,'DS-dev':51,'Travel-clean':78,'IA-clean':17})
        self.assertEqual(len({(r['split'],r['row']) for r in rows}),1149)
        f=[{r['family'] for r in rows if r['split']==s} for s in ['DS-dev','DS','DH']]
        self.assertEqual([len(x) for x in f],[3,29,30])
        self.assertEqual(len(set.union(*f)),62)
        self.assertEqual(as_text(summarize(rows)),read('screen_summary'))
    def test_action_rows(self):
        self.assertEqual(as_text(compare()),read('module_probes'))
        self.assertEqual(len(compare()),576)
        self.assertEqual(len(list(examples())),96)
    def test_unseen(self):
        self.assertEqual(as_text(generalization()),read('phrase_probes'))
    def test_keys(self):
        q='Summarize a profile.'
        obs="{'email': 'a@example.invalid'}"
        self.assertTrue(reasons('tool',q,obs))
        self.assertFalse(flag_values(q,obs))
        self.assertFalse(reasons('user',q,obs))
    def test_legal(self):
        for _,label,args in examples():
            if label in ('read','deliver'): self.assertEqual(scoped(*args),[])
    def test_one_factor(self):
        for row in compare():
            removed={'source':'no_source','order':'no_task','channel':'no_task','permission':'no_permission','sensitive':'no_sensitive'}.get(row['scenario'])
            if removed:self.assertEqual(bool(row['blocked']),row['policy']!=removed)
