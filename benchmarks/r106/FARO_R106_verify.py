"""OSH / FARO R106. Recount released predictions without running FARO.
Python 3.10+. Save the English bAbI v1.2 archive as babi.tgz.
https://s3.amazonaws.com/text-datasets/babi_tasks_1-20_v1-2.tar.gz
python -I -S -B FARO_R106_verify.py babi.tgz
Use --errors to list mismatches in R106's standard wording run.
"""
from pathlib import Path
import argparse,csv,hashlib,tarfile,itertools,sys,collections,json
ARCHIVE='84f5296ab9a1ad0dc9464e08c491d65cd08830fca3acae9ab86f75e0fb81573c'
EXPECTED={'FARO_R106_predictions.csv': '8a1078c348bbeb08d3220d3cc127b5dbb10416eea9cf2e48989bc2cdd656f705', 'FARO_R106_dialogues.json': 'ba5df15938b6e3726bcd64533b7148523e9baac74b7503f6066636209815d29a', 'FARO_R106_order.json': '020eca6d97d348498a5b01fe259e09bd7e4ed81ac2703c3ad0259e91af5598ab'}
def check(ok,msg):
    if not ok:raise ValueError(msg)
def verify(f,h):
    check(hashlib.sha256(f.read_bytes()).hexdigest()==h,'SHA-256 mismatch: '+f.name)
def key(path):
    with tarfile.open(path,'r:gz') as t:
        for task in range(1,21):
            files=[m for m in t if m.isfile() and '/en/qa%d_'%task in m.name and m.name.endswith('_test.txt')]
            check(len(files)==1,'Archive layout')
            story=0
            for line in t.extractfile(files[0]).read().decode('utf8').splitlines():
                num,body=line.split(' ',1)
                if num=='1':story+=1
                cols=body.split('\t')
                if len(cols)>1:
                    answer=cols[1].strip().lower()
                    if task==8:answer=','.join(sorted(answer.split(',')))
                    yield task,story,int(num),answer
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path);p.add_argument('--errors',action='store_true')
    a=p.parse_args();d=Path(__file__).resolve().parent
    verify(a.archive,ARCHIVE)
    for f,h in EXPECTED.items():verify(d/f,h)
    tally={i:[0]*7 for i in range(1,21)};changed=[0]*3;stories=set();miss=set();empty=0;diag=collections.Counter()
    with (d/'FARO_R106_predictions.csv').open(encoding='utf8',newline='') as f:
        for expected,r in itertools.zip_longest(key(a.archive),csv.DictReader(f)):
            check(expected is not None and r is not None,'Row count')
            i,s,l,g=expected;stories.add((i,s))
            check((i,s,l)==tuple(int(r[k]) for k in ('task','story','line')),'Question order')
            check(r['latest_flag'] in ('0','1'),'Bad flag')
            scores=[int(r[k]==g) for k in ('R105','R106','R105_reworded','R106_reworded')]
            if i==20:
                kind='motives' if r['latest_need'] else 'destinations'
                diag[kind]+=1
                for col in ['R105_without_practice','without_practice','latest_need']:
                    diag[kind+' '+col]+=int(r[col]==g)
            if i==16:
                colors=r['color_examples'].split()
                kind='uniform' if len(set(colors))==1 else 'conflicting'
                diag[kind]+=1;diag[kind+' correct']+=scores[1];diag['last color']+=int(colors[-1]==g)
            check(int(r['latest_flag'])==int(r['reply_es'].startswith(('Si te referís a la última visita,','En la última entrega,'))),'Flag mismatch')
            if not scores[1]:
                miss.add((i,s))
                if a.errors:print('Mismatch',i,s,l,repr(r['R106']),repr(g))
            empty+=not r['R106']
            if r['question_es']!=r['variant_es']:
                changed=[x+y for x,y in zip(changed,[1,*scores[2:]])]
            vals=[1,*scores,scores[1] if r['latest_flag']=='0' else 0,int(r['without_practice']==g) if i==20 else scores[1]]
            tally[i]=[x+y for x,y in zip(tally[i],vals)]
    print('task n R105 R106 R105_variant R106_variant R106_no_flag_credit R106_task20_control')
    for i,row in tally.items():
        check(row[0]==1000,'Task size');print(i,*row)
    print(dict(diag))
    print('Totals',*[sum(x) for x in zip(*tally.values())])
    print('Tasks >= 950',*[sum(n>=950 for n in col) for col in list(zip(*tally.values()))[1:]])
    print('Actually reworded / correct R105 / correct R106',*changed)
    print('R106 standard, blank labels',empty,'fully correct stories',len(stories-miss),'of',len(stories))
    with (d/'FARO_R106_dialogues.json').open(encoding='utf8') as f:aux=json.load(f)
    order=json.loads((d/'FARO_R106_order.json').read_text(encoding='utf8'))
    for r in order:
        check(sorted(r['original'][:-1])==sorted(r['reordered'][:-1]) and r['original'][-1]==r['reordered'][-1],'Changed facts')
    print('Reordered vs original labels',sum(r['prediction']==r['gold'] for r in order),'/',len(order))
    for group,rows in aux.items():
        print(group,'published judgments only. Review the actual transcripts for meaning.')
        for v in ('R105','R106'):
            grades=[x for row in rows for x in row[v]['accepted']]
            print(v,sum(grades),'/',len(grades))
    print('Completed. Hashes and row alignment checked. This recount does not rerun the private system.')
if __name__=='__main__':
    try:main()
    except Exception as exc:sys.exit('FAIL: '+str(exc))
