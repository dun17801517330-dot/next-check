"""Generate ordered four-ply openings and lock intervention turns before play."""
from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / "data" / "archive"


def canonical(seq):
    def transform(p, k):
        x, y = divmod(p, 15)
        if k & 4:
            x, y = y, x
        return (14-x if k & 1 else x)*15 + (14-y if k & 2 else y)
    return min(tuple(transform(p,k) for p in seq) for k in range(8))


def rows():
    seen = set()
    for name, start in [('old',1), ('starts',0), ('fresh',0)]:
        for line in (OLD / (name + '.txt')).read_text().splitlines():
            seen.add(canonical(list(map(int,line.split()[start:start+4]))))
    pool = [r*15+c for r in range(5,10) for c in range(5,10) if (r,c)!=(7,7)]
    rng = Random(26122661)
    starts = []
    while len(starts)<100:
        pos = [112] + rng.sample(pool,3)
        key = canonical(pos)
        if key not in seen:
            starts.append(pos)
            seen.add(key)
    for n, pos in enumerate(starts):
        for pair in ('AD','DA','BD','DB','CD','DC'):
            yield ' '.join(map(str,[n,pair,rng.randint(1,5),*pos]))


if __name__ == '__main__':
    target = ROOT / 'data' / 'design.txt'
    generated = '\n'.join(rows())+'\n'
    if target.exists() and target.read_text() != generated:
        raise RuntimeError('Design mismatch, declining to overwrite')
    target.write_text(generated,encoding='ascii')
    print('Locked 600 assignments.')
