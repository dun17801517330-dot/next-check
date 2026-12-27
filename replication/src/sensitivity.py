"""Exploratory, after seeing the primary results. Keep all original observations."""
import json
import numpy as np
from holdout import ROOT,OUT
from estimates import frac,point,ci

def selection(train,test):
    size=test.sum(1)
    quota=int(size.sum())//4
    rows=[]
    for direction in ([1,1,0,0],[0,1,1,0],[0,1,-1,0]):
        score=(train@direction+20*(train.sum(0)@direction/train.sum()))/(train.sum(1)+20)
        rows.append(frac(score,size,quota))
    return np.array(rows)

def diff(tr,te):
    pick=selection(tr,te)
    return (pick[-1]-pick[:2])@(te[:,1]-te[:,2])/te.sum()

def rerun(train,test):
    change=diff(train,test)
    total=train+test
    # Same questions repeatedly reassigned. These are sensitivity checks, never extra samples.
    rng=np.random.default_rng(26122695)
    fresh=rng.binomial(total,.5,size=(1000,*total.shape))
    deltas=np.array([diff(x,total-x) for x in fresh])
    pick=selection(train,test)
    boot=np.random.default_rng(26122694)
    mat=np.stack([boot.multinomial(int(y.sum()),y/y.sum(),size=10000) for y in test],axis=1)
    out={}
    for j,ref in enumerate(("error","change")):
        w=pick[-1]-pick[j]
        out[ref]=dict(gap=point(100*change[j]),interval=ci((mat[:,:,1]-mat[:,:,2])@w/test.sum()),
                      added_fixes=point(w@test[:,1]),prevented_breaks=point(-w@test[:,2]),
                      split_quantiles=[point(x) for x in np.percentile(100*deltas[:,j],[2.5,50,97.5])],
                      positive_splits=int((deltas[:,j]>0).sum()))
    return out

def audit():
    data=json.loads((OUT/'external.json').read_text(encoding='utf8'))['routing']['subjects']
    names=sorted(data)
    cal,test=np.array([data[k] for k in names],dtype=int).transpose(1,0,2)
    keep=np.array([k!='high_school_mathematics' for k in names])
    summary={'all':rerun(cal,test),'without_hs_math':rerun(cal[keep],test[keep])}
    gaps={}
    for k in names:
        mask=np.array([n!=k for n in names])
        gaps[k]=point(100*diff(cal[mask],test[mask])[0])
    summary['omit_one_min']=min(gaps.items(),key=lambda p:p[1])
    summary['omit_one_max']=max(gaps.items(),key=lambda p:p[1])
    summary['hs_math']=data['high_school_mathematics']
    return summary

if __name__=='__main__':
    s=audit()
    (ROOT/'tmp').mkdir(exist_ok=True)
    (ROOT/'tmp'/'robust.json').write_text(json.dumps(s,indent=2,sort_keys=True)+'\n',encoding='utf8',newline='\n')
    ref=OUT/'robust.json'
    if ref.exists() and json.loads(ref.read_text())!=json.loads(json.dumps(s)):
        raise ValueError('sensitivity results differ')
    print(s)
