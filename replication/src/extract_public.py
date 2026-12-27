"""Generate only anonymous counts. Read pinned data as text. Never import upstream code."""
import argparse, ast, csv, hashlib, io, json, re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from urllib.request import urlopen
from design import ROOT

MMLU="lm-sys/RouteLLM/0b64fdafe049e596a3f5657c219329f24af24198/routellm/evals/mmlu/"
REV="czx6365/agent_selfcorrect/095311ae689eec683890adb260f519eef97bde84/self-correct-agent/results/"
CACHE=ROOT/"tmp"/"evidence"

def require(condition, msg):
    if not condition:
        raise ValueError(msg)

def get(key):
    name=key.rsplit('/',1)[-1]
    if name.endswith('.py'):
        name+='.txt'
    if (CACHE/name).is_file():
        return (CACHE/name).read_text(encoding='utf8')
    if not ONLINE:
        raise ValueError("Missing local evidence. Pass --fetch to read the two public releases.")
    with urlopen('https://raw.githubusercontent.com/'+key,timeout=60) as raw:
        return raw.read().decode('utf8').replace('\r\n','\n')

def rows(s):
    return [json.loads(x) for x in s.splitlines() if x.strip()]

def subjects():
    names=ast.literal_eval(get(MMLU+'domains.py').split('=',1)[1].strip())
    require(len(set(names))==len(names)==57 and all(re.fullmatch(r'[a-z_0-9]+',n) for n in names),'unexpected domains')
    bad={o['eval_prompt'] for o in rows(get(MMLU+'contaminated_prompts.jsonl'))}
    totals=Counter(); seen=set(); result={}
    def read(name):
        return get(MMLU+'responses/mmlu_'+name+'.csv')
    with ThreadPoolExecutor(4) as pool:
        for domain,raw in zip(names,pool.map(read,names),strict=True):
            data=csv.reader(io.StringIO(raw))
            require(next(data)==['prompt','mistralai/Mixtral-8x7B-Instruct-v0.1','gpt-4-1106-preview'],'unknown response schema')
            cells=[[0]*4,[0]*4]
            for question,a,b in data:
                totals['raw']+=1
                require(a in ('True','False') and b in ('True','False'),'invalid correctness')
                if question in bad:
                    totals['filtered']+=1
                    continue
                digest=hashlib.sha256((' '.join(question.lower().split())).encode()).digest()
                if digest in seen:
                    totals['duplicates']+=1
                    continue
                seen.add(digest)
                cells[int(digest[0]>=128)][2*int(a=='True')+int(b=='True')]+=1
            result[domain]=cells
    totals['unique']=len(seen)
    return dict(counts=totals,subjects=result)

def table(pairs):
    return [pairs.count((a,b)) for a in (False,True) for b in (False,True)]

def num(s):
    return None if s is None or s=='' else Decimal(s.replace(',','').replace('$',''))

def draft_number(s):
    match=re.search(r'^\s*(?:\*\*)?FINAL\s*:\s*([-+]?\$?[\d,]+(?:\.\d+)?)',s,re.M|re.I)
    return num(match[1]) if match else None

def index(source,method):
    data=[o for o in source if o['method']==method]
    keyed={o['id']:o for o in data}
    require(len(data)==len(keyed)==100,'unexpected IDs')
    return keyed

def revisions():
    answers=rows(get(REV+'baseline_records.jsonl'))
    codes=rows(get(REV+'code_records.jsonl'))
    base=index(answers,'baseline_cot')
    out={}
    for method in ('self_refine','critic'):
        after=index(answers,method)
        require(set(base)==set(after),'different questions')
        pairs=[]; exact=[]; own=[]; flags=Counter(); edited=Counter()
        complete=[]; to_draft=[]; changed=[]
        ntext=0
        for key,o in after.items():
            initial=base[key]
            require((o['question'],o['expected_answer'])==(initial['question'],initial['expected_answer']),'inconsistent reference')
            for record in (o,initial):
                require((num(record['prediction'])==num(record['expected_answer']))==record['correct'],'numeric grade mismatch')
            pair=(initial['correct'],o['correct'])
            pairs.append(pair)
            steps=o['trace']['steps']
            first=steps[0]['response']
            require(steps[-1]['response']==o['raw_response'],'incorrect last response')
            ntext+=int(first!=o['raw_response'])
            if first==initial['raw_response']:
                exact.append(pair)
            if method=='critic':
                init=draft_number(first)
                flags[str(steps[1]['final_matches_tool'])]+=1
                edited[str(steps[1]['final_matches_tool'])]+=int(first!=o['raw_response'])
                if init is not None:
                    own.append((init==num(o['expected_answer']),o['correct']))
                # Secondary after inspecting traces. Use the same grade when the text
                # is byte-identical. No need to infer any unparsed intermediate number.
                if first==o['raw_response']:
                    before=o['correct']
                else:
                    require(init is not None and draft_number(o['raw_response'])==num(o['prediction']),'unreadable edited pair')
                    before=init==num(o['expected_answer'])
                    changed.append([key,str(init),o['prediction'],o['expected_answer']])
                to_draft.append((initial['correct'],before))
                complete.append((before,o['correct']))
        out[method]=dict(paired=table(pairs),identical=table(exact),text_changes=ntext)
        if method=='critic':
            out[method].update(internal=table(own),before_tool=table(to_draft),actual_review=table(complete),edited_pairs=changed,tool_flags=dict(flags),rewritten=dict(edited))
    for method in ('code_self_repair','code_cot_repair'):
        paired=[]; attempts=0
        for o in index(codes,method).values():
            steps=o['trace']['steps']
            start=steps[0]['verdict']['passed']
            require(steps[-1]['verdict']['passed']==o['passed'] and len(steps)==(1 if start else 2),'code test status')
            attempts+=len(steps)-1
            paired.append((start,o['passed']))
        out[method]=dict(paired=table(paired),attempts=attempts)
    return out

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--fetch',action='store_true',help='allow read-only pinned public GitHub downloads')
    ONLINE=parser.parse_args().fetch
    record={'source':[MMLU,REV],'order':['both_wrong','fixed','broken','both_right'],
            'revision':revisions(),'routing':subjects()}
    target=ROOT/'tmp'/'external.json'
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(record,ensure_ascii=True,indent=2,sort_keys=True)+'\n',encoding='utf8',newline='\n')
    ref=ROOT/'data'/'v03'/'external.json'
    if ref.is_file():
        require(json.loads(ref.read_text())==record,'new extraction differs from archive')
    print(record['routing']['counts'],record['revision'])
