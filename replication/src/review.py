"""Score review and adoption separately. Standard library only. No network or file writes."""
import argparse
import csv
import json
from pathlib import Path

def rate(a,b):
    return a/b if b else None

def evaluate(records):
    seen=set()
    fixed=broken=adopted_fixes=adopted_harms=right=taken=0
    for i,row in enumerate(records,2):
        if None in row or set(row)!={'id','initial','proposal','accept'}:
            raise ValueError(f'line {i}: expected id,initial,proposal,accept only')
        key=(row['id'] or '').strip()
        if not key or key in seen:
            raise ValueError(f'line {i}: missing or duplicate id')
        seen.add(key)
        if not all(row[k] in ('0','1') for k in ('initial','proposal','accept')):
            raise ValueError(f'line {i}: scores and adoption must be 0 or 1')
        a,b,c=(int(row[k]) for k in ('initial','proposal','accept'))
        right+=a
        taken+=c
        fixed+=int(b>a)
        broken+=int(a>b)
        adopted_fixes+=c*int(b>a)
        adopted_harms+=c*int(a>b)
    n=len(seen)
    if not n:
        raise ValueError('no scored proposals')
    return dict(n=n,initial_correct=right,proposal_correct=right+fixed-broken,
                accepted=taken,final_correct=right+adopted_fixes-adopted_harms,
                offered_fixes=fixed,offered_harms=broken,
                fix_rate_given_wrong=rate(fixed,n-right),harm_rate_given_right=rate(broken,right),
                kept_fixes=adopted_fixes,accepted_harms=adopted_harms,
                missed_fixes=fixed-adopted_fixes,prevented_harms=broken-adopted_harms,
                net_vs_initial=adopted_fixes-adopted_harms,
                net_vs_accept_all=(broken-adopted_harms)-(fixed-adopted_fixes))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("file",type=Path)
    with p.parse_args().file.open(encoding='utf-8-sig',newline='') as handle:
        reader=csv.DictReader(handle)
        if len(reader.fieldnames or [])!=4:
            raise ValueError('expect exactly four fields')
        print(json.dumps(evaluate(reader),indent=2))
