"""Test distribution locked before the first v0.3 replay. No labels used."""
from itertools import permutations
from random import Random
from design import ROOT, OLD, canonical

OUT = ROOT/'data'/'v03'
N = 400
PAIRS = ('ED','DE','JD','DJ')

def board_key(p):
    a,b,c,d = p
    return min(canonical((u,v,w,z))
               for u,w in permutations((a,c)) for v,z in permutations((b,d)))

def prior():
    for name,offset in (('old',1), ('starts',0), ('fresh',0)):
        for line in (OLD/(name+'.txt')).read_text().splitlines():
            yield list(map(int,line.split()[offset:offset+4]))
    for line in (ROOT/'data'/'design.txt').read_text().splitlines():
        yield list(map(int,line.split()[3:]))

def ring(p):
    r,c=divmod(p,15)
    return max(abs(r-7),abs(c-7))

def rows3():
    seen={board_key(seq) for seq in prior()}
    rng=Random(26122692)
    pool=[j for j in range(225) if 0<ring(j)<=3]
    for i in range(N):
        while True:
            p=[112]+rng.sample(pool,3)
            if max(map(ring,p))!=3 or not any(ring(j)==1 for j in p):
                continue
            k=board_key(p)
            if k not in seen:
                seen.add(k)
                break
        for pair in PAIRS:
            yield ' '.join(map(str,[i,pair,rng.randint(1,5),*p]))

def design():
    lock=(OUT/'design.txt').read_text().splitlines()
    if lock!=list(rows3()):
        raise ValueError("design changed")
    return lock

if __name__=='__main__':
    file=OUT/'design.txt'
    if not file.exists():
        file.write_text('\n'.join(rows3())+'\n',encoding='ascii',newline='\n')
    print('Locked',len(design()),'assignments,',N,'opening clusters')
