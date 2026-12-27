import csv
import io
import json
import unittest
from collections import Counter
from itertools import product
from pathlib import Path

import nextcheck as nc


class Protocol(unittest.TestCase):
    def test_plan(self):
        observed = set()
        for ambiguous, fact, derivation, useful in product((False,True), repeat=4):
            decision = nc.plan(target_unclear=ambiguous, missing_fact=fact,
                               unchecked_inference=derivation, can_change_action=useful)
            observed.add(decision)
            if not useful:
                self.assertEqual(decision,"stop")
            elif ambiguous:
                self.assertEqual(decision,"reframe")
            elif fact:
                self.assertEqual(decision,"lookup")
            else:
                self.assertEqual(decision,"derive" if derivation else "stop")
        self.assertEqual(observed,set(nc.CHECKS)|{"stop"})
        with self.assertRaises(ValueError):
            nc.plan(target_unclear=0,missing_fact=True,unchecked_inference=False)

    def test_prompt(self):
        q = "what\na\"b"
        for k in nc.CHECKS:
            rendered = nc.prompt(q,"a","b",check=k)
            self.assertIn(nc.CHECKS[k],rendered)
            self.assertEqual(json.loads(rendered.splitlines()[1])["任务"],q)
        for invalid in ({"check":"stop"},{"arm":"invalid"}):
            with self.assertRaises(ValueError):
                nc.prompt(q,"a","b",**invalid)

    def test_counts(self):
        for a,b,f in product("ABC","ABC","ABC?"):
            r=nc.audit([dict(id="id",initial=a,proposal=b,final=f,gold="A")])
            self.assertEqual(r['net_vs_initial'], int(f=="A")-int(a=="A"))
            self.assertEqual(r['net_vs_accept_all'], int(f=="A")-int(b=="A"))
            self.assertEqual(r['fixes']-r['regressions'],r['net_vs_initial'])
            self.assertEqual(r['regressions'],int(a=="A" and f!="A"))
            self.assertEqual(r['coverage'],float(f!="?"))
            self.assertEqual(r['third_answer_fixes'],int(a!="A" and b!="A" and f=="A"))
            self.assertEqual(r['fix_rate'] is None, a=="A")
            self.assertEqual(r['loss_rate'] is None, a!="A")

    def test_invalid(self):
        x=dict(id='case',initial='A',proposal='B',final='B',gold='B')
        for rows in [[],[x,x],[dict(x,final="")],[dict(x,gold="?")],[dict(x,initial="?")]]:
            with self.assertRaises(ValueError):
                nc.audit(rows)

    def test_demo(self):
        with Path(__file__).with_name("example.csv").open(encoding="utf8") as f:
            r=nc.audit(csv.DictReader(f))
        self.assertEqual((r['n'],r['fixes'],r['regressions'],r['third_answer_fixes'],r['abstentions']),
                         (6,2,1,1,1))


class Pilot(unittest.TestCase):
    def setUp(self):
        self.cases=nc.read_cases()
        self.jobs=list(nc.jobs(self.cases))

    def test_independent_key(self):
        xs=[3,1,2]
        sorted(xs)
        values=[
            'abcde'[1:4], "按时率提高 12 个百分点",sum(set([1,2,2,3])),"南区",
            74*15-30, f'{(100-80)}%', "送审",f'{35*100//50}% 表示愿意参加',
            "有 90 个账号访问",3,2*(7+4)-2,"周五","两组均值相同","本周三",
            len(set([7,7,9,12])),"红线",120*100//120,45+18-7,
            len(range(2,11,3)),"样本中二者正相关",(10*80+30*60)//40,
            "借过书的人数增加","甲",xs,
        ]
        for i,(c,value) in enumerate(zip(self.cases,values,strict=True)):
            self.assertEqual(c['id'],f'nc{i+1:02d}')
            self.assertEqual(c['options'][nc.OPTIONS.index(c['gold'])],str(value))

    def test_balance(self):
        self.assertEqual(len(self.cases),24)
        strata=Counter((c["domain"],c["gold"]==c["initial"],c["gold"]==c["proposal"])
                       for c in self.cases)
        self.assertEqual(len(strata),12)
        self.assertEqual(set(strata.values()),{2})
        self.assertEqual(Counter(c["gold"] for c in self.cases),dict.fromkeys("ABCD",6))
        self.assertEqual(len(self.jobs),72)
        self.assertEqual(len({(q['id'],q['arm']) for q in self.jobs}),72)
        for w in range(3):
            self.assertEqual(Counter(x["arm"] for x in self.jobs[w*24:(w+1)*24]),
                             dict.fromkeys(nc.ARMS,8))

    def test_blind(self):
        for j,c in enumerate(self.cases):
            prompts=set()
            for wave in range(3):
                job=self.jobs[j+24*wave]
                self.assertEqual(set(job),{"id","arm","prompt"})
                recording=json.loads(job["prompt"].splitlines()[1])
                self.assertEqual(set(recording),{'任务','初答','复核意见'})
                self.assertEqual(recording["初答"],c["initial"])
                self.assertTrue(recording["复核意见"].startswith(c["proposal"]))
                prompts.add(job["prompt"].splitlines()[1])
            self.assertEqual(len(prompts),1)
        # Changing the hidden reference must never change model-visible payloads.
        self.assertEqual(self.jobs,list(nc.jobs([dict(c,gold='!') for c in self.cases])))

    def test_paired(self):
        baseline=[dict(id=c['id'],arm=k,answer=c['initial']) for c in self.cases for k in nc.ARMS]
        s=nc.score_pilot(self.cases,baseline)
        self.assertEqual(s['contrast_vs_restate'],{'wins':0,'ties':24,'losses':0,'net':0})
        for obj in (baseline[1:],baseline+baseline[:1],[dict(baseline[0],answer="")] + baseline[1:]):
            with self.assertRaises(ValueError):
                nc.score_pilot(self.cases,obj)
        by_id={c["id"]:c["gold"] for c in self.cases}
        controls=[dict(r,answer=by_id[r['id']]) if r['arm']=='contrast' else r for r in baseline]
        self.assertEqual(nc.score_pilot(self.cases,controls)['contrast_vs_restate']['net'],16)


if __name__=="__main__":
    unittest.main()
