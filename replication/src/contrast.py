"""Two hand-built question variants. These are checks on formulae, not new model outputs."""
from fractions import Fraction as F

def cards(initial,include_initial,method):
    first=3*initial
    second=first-20
    gained=first+second+2*(first+second)
    if method=='recorded':
        return gained
    if method=='target':
        return gained+initial*include_initial
    raise ValueError(method)

def boxes(weight,method):
    n=F(200,8)
    if method=='recorded':
        return (n+200)/16
    if method=='target':
        return (n*weight+200)/16
    if method=='coincidence':
        return F(200*2,16)
    if method=='offset':
        return (n*weight+200)/16 + 1
    raise ValueError(method)

def checks():
    results={}
    for name in ('target','recorded'):
        total=cards(20,True,name)
        new=cards(20,False,name)
        results['036_'+name]=(total,new,total-new==20)
    for name in ('target','recorded','coincidence','offset'):
        first=boxes(8,name)
        second=boxes(9,name)
        results['047_'+name]=(first,second,second-first==F(25,16))
    return results

if __name__=='__main__':
    for k,(first,second,ok) in checks().items():
        print(k, float(first), float(second), 'relation holds' if ok else 'failed')
