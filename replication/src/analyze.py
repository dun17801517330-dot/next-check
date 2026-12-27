"""Independent rule checks, paired estimates and opening-cluster bootstrap."""
from collections import Counter
from pathlib import Path
import csv
import numpy as np

from design import rows, ROOT

DATA = ROOT / 'data'
ARMS = 'FSTVD'
COMPARISONS = ['TS', 'VF', 'SF', 'DT', 'DF']


def check_game(pair, winner, moves):
    if not 1 <= len(moves) <= 225 or len(set(moves)) != len(moves):
        raise ValueError('bad length or occupied cell')
    boards = [set(), set()]
    for i, move in enumerate(moves):
        if not 0 <= move < 225:
            raise ValueError('outside board')
        r, c = divmod(move, 15)
        stones = boards[i % 2]
        stones.add((r, c))
        for dr, dc in [(1, 0), (0, 1), (1, -1), (1, 1)]:
            length = 1
            for sign in (-1, 1):
                x, y = r + sign * dr, c + sign * dc
                while (x, y) in stones:
                    length += 1
                    x, y = x + sign * dr, y + sign * dc
            if length >= 5:
                if i != len(moves)-1 or winner != pair[i % 2]:
                    raise ValueError('wrong winner or continued after a win')
                return
    if winner != '-' or len(moves) != 225:
        raise ValueError('unfinished game or spurious win')


def score(winner):
    return 1. if winner == 'D' else .5 if winner == '-' else 0.


def read_cases(path=DATA/'results.txt', assignment=None):
    frozen = (DATA/'design.txt').read_text().splitlines() if assignment is None else assignment
    if assignment is None and frozen != list(rows()):
        raise ValueError('unrecognized design')
    source = iter(path.read_text().splitlines())
    cases = []
    for trial in frozen:
        opening, pair, target, *start = trial.split()
        line = next(source)
        if line == f'{opening} {pair} skip':
            continue
        item = {}
        seen = {}
        for arm in ARMS:
            if arm != 'F':
                line = next(source)
            k, pair2, t, j, hard, chosen, name, winner, *rest = line.split()
            moves = list(map(int, rest))
            j = int(j)
            if ((opening, pair, target, arm) != (k, pair2, t, name)
                or start != rest[:4] or not 4 <= j < len(moves)
                or pair[j % 2] != 'D'):
                raise ValueError('wrong assignment, position or player')
            check_game(pair, winner, moves)
            context = (hard, chosen, moves[:j])
            if arm == 'F':
                base = context
                item.update(opening=int(k), pair=pair, target=int(t), turn=j+1,
                            hard=int(hard), scheduled=int(chosen))
                if assignment is not None:
                    item['prefix'] = moves[:j]
            if base != context or seen.setdefault(moves[j], moves) != moves:
                raise ValueError('branch mismatch')
            item[arm] = score(winner)
            item[arm+'_cell'] = moves[j]
        cases.append(item)
    if next(source, None) is not None:
        raise ValueError('extra records')
    return cases


def archive():
    d = DATA/'archive'
    original = []
    for line in (d/'dcup.txt').read_text().splitlines():
        parts = line.split()
        check_game(parts[1], parts[2], list(map(int, parts[12:])))
        if 'D' in parts[1]:
            original.append(parts)
    counter = Counter()
    totals = [0., 0.]
    for game, line in zip(original, (d/'audit.txt').read_text().splitlines(), strict=True):
        k, pair, w, j, h, t, fast, slow, second, *moves = line.split()
        j = int(j)
        check_game(pair, second, list(map(int, moves)))
        if (game[:3] != [k,pair,w] or game[12:12+j] != moves[:j]
            or [fast,slow][int(t)] != game[12+j] or [slow,fast][int(t)] != moves[j]
            or (fast==slow and moves!=game[12:])):
            raise ValueError('archived pair mismatch')
        before, after = (score(w),score(second)) if t=='0' else (score(second),score(w))
        counter[int(h), int(np.sign(after-before))] += 1
        totals[0] += before
        totals[1] += after
    print('Old audit: (flag, direction)', sorted(counter.items()), 'F/D', totals)


def report(cases):
    output = ROOT/'tmp'
    output.mkdir(exist_ok=True)
    with (output/'paired.csv').open('w', newline='', encoding='utf8') as f:
        w = csv.DictWriter(f, fieldnames=list(cases[0]))
        w.writeheader()
        w.writerows(cases)
    print('Cases', len(cases), 'skipped', 600-len(cases))
    cluster = np.array([c['opening'] for c in cases])
    picks = np.random.default_rng(20261226).integers(0,100,(10000,100))
    hard = np.array([c['hard'] for c in cases],dtype=bool)
    def stats(v, mask):
        den = np.bincount(cluster[mask],minlength=100)[picks].sum(1)
        num = np.bincount(cluster[mask], weights=v[mask], minlength=100)[picks].sum(1)
        return v[mask].mean(), np.divide(num,den,out=np.full_like(num,np.nan),where=den>0)
    def interval(x):
        return tuple(np.round(np.nanpercentile(100*x,[2.5,97.5]),3).tolist())
    for arm in ARMS:
        results = [c[arm] for c in cases]
        print(arm, sum(results), Counter(results))
    for a,b in COMPARISONS:
        d = np.array([c[a]-c[b] for c in cases])
        same = sum(c[a+'_cell']==c[b+'_cell'] for c in cases)
        m, draw = stats(d, np.ones(len(d),dtype=bool))
        print(a+'-'+b,'same cell',same,'better/equal/worse',*(int(sum(np.sign(d)==s)) for s in (1,0,-1)),
              'net',d.sum(),'pp',round(100*m,3),interval(draw))
        if a+b == 'DF':
            for mask in [hard, ~hard]:
                print('hard',int(hard[mask][0]),len(d[mask]), 'change',np.count_nonzero(d[mask]),
                      'gain',np.sum(d[mask]>0),'loss',np.sum(d[mask]<0),'net',d[mask].sum())
            for arr in [d, (d!=0).astype(float)]:
                high, hi = stats(arr,hard)
                low, lo = stats(arr,~hard)
                print('hard-easy pp',round(100*(high-low),3), interval(hi-lo))
    interaction = np.array([(c['T']-c['S'])-(c['V']-c['F']) for c in cases])
    val, sample = stats(interaction,np.ones(len(hard),dtype=bool))
    print("Exploratory depth by score interaction pp",round(100*val,3),interval(sample))
    print('S/T by opponent',[(r,sum(c['T']-c['S'] for c in cases if r in c['pair'])) for r in "ABC"])


if __name__ == '__main__':
    archive()
    report(read_cases())
