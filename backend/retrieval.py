import math,re
from collections import Counter
from difflib import SequenceMatcher

def tokens(s):
    return re.findall(r'\w{3,}',s.lower())
def retrieve(query,doc):
    rows=[]
    for page,text in enumerate(doc['body'].split('\f'),1):
        for line in text.splitlines():
            for start in range(0,len(line),650):
                chunk=line[start:start+750]
                if chunk.strip():rows.append((page,chunk,Counter(tokens(chunk))))
    if not rows:return []
    terms=set(tokens(query))-set('the for which what are does this with supporting section'.split())
    if terms & {'restorations','filling'}:terms.add('restoration')
    mean=sum(sum(r[2].values()) for r in rows)/len(rows) or 1
    def vector(s):
        s=s.lower()
        return Counter(s[i:i+3] for i in range(len(s)-2))
    def norm(v):return math.sqrt(sum(x*x for x in v.values())) or 1
    q=vector(query)
    df=Counter(t for _,_,r in rows for t in r if t in terms)
    bm,cos={},{}
    for i,(_,line,r) in enumerate(rows):
        if not terms.intersection(r):continue
        bm[i]=sum(math.log(1+(len(rows)-df[t]+.5)/(df[t]+.5))*r[t]*2.2/(r[t]+1.2*(.25+.75*sum(r.values())/mean)) for t in terms if r[t])
        v=vector(line)
        cos[i]=sum(q[k]*v[k] for k in q)/(norm(q)*norm(v))
    fused=Counter()
    for scores in [bm,cos]:
        for rank,i in enumerate(sorted(scores,key=scores.get,reverse=True),1):fused[i]+=1/(60+rank)
    best=[i for i,_ in fused.most_common(16)]
    best.sort(key=lambda i:(len(terms.intersection(rows[i][2])),fused[i]),reverse=True)
    return [f"{doc['name']} • v{doc['id']} p.{rows[i][0]} — {rows[i][1]}" for i in best[:4]]
