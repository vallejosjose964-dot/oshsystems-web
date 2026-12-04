"""Python 3.10+. Run beside FARO_v2_records.jsonl.gz with the two original ZIPs as arguments in paper order."""
import sys,zipfile,hashlib,json,gzip,re,collections,pathlib
P=pathlib.Path
def digest(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest() if hasattr(hashlib,'file_digest') else hashlib.sha256(f.read()).hexdigest()
def check(ok):
 if not ok:raise ValueError('Integrity or alignment check failed')
def source(archive,k,depth,split):
 sub={'rt':'original','ow':'OWA','cw':'CWA','ab':'OWA'}[k]
 suffix='/'+sub+'/'+depth+'/'+{'rt':'','ow':'meta-','cw':'meta-','ab':'meta-abduct-'}[k]+split+'.jsonl'
 fs=[x for x in archive.namelist() if 'MACOSX' not in x and x.endswith(suffix)]
 if len(fs)!=1:raise ValueError(suffix)
 with archive.open(fs[0]) as f:
  for line in f:yield json.loads(line)
def ref(s):
 s=re.sub(r'\((rule\d+) % int\d+\)',r'\1',s)
 tokens=iter(re.findall(r'\(|\)|->|\w+',s))
 def walk(t):
  if t!='(':return t
  a=[]
  while (n:=next(tokens))!=')':a.append(walk(n))
  if len(a)==3 and a[1]=='->':
   body=a[0] if isinstance(a[0],list) else [a[0]]
   return a[2]+'('+','.join(sorted(body))+')'
  return a
 return walk(next(tokens))
def fact(text):
 s=re.sub('^(the )?','',text.lower().strip(' .'))
 s=re.sub(' (cannot|can not) fly$',' is not flying',s).replace(' can fly',' is flying')
 m=re.fullmatch(r'(.+?) (?:is|are) (not )?(.+)',s)
 if m:return [m[1],'is',m[3],not m[2]]
 a,n,v,b=re.fullmatch(r'(.+?) ((?:do|does) not )?(\w+(?: through)?) the (.+)',s).groups()
 if not n:v={'has':'have','runs through':'run through'}.get(v,v.removesuffix('s'))
 return [a,v,b,not n]
def groups():
 for dep in ['depth-'+i for i in '01235']+['birds-electricity','NatLang']:
  for k in ['rt','ow','cw','ab']:yield dep,k,False
 for split in ['dev','train']:
  for k in ['ow','ab']:yield 'NatLang-'+split,k,False
 for dep in ['NatLang','depth-5']:yield dep,'ow',True
def docs(z,dep,k,stress):
 for d in source(z,k,'NatLang' if dep.startswith('NatLang-') else dep,dep.split('-')[1] if dep.startswith('NatLang-') else 'test'):
  if stress and not re.search(r'\b(alan|bob|charlie|dave|eric|fred|gary|harry|anne|erin|fiona)\b',d['theory'],re.I):continue
  yield d
# Public input transformations. NatLang uses each question in isolation.
import random
def mutate(d,dep,fresh=False):
 rng=random.Random(('independent-alias-round-B-' if fresh else 'FARO-20261204-')+d['id'])
 names={n:(''.join(rng.choices('abcdefghijklmnopqrstuvwxyz',k=rng.randint(5,11))).capitalize() if fresh else 'Z'+''.join(rng.choices('abcdefghijklmnopqrstuvwxy',k=8))) for n in 'alan bob charlie dave eric fred gary harry anne erin fiona'.split()}
 def rename(t):return re.sub(r'\b(?:'+'|'.join(names)+r')\b',lambda m:names[m[0].lower()],t,flags=re.I)
 t,qs=d['theory'],[q['question'] for q in d['questions'].values()];t=rename(t);qs=list(map(rename,qs))
 if dep=='NatLang':return t,qs
 parts=t.strip('.').split('. ');rng.shuffle(parts)
 def rewrite(x):
  if x.startswith('If ') and ' then ' in x:
   a,b=x[3:].split(' then ');return rng.choice(['Whenever '+a+', '+b,b+' provided that '+a,'Provided that '+a+', '+b])
  return 'We know that '+x
 def query(q):
  q=q.strip('.')
  if ' is ' in q and rng.randrange(2):return 'Is '+' '.join(q.split(' is '))+'?'
  return 'Is it true that '+q.replace(' does not '," doesn\'t ").replace(' is not '," isn\'t ")+'?'
 return '. '.join(map(rewrite,parts))+'.',list(map(query,qs))

if __name__=='__main__':
 rt,pw=sys.argv[1:]
 file=P(__file__).with_name('FARO_v2_records.jsonl.gz')
 for p,h in zip([rt,pw,file],['080c8bca836603d9fea040e5a242bbd281f631255ca83428b7141ebf7f3deb0c', 'bbc5694901e8306d0bd659aa1ad53ccfd02c201864f4b320ffa3777827d1fc26', 'af26054257188804de158a11b78097b0046c932eb5abd34be79392430ed9ddd6'],strict=True):check(digest(p)==h)
 archives=list(map(zipfile.ZipFile,[rt,pw]))
 with gzip.open(file,'rt') as f:
  for dep,k,stress in groups():
   c=collections.Counter()
   for d in docs(archives[int(k!='rt')],dep,k,stress):
    tag,id_,pred=json.loads(next(f));check([tag,id_]==[k+('-renamed' if stress else ''),d['id']])
    qs=d['questions'] if k=='rt' else d['abductions' if k=='ab' else 'questions'].values()
    for j,(q,(p,t)) in enumerate(zip(qs,pred,strict=True)):
     gold=sorted(fact(x['text']) for x in q['answers']) if k=='ab' else str(q['label' if k=='rt' else 'answer'])
     c['total']+=1;c['correct']+=p==gold
     if p!=gold:print('miss',id_,j+1,p,gold)
     if k=='ab':c['nonempty']+=bool(gold);c['facts']+=len(gold)
     if k=='ow' and dep.startswith('depth') and not stress and gold!='Unknown':
      c['trees']+=1;c['match']+=t in [ref(x['representation']) for x in q['proofsWithIntermediates']]
   print(dep,tag,dict(c),flush=True)
  for variant,dep in [('new','depth-5'),('new','NatLang'),('fresh','NatLang')]:
   c=collections.Counter()
   for d in source(archives[1],'ow',dep,'test'):
    tag,id_,pred=json.loads(next(f));check([tag,id_]==[variant+'-'+dep,d['id']])
    for j,(q,p) in enumerate(zip(d['questions'].values(),pred,strict=True)):
     gold=str(q['answer']);c['total']+=1;c['correct']+=p==gold
     if p!=gold:print('miss',id_,j+1,p,gold)
   print(variant,dep,dict(c))
  check(not f.read())
