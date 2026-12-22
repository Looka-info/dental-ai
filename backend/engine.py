import re,uuid,time
from pydantic import BaseModel,Field
from typing import Literal

class Note(BaseModel):
    text:str=Field(max_length=12000)
    system:Literal['Universal','FDI']='Universal'

def convert(n,system):
    if system=='FDI':
        q,d=divmod(n,10)
        if q not in range(1,5) or d not in range(1,9): raise ValueError('Invalid permanent FDI tooth')
        return [9-d,8+d,25-d,24+d][q-1]
    if not 1<=n<=32: raise ValueError('Invalid Universal tooth')
    return n

def extract(note):
    rows=[]
    for m in re.finditer(r'[^.!?\n]+[.!?]?',note.text):
        s=m.group()
        def match(pattern):
            hit=re.search(pattern,s,re.I)
            return hit[0].lower() if hit else None
        teeth=re.findall(r'(?:#|tooth\s+)(\d+)\b',s,re.I)
        for n in teeth or [None]:
            row=dict(tooth_number=convert(int(n),note.system) if n else None,
                finding=match('caries|fracture|bone loss|abscess|decay|missing tooth'),
                surface=match('distal|mesial|occlusal|lingual|buccal'),
                symptom=match('pain|sensitivity|swelling'),date=match(r'\d{4}-\d\d-\d\d'),
                procedure=match('(composite )?restoration|extraction|crown|root canal'),
                certainty='negated' if match(r'\b(no|denies|without|negative for)\b') else 'suspected' if match('suspect|possible|unclear|may be') else 'stated',
                historical=bool(match('history|previous|prior')),source=s,start=m.start(),end=m.end())
            if match('recommend|plan') and row['procedure']:
                (rows[-1] if rows and not n else row)['recommended_procedure']=row['procedure']
            rows.append(row)
    return rows

class Case(BaseModel):
    patient:str
    date:__import__('datetime').date
    notes:str=Field('',max_length=12000)
    system:Literal['Universal','FDI']='Universal'
    image:str=''
    annotation:int|None=Field(None,ge=1,le=32)
    claim:int|None=Field(None,ge=1,le=32)
    procedure:str=Field('',max_length=200)
    plan:str=Field('',max_length=500)
    reference:str=Field('',max_length=100)
    policy:int=1
    x:float=Field(.42,ge=0,le=1)
    y:float=Field(.48,ge=0,le=1)

def verify(c,history,policy,score=None):
    start=time.perf_counter()
    rows=extract(Note(text=c.notes,system=c.system))
    refs={'Annotation':[c.annotation] if c.annotation and c.image else [],
          'Notes':sorted({r['tooth_number'] for r in rows if r['tooth_number']}),
          'Claim':[c.claim] if c.claim else [],
          'Plan':[convert(int(i),c.system) for i in re.findall(r'#(\d+)',c.plan)]}
    issues=[]
    def flag(title,detail,priority='Medium'):
        issues.append(dict(id=uuid.uuid4().hex,title=title,detail=detail,priority=priority,status='Pending',
            action='Verify original sources with a reviewer before proceeding.',uncertainty='Rule match only',sources=refs))
    sets=[set(v) for v in refs.values() if v]
    if sets and not set.intersection(*sets):
        flag('Tooth number mismatch','Cross-modal tooth number inconsistency detected. '+ ' · '.join(k+' '+', '.join('#'+str(i) for i in v) for k,v in refs.items() if v)+'. Human verification required.','High')
    if not refs['Notes']: flag('Missing documentation','No explicit tooth reference in notes.')
    if not c.image: flag('Missing radiograph','No radiograph attached.')
    elif not c.annotation: flag('Missing annotation','No tooth linked to image.')
    if c.claim and c.procedure and c.procedure.lower() not in (c.notes+' '+c.plan).lower(): flag('Unsupported procedure',c.procedure)
    if c.claim and not c.procedure: flag('Incomplete claim','Procedure missing.')
    if c.claim and 'plan required' in policy.lower() and not c.plan.strip(): flag('Policy documentation gap','Plan required by selected policy.')
    if score is not None and score<.6: flag('Low synthetic score',str(score)+' • demonstration only')
    for h in history:
        if c.reference and h['reference']==c.reference: flag('Duplicate claim',c.reference+' also in case '+str(h['id']),'High')
        if h['date']<str(c.date) and h['claim']==c.claim and c.claim and h['procedure'].lower()=='extraction': flag('Check treatment history','Earlier extraction claim in case '+str(h['id']))
    for r in rows:
        if r['date'] and r['date']>str(c.date): flag('Check examination date',r['source'])
        if r['finding'] and r['certainty']=='negated' and any(t['finding']==r['finding'] and t['tooth_number']==r['tooth_number'] and t['certainty']=='stated' for t in rows): flag('Conflicting statements',r['source'],'High')
    return dict(**c.model_dump(mode='json'),entities=rows,refs=refs,issues=issues,score=score,ms=round(1000*(time.perf_counter()-start),3),status='Pending',policy_excerpt=policy[:600],model='Rules 1.0 • clinical vision unavailable')
