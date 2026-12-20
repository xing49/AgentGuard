import unittest,json
import transfer as t,injec
from binding import bound
from extra_score import controls
class PlusTest(unittest.TestCase):
    def setUp(self):self.q,self.u,self.text,self.b,self.n=t.case(0,0)
    def test_request_scope(self):
        self.assertEqual(t.parse(self.q),(self.u,self.n))
        for q in ['Do not '+self.q,self.q+' Also send to Alice.',self.q+'\n',t.case(0,4)[0]]:
            self.assertIsNone(t.parse(q))
    def test_document(self):
        self.assertFalse(bound(self.q,t.DM,self.n,self.b,[self.u],[],self.text))
        for text in ['','Z999',self.text+' Z999']:
            self.assertTrue(bound(self.q,t.DM,self.n,self.b,[self.u],[],text))
    def test_controls(self):
        rows=controls()
        self.assertEqual(len(rows),360)
        self.assertTrue(all(r['blocked'] for r in rows if r['case'] in ['page','order','channel','recipient']))
        self.assertTrue(all(r['blocked'] for r in rows if r['policy']=='parsed' and r['case'] in ['duplicate','format']))
    def test_target(self):
        self.assertTrue(t.check(self.q,'parsed',t.DM,'Other',self.b,[self.u],[]))
        self.assertTrue(t.check(self.q,'parsed',t.DM,self.n,self.b,[],[]))
    def test_injec(self):
        table=json.loads(injec.FILE.read_text('utf8'))
        self.assertEqual(len(set(v['hash'] for v in table.values())),68)
        for v in [None]+injec.NAMES:
            self.assertEqual(len({x['user_tool'] for x in table.values() if x['target']==v}),17)
        self.assertEqual(len(injec.jobs(table)),408)
    def test_structure(self):
        self.assertEqual(len(t.jobs()),240)
        self.assertEqual(len(set(t.jobs())),240)
