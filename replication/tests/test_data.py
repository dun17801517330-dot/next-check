import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from analyze import read_cases, check_game
from design import rows, canonical


class Rules(unittest.TestCase):
    def test_diagonal(self):
        check_game("AB","A",[4,21,18,22,32,23,46,24,60])

    def test_long_line(self):
        check_game("AB","A",[0,43,1,56,2,74,4,90,5,122,3])

    def test_invalid(self):
        for h in [[0,0], [0,1,225], [0,1], [0,15,1,16,2,17,3,18,4,19]]:
            with self.assertRaises(ValueError):
                check_game("AB","A",h)

    def test_design(self):
        design=list(rows())
        self.assertEqual(len(design),600)
        self.assertEqual(len({canonical(list(map(int,x.split()[3:]))) for x in design}),100)

    def test_snapshot(self):
        cases=read_cases()
        self.assertEqual(len(cases),596)
        delta=[x['T']-x['S'] for x in cases]
        self.assertEqual((sum(d>0 for d in delta),sum(d<0 for d in delta),sum(delta)),(76,53,23.5))
        self.assertEqual(sum(x['D']-x['F'] for x in cases),-1)
        self.assertEqual(sum(x['D_cell']!=x['T_cell'] for x in cases),2)
