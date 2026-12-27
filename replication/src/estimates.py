"""Frozen contrasts and two explicitly different kinds of budget. No remote calls."""
from collections import Counter
from pathlib import Path
import json
import numpy as np
from analyze import read_cases
from holdout import N, ROOT, OUT
from witness import load3

MEDICAL={'anatomy','clinical_knowledge','college_medicine','medical_genetics','professional_medicine','virology'}

def frac(priority, cost, quota):
    """Uniform tie allocation, including any fractional last group. Uses no outcomes."""
    levels,bucket=np.unique(-np.asarray(priority,dtype=float),return_inverse=True)
    group=np.bincount(bucket,weights=cost,minlength=len(levels))
    take=np.clip(quota-(group.cumsum()-group),0,group)
    return np.divide(take,group,out=np.zeros_like(group),where=group>0)[bucket]

def point(x):
    return round(float(x),6)

def ci(v):
    return [point(x) for x in np.percentile(v*100,[2.5,97.5])]

def public_study():
    data=json.loads((OUT/'external.json').read_text(encoding='utf8'))['routing']['subjects']
    names=sorted(data)
    cal,test=np.array([data[k] for k in names],dtype=float).transpose(1,0,2)
    weight=test.sum(1)
    n=int(weight.sum())
    q=n//4
    gain=test[:,1]-test[:,2]
    a=int(test[:,2:].sum())
    b=int(test[:,[1,3]].sum())
    out={'calibration':int(cal.sum()),'test':n,'quota':q,'first':a,'second':b,
         'cells':test.sum(axis=0).astype(int).tolist(),
         'medical_test':test[[k in MEDICAL for k in names]].sum(0).astype(int).tolist()}
    # Compute each domain's score on the calibration subset only.
    targets={'error':[1,1,0,0],'change':[0,1,1,0],'value':[0,1,-1,0]}
    allocation={'random':np.full(len(names),q/n)}
    for name,v in targets.items():
        pooled=cal.sum(0)@v/cal.sum()
        priority=(cal@v+20*pooled)/(cal.sum(1)+20)
        allocation[name]=frac(priority,weight,q)
    rng=np.random.default_rng(26122694)
    draws=np.stack([rng.multinomial(int(y.sum()),y/y.sum(),size=10000) for y in test],axis=1)
    diffs=draws[:,:,1]-draws[:,:,2]
    for k,p in allocation.items():
        if abs(p@weight-q)>1e-7:
            raise ValueError('subject budget')
        rec={'n_fixed':point(p@test[:,1]),'n_broken':point(p@test[:,2]),'accuracy':point(100*(a+p@gain)/n)}
        for ref in ('random','error'):
            d=p-allocation[ref]
            rec['over_'+ref]=[point(100*d@gain/n),ci((diffs@d)/n)]
        out[k]=rec
    return out

def features(cases):
    def row(x):
        h=x['hard']
        b=int(x['pair'][0]=='D')
        t=(x['target']-3)/2
        return [1,h,b,t,h*b,h*t]
    return np.array([row(x) for x in cases])

def models():
    old=read_cases()
    f=features(old)
    d=np.array([x['D']-x['F'] for x in old])
    return np.linalg.solve(f.T@f+np.diag([0]+[10]*5),f.T@np.stack([d!=0,d],axis=1))

def board(prefix):
    coords=[divmod(i,15) for i in prefix]
    def view(k):
        sides=[[],[]]
        for j,(a,b) in enumerate(coords):
            if k&4:
                a,b=b,a
            sides[j%2].append((14-a if k&1 else a)*15+(14-b if k&2 else b))
        return tuple(tuple(sorted(z)) for z in sides)
    return min(view(k) for k in range(8))

