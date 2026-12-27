"""Reanalyse published accuracy differences. One row per model, not per person or trial."""
import csv
from holdout import OUT

def directions(path=OUT/'panel.csv'):
    with path.open(encoding='ascii') as handle:
        data=list(csv.reader(handle))[1:]
    for j,n in zip((0,2,4),(28,28,26)):
        if sorted(int(z[j]) for z in data if z[j])!=list(range(1,n+1)):
            raise ValueError('bad table match')
    trio=[[int(z[k]) for k in (1,3,5)] for z in data if all(z)]
    counts={}
    for cut in (0,50,100,200,500):
        counts[cut]=sum(min(x)<-cut and max(x)>cut for x in trio)
    return len(data),len(trio),counts

if __name__=='__main__':
    print('models, complete triples, sign reversals beyond absolute cutoffs in 0.01 pp:',directions())
