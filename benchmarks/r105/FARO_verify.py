"""Offline score audit / Verificación local. Python 3.10+ standard library.
Run: python FARO_verify.py babi.tgz
Source: https://s3.amazonaws.com/text-datasets/babi_tasks_1-20_v1-2.tar.gz
Checks published labels against the original key. Does not run FARO.
Coteja etiquetas publicadas con la clave original. No ejecuta FARO.
"""
import re,json,argparse,csv,hashlib,itertools,sys,tarfile
from pathlib import Path
ARCHIVE='84f5296ab9a1ad0dc9464e08c491d65cd08830fca3acae9ab86f75e0fb81573c'
LABELS='7ce9af4ac1ac711f932b93b88acbaa9a5add7fb1e47e5c4e27ec8325f0c2bc58'
PAIRS='d7d42a1eee6aed5673d86fd77211d3239cde97ffee000b18c0e68c8843d52eab'
def check(ok,msg):
    if not ok:raise ValueError(msg)
def verify_hash(p,expected):
    check(hashlib.sha256(p.read_bytes()).hexdigest()==expected,'SHA-256 mismatch / Huella distinta: '+p.name)
def key(path):
    with tarfile.open(path,'r:gz') as t:
        for task in range(1,21):
            files=[m for m in t if m.isfile() and '/en/qa%d_'%task in m.name and m.name.endswith('_test.txt')]
            check(len(files)==1,'Archive layout / Estructura del conjunto')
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
    p.add_argument('archive',type=Path)
    p.add_argument('--errors',action='store_true',help='Print mismatches / Mostrar discrepancias')
    p.add_argument('--pairs',action='store_true',help='Also check paired transcript totals / Comprobar pares')
    a=p.parse_args();d=Path(__file__).resolve().parent
    f=d/'FARO_predictions.csv';verify_hash(a.archive,ARCHIVE);verify_hash(f,LABELS)
    tally={i:[0]*6 for i in range(1,21)}
    stories=set();failed=set()
    with f.open(encoding='utf8',newline='') as h:
        for expected,r in itertools.zip_longest(key(a.archive),csv.DictReader(h)):
            check(expected is not None and r is not None,'Row count / Filas')
            i,s,l,gold=expected
            check((i,s,l)==tuple(int(r[k]) for k in ('task','story','line')),'Question order / Orden')
            pred=r['prediction'];flag=r['latest_event_flag'];alt=r['task20_control']
            check(flag in ('0','1') and (i==20 or not alt),'Control fields / Controles')
            ok=bool(pred and pred==gold)
            stories.add((i,s))
            if not ok:
                failed.add((i,s))
                if a.errors:print(i,s,l,repr(pred),repr(gold))
            vals=(1,ok,not pred,int(flag),ok and flag=='0',bool(alt and alt==gold) if i==20 else ok)
            tally[i]=[x+y for x,y in zip(tally[i],vals)]
    print('task  n  correct  blank  flagged  no_flag_credit  task20_control')
    for i,row in tally.items():
        check(row[0]==1000,'Questions per task / Preguntas por tarea')
        print(i,*row)
    totals=[sum(x) for x in zip(*tally.values())]
    passed=[sum(r[j]>=950 for r in tally.values()) for j in (1,4,5)]
    print('TOTAL',*totals)
    print('>=950/1000 (main, no flag credit, task 20 control)',*passed)
    print('All correct by story / Historias completas',len(stories-failed),'/',len(stories))
    print('Accuracy / Acierto %.3f%%'%(100*totals[1]/totals[0]))
    check(totals==[20000,19947,10,703,19244,18995] and passed==[20,17,19] and len(stories)==6267 and len(failed)==49,'Published totals differ / Totales distintos')
    if a.pairs:
        f=d/'FARO_pairs.csv';verify_hash(f,PAIRS);pairs={}
        with f.open(encoding='utf8',newline='') as h:
            for r in csv.DictReader(h):
                k=(r['family'],r['pair']);v=r['variant']
                slots=pairs.setdefault(k,{})
                check(v in ('1','2') and v not in slots and r['accepted'] in ('0','1'),'Pair format / Formato de par')
                forms=[r'.+ está en el (\w+)\.',r'(\w+) le entregó .+',r'Antes, .+ estaba en el (\w+)\.',r'.+ andá al (\w+) hasta .+',r'Es de (\w+)\.',r'Es de (\w+)\.',r'Para (\w+)\.',r'.+ quedó sobre el (\w+)\.']
                check(json.loads(r['turns_es'])[-1][1]==r['answer_es'],'Transcript mismatch / Respuesta distinta')
                m=re.fullmatch(forms[int(k[0])-1],r['answer_es'])
                correct=int(bool(m and m[1].casefold()==r['expected'].casefold()))
                check(correct==int(r['accepted']),'Pair score / Puntaje de par')
                slots[v]=correct
        check(len(pairs)==40 and all(len(x)==2 for x in pairs.values()),'Incomplete pairs / Pares incompletos')
        print('Published judgments / Evaluaciones publicadas',sum(sum(x.values()) for x in pairs.values()),'/ 80')
        print('Both accepted / Ambos aciertos',sum(all(x.values()) for x in pairs.values()),'/ 40')
    print('PASS: score reconciliation / Recuento verificado')
if __name__=='__main__':
    try:main()
    except Exception as exc:sys.exit('FAIL: '+str(exc))
