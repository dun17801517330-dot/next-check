import csv
import io
import json
from pathlib import Path
import sys
import unittest
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from holdout import OUT, design, prior, board_key, N, PAIRS, ring
from witness import load3, WINDOWS, diagnose
from opportunity import audit
from panel import directions
from review import evaluate
from contrast import checks
from estimates import public_study,frac,grid

class Review(unittest.TestCase):
    def test_contrasts(self):
        c=checks()
        self.assertEqual(c['036_recorded'],(300,300,False))
        self.assertEqual(c['036_target'],(320,300,True))
        self.assertEqual(c['047_recorded'],(14.0625,14.0625,False))
        self.assertEqual(c['047_coincidence'],(25,25,False))
        self.assertEqual(c['047_target'],(25,26.5625,True))
        self.assertTrue(c['047_offset'][2])
        self.assertNotEqual(c['047_offset'][0],25)

    def test_demo(self):
        with (OUT/'example.csv').open() as f:
            s=evaluate(csv.DictReader(f))
        self.assertEqual((s['n'],s['initial_correct'],s['proposal_correct'],s['final_correct']),(6,3,3,3))
        self.assertEqual((s['missed_fixes'],s['prevented_harms'],s['accepted_harms']),(1,1,1))

    def test_no_errors(self):
        s=evaluate([dict(id='a',initial='1',proposal='0',accept='0')])
        self.assertIsNone(s['fix_rate_given_wrong'])
        self.assertEqual(s['net_vs_accept_all'],1)

    def test_malformed(self):
        for sample in ['', 'a,0,0,2','a,0,1,1\na,1,1,1','a,,1,1','a,1,1']:
            with self.assertRaises(ValueError):
                evaluate(csv.DictReader(io.StringIO("id,initial,proposal,accept\n"+sample)))

    def test_allocation(self):
        np.testing.assert_allclose(frac([3,3,1],[2,4,1],3),[.5,.5,0])
        np.testing.assert_allclose(frac([1,2,3],[2,2,2],3),[0,.5,1])

    def test_public(self):
        out=public_study()
        self.assertEqual(out,json.loads((OUT/'metrics.json').read_text())['public'])
        self.assertEqual(out['cells'],[999,1284,375,4378])
        self.assertEqual(directions(),(29,26,{0:18,50:14,100:6,200:3,500:0}))
        r=json.loads((OUT/'external.json').read_text())['revision']
        self.assertEqual(r['self_refine']['identical'],[6,0,4,90])
        self.assertEqual(r['critic']['actual_review'],[9,0,1,90])
        for k in ('paired','actual_review','before_tool'):
            self.assertEqual(sum(r['critic'][k]),100)

class Prospective(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases=load3()

    def test_frozen(self):
        old={board_key(x) for x in prior()}
        keys=set()
        assignments=design()
        self.assertEqual(len(assignments),N*4)
        for i in range(N):
            rows=[x.split() for x in assignments[i*4:i*4+4]]
            self.assertEqual([r[1] for r in rows],list(PAIRS))
            self.assertTrue(all(int(r[0])==i and 1<=int(r[2])<=5 and r[3:]==rows[0][3:] for r in rows))
            p=list(map(int,rows[0][3:]))
            self.assertEqual(len(set(p)),4)
            self.assertEqual((p[0],max(map(ring,p)),min(map(ring,p[1:]))),(112,3,1))
            keys.add(board_key(p))
        self.assertEqual(len(keys),N)
        self.assertFalse(old & keys)

    def test_certificates(self):
        self.assertEqual(len(WINDOWS),572)
        self.assertEqual(audit(self.cases),json.loads((OUT/'opportunity.json').read_text()))
        self.assertEqual(sum(x['G_cell']!=x['X_cell'] for x in self.cases),2)
        self.assertEqual(sum(x['G']!=x['X'] for x in self.cases),0)

    def test_positive_control(self):
        # Blocking the left end is an escape in this constructed position.
        # One missing attacking stone neutralises the intended certificate.
        from opportunity import loses
        self.assertIsNotNone(loses({16,49,71},{110,111,112},1))
        self.assertIsNone(loses({16,49,71},{110,111,112},109))
        self.assertIsNone(loses({16,49,71},{110,111},1))

    def test_means(self):
        self.assertEqual(len(self.cases),1597)
        self.assertEqual(sum(x['T']-x['S']-x['V']+x['F'] for x in self.cases),23.)
        self.assertEqual(grid(self.cases),json.loads((OUT/'metrics.json').read_text())['board'])
