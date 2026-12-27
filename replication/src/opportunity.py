"""Post-hoc support audit. Is there a first choice to refute AND an escape?"""
from witness import load3,empties,must
from holdout import ROOT,OUT
import json

def winning_cells(own,other):
    return {next(iter(w)) for w in empties(own,other) if len(w)==1}

def loses(a,b,k):
    # Enumerate replies independently of the engine's candidate truncation.
    us=a|{k}
    replies={}
    for w in empties(b,us):
        if len(w)==2:
            p,q=w
            replies.setdefault(p,set()).add(q)
            replies.setdefault(q,set()).add(p)
    for q,ends in replies.items():
        if len(ends)>=2 and not winning_cells(us,b|{q}):
            must(len(winning_cells(b|{q},us))>=2,'bad certificate')
            return q
    return None

def audit(cases):
    rows=[]
    for x in cases:
        if x['ql']<0:
            continue
        p=x['prefix']
        side=len(p)%2
        a,b=set(p[side::2]),set(p[1-side::2])
        safe=sorted(k for k in set(range(225))-a-b if loses(a,b,k) is None)
        rows.append(dict(opening=x['opening'],pair=x['pair'],outside_or_inside=safe,
                         inside=sorted(set(safe)&set(x['ids'][:7]))))
    return dict(x_certified=sum(x['qx']>=0 for x in cases),
                x_and_leader=sum(x['qx']>=0 and x['ql']>=0 for x in cases),
                leader_refuted=rows)

if __name__=='__main__':
    summary=audit(load3())
    (ROOT/'tmp').mkdir(exist_ok=True)
    (ROOT/'tmp'/'opportunity.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf8',newline='\n')
    ref=OUT/'opportunity.json'
    if ref.exists() and summary!=json.loads(ref.read_text()):
        raise ValueError('audit differs from archive')
    print([(r['opening'],r['pair'],len(r['outside_or_inside']),r['inside']) for r in summary['leader_refuted']])
