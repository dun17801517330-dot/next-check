"""Independent five-window enumeration for the rejected-move diagnostic."""
from collections import defaultdict
from analyze import check_game, score, read_cases
from holdout import design, OUT

def segments():
    for i in range(225):
        r,c=divmod(i,15)
        for x,y in ((0,1),(1,0),(1,1),(1,-1)):
            if 0<=r+4*x<15 and 0<=c+4*y<15:
                yield frozenset(i+k*(x*15+y) for k in range(5))

WINDOWS=tuple(segments())

def must(test, why):
    if not test:
        raise ValueError(why)

def empties(a,b):
    return [seg-a for seg in WINDOWS if seg.isdisjoint(b)]

def rank_and_forks(lines):
    points=defaultdict(int)
    forks=defaultdict(set)
    for open_cells in lines:
        n=len(open_cells)
        must(n>=2, 'intervened with win or forced block')
        if n==2:
            p,q=open_cells
            forks[p].add(q)
            forks[q].add(p)
        for i in open_cells:
            points[i]+={2:0,3:90,4:10,5:1}[n]
    for i,v in forks.items():
        points[i]+=3200*len(v)
        if len(v)>=2:
            points[i]=100000
    return points, forks

def diagnose(prefix):
    # global five-cell segments, not the engine's ray cache
    side=len(prefix)%2
    own,opp=set(prefix[side::2]),set(prefix[1-side::2])
    a,mine=rank_and_forks(empties(own,opp))
    b,theirs=rank_and_forks(empties(opp,own))
    must(not any(len(x)>=2 for x in mine.values()),'immediate fork at target')
    free=sorted(set(range(225))-own-opp)
    def key(i):
        r,c=divmod(i,15)
        return a[i]+.94*b[i]-.01*((r-7)**2+(c-7)**2)
    ids=sorted(free,key=key,reverse=True)[:8]
    def refutes(p,q):
        # Our p removes opponent lines through p. Their q removes ours through q.
        return q!=p and len(theirs.get(q,set())-{p})>=2 and not (mine.get(p,set())-{q})
    def use(p):
        witness=next((q for q in free if refutes(p,q)),-1)
        move=next((k for k in ids[:7] if not refutes(k,witness)),ids[0])
        if witness>=0:
            for losing in [p]+ids[:ids.index(move)]:
                # Reconstruct the exact board after each claimed two-ply certificate.
                one=own|{losing}
                two=opp|{witness}
                own_wins={next(iter(x)) for x in empties(one,two) if len(x)==1}
                opp_wins={next(iter(x)) for x in empties(two,one) if len(x)==1}
                must(not own_wins and len(opp_wins)>=2, 'invalid losing certificate')
        return witness,move
    return ids, use(ids[7]), use(ids[0])

def load3():
    assignments=design()
    cases=read_cases(OUT/'results.txt',assignments)
    by={(x['opening'],x['pair']):x for x in cases}
    data=iter((OUT/'probes.txt').read_text().splitlines())
    for row in assignments:
        i,pair,*_=row.split()
        x=by.get((int(i),pair))
        if not x:
            must(next(data)==f'{i} {pair} skip','skip mismatch')
            continue
        must(x['hard'] in (0,1) and x['scheduled'] in (0,1),'flag value')
        if x['target']%2:
            must(x['hard']==x['scheduled'],'paired schedule')
        j=x['turn']-1
        ids,(qx,ax),(ql,al)=diagnose(x['prefix'])
        seen={}
        for arm,move in zip('GXL',[ids[0],ax,al]):
            k,player,cost,wx,wl,cx,cl,ranked,tag,w,*rest=next(data).split()
            moves=list(map(int,rest))
            must((i,pair,arm)==(k,player,tag) and x['prefix']==moves[:j],'probe assignment')
            must(list(map(int,ranked.split(',')))==ids,f'candidate ranking {k} {pair} {ranked} {ids}, {x["prefix"]}')
            must((int(wx),int(wl),moves[j])==(qx,ql,move),'witness or action')
            must(seen.setdefault(move,moves)==moves,'unequal continuations')
            check_game(pair,w,moves)
            for other in 'FSTVD':
                if x[other+'_cell']==move:
                    must(x[other]==score(w),'same cell has two results')
            meta=tuple(map(int,(cost,cx,cl)))
            if arm=='G':
                original=meta
            must(original==meta and meta[0]>0 and min(meta)>=0,'invalid cost')
            x[arm]=score(w)
            x[arm+'_cell']=move
        x.update(extra=meta[0],cx=meta[1],cl=meta[2],qx=qx,ql=ql,ids=ids)
    must(next(data,None) is None,'trailing probes')
    return cases

if __name__=='__main__':
    print(len(load3()),'verified cases')