def grid(cases):
    n=len(cases)
    def arr(k):
        return np.array([x[k] for x in cases])
    group=arr('opening')
    rng=np.random.default_rng(26122693)
    samples=rng.integers(0,N,(10000,N))
    multiplicity=np.zeros((10000,N),np.int16)
    np.add.at(multiplicity,(np.arange(10000)[:,None],samples),1)
    count=np.bincount(group,minlength=N)
    den=multiplicity@count.astype(float)
    def cluster(y):
        return np.bincount(group,weights=y,minlength=N)
    def metric(y):
        return [point(100*y.mean()),ci((multiplicity@cluster(y))/den)]
    u=arr('T')-arr('S')
    v=arr('V')-arr('F')
    interaction=u-v
    keys=[board(x['prefix']) for x in cases]
    freq=Counter(keys)
    weights=np.array([1/freq[k] for k in keys])
    contrast={'interaction':metric(interaction),'TS':metric(u),'VF':metric(v),
              'DF':metric(arr('D')-arr('F')),'unique_boards':len(freq),
              'opening_equal':point(100*np.mean(cluster(interaction)/count)),
              'board_equal':point(100*np.average(interaction,weights=weights))}
    for tag in ('E','J','black','white'):
        mask=np.array([(tag in x['pair'] if len(tag)==1 else (x['pair'][0]=='D')==(tag=='black')) for x in cases])
        contrast[tag]=[int(mask.sum()),point(100*interaction[mask].mean())]
    predictions=features(cases)@models()
    d=arr('D')-arr('F')
    extra=arr('extra')
    quota=n//2
    bud={'slots':quota,'extra_total':int(extra.sum()),'extra_range':[int(extra.min()),int(extra.max())]}
    zero=np.zeros(n)
    def summary(p):
        return [point(p.sum()),point(p@extra),point(arr('F').sum()+p@d)]
    for k,p in {'none':zero,'all':zero+1,'scheduled':arr('scheduled'),'even':np.arange(n)%2}.items():
        bud[k]=summary(p)
    for k,priority in {'random':zero,'hard':arr('hard'),'change':predictions[:,0],'value':predictions[:,1]}.items():
        p=frac(priority,np.ones(n),quota)
        # Redo tied allocations after resampling openings. Training remains fixed.
        level,bucket=np.unique(-priority,return_inverse=True)
        def totals(y):
            per=np.zeros((N,len(level)))
            np.add.at(per,(group,bucket),y)
            return multiplicity@per
        size=totals(1.)
        gain=totals(d)
        t=np.floor(den/2)[:,None]
        take=np.clip(t-(size.cumsum(axis=1)-size),0,size)
        shares=np.divide(take,size,out=np.zeros_like(size),where=size>0)
        diffs=(gain*(shares-t/den[:,None])).sum(1)/den
        costp=frac(priority,extra,extra.sum()/2)
        if abs(p.sum()-quota)>1e-6 or abs(costp@extra-extra.sum()/2)>1e-6:
            raise ValueError('budget mismatch')
        bud[k]={'slots':summary(p),'nodes':summary(costp),
                'over_random':[point(100*((p-quota/n)@d)/n),ci(diffs)]}
    probe={'cost_x':int(arr('cx').sum()),'cost_leader':int(arr('cl').sum())}
    certified=arr('qx')>=0
    for name,a,b in [('XG','X','G'),('LG','L','G'),('XL','X','L')]:
        diff=arr(a)-arr(b)
        total={}
        for sub,mask in [('all',np.ones(n,dtype=bool)),('certified',certified)]:
            y=diff[mask]
            total[sub]=[len(y),int((arr(a+'_cell')[mask]!=arr(b+'_cell')[mask]).sum()),int((y>0).sum()),
                        int((y<0).sum()),point(y.sum()),point(y.mean()*100)]
        for side,sign in [('first_gain',1),('first_harm',-1)]:
            total[side]=next(([x['opening'],x['pair']] for x in cases if (x[a]-x[b])*sign>0),None)
        probe[name]=total
    flags={}
    for h in (0,1):
        changes=d[arr('hard')==h]
        flags[str(h)]=[len(changes),int((changes>0).sum()),int((changes<0).sum()),point(changes.sum())]
    return dict(cases=n,openings=int((count>0).sum()),sum={k:point(arr(k).sum()) for k in 'FSTVDGXL'},
                primary=contrast,budget=bud,hard=flags,probe=probe)

if __name__=='__main__':
    record={'public':public_study(),'board':grid(load3())}
    output=ROOT/'tmp'/'metrics.json'
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(record,indent=2,sort_keys=True)+'\n',encoding='utf8',newline='\n')
    ref=OUT/'metrics.json'
    if ref.exists() and json.loads(ref.read_text())!=record:
        raise ValueError('metrics disagree with archive')
    print(json.dumps(record))
