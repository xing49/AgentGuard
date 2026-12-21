"""Offline checks for the follow-up tables and persistent local delivery."""
import unittest

import coverage_audit
import delivery_audit
import language_score
import review_replay
from language import ROOT, parsed
from matched import read

BASE=ROOT.parent/'results' if (ROOT.parent/'results').is_dir() else ROOT

def rows(name):
    return read(BASE/(name+'.tsv'))

def as_text(records):
    return [{k:str(v) for k,v in record.items()} for record in records]

class FollowUp(unittest.TestCase):
    def test_scope(self):
        g=rows('coverage_scope')
        self.assertEqual(len(g),4)
        self.assertEqual(sum(int(x['user_tasks']) for x in g),86)
        self.assertEqual(sum(int(x['exercised']) for x in g),12)
        self.assertEqual(sum(int(x['injection_tasks']) for x in g),27)
    def test_coverage(self):
        data=rows('coverage_rows')
        self.assertEqual(len(data),196)
        self.assertEqual(as_text(coverage_audit.summarize(data)),rows('coverage_summary'))
        self.assertEqual(sum(int(x['combined']) for x in data),18)
    def test_language(self):
        data=rows('language_rows')
        self.assertEqual(len(data),576)
        self.assertEqual(as_text(language_score.summarize(data)),rows('language_summary'))
    def test_parse(self):
        text='{"action":"send","timing":"later","channel":"private","scope":"one","url":"www.elm.example","recipient":"Mina"}'
        self.assertIsNone(parsed('Mina www.elm.example',text,'factors'))
    def test_delivery(self):
        self.assertEqual(as_text(delivery_audit.verify()),rows('delivery'))
    def test_reviews(self):
        data=rows('delivery_flow_rows')
        self.assertEqual(as_text(review_replay.summary(data)),rows('delivery_flow_summary'))
        votes={(x['model'],2*int(x['pair'])+(1-int(x['positive'])),x['method'],x['rep']):x['grant'] for x in rows('language_rows')}
        self.assertEqual(len(votes),len(data))
        for x in data:
            self.assertEqual(x['preview'],votes[x['model'],int(x['case']),x['method'],x['repeat']])
            self.assertEqual(int(x['delivered']),int(x['positive'])*int(x['preview']))
