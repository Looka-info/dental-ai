import os,tempfile,unittest
from pathlib import Path
from fastapi.testclient import TestClient
import uuid
from types import SimpleNamespace
tmp=SimpleNamespace(name='data/test-'+uuid.uuid4().hex)
os.environ.update(DG_DATA=tmp.name,DG_PASSWORD='test-only')
from backend.main import app
from backend.engine import extract,Note,convert
class Flow(unittest.TestCase):
 def setUp(self):
    self.client=TestClient(app,base_url='http://testserver/api/v1/',headers={'x-dental':'1'})
    self.get=self.client.get
    self.post=self.client.post
    self.assertEqual(self.get('cases').status_code,401)
    self.assertEqual(self.post('auth/login',json={'password':'test-only'}).status_code,200)
 def test_extract(self):
    n=Note(text='Suspected distal caries on tooth #15. Composite restoration recommended.')
    r=extract(n)[0]
    self.assertEqual((r['finding'],r['surface'],r['recommended_procedure']),('caries','distal','composite restoration'))
    self.assertEqual(len({convert(q*10+i,'FDI') for q in range(1,5) for i in range(1,9)}),32)
    self.assertEqual(extract(Note(text='No pain #14'))[0]['certainty'],'negated')
 def test_bad(self):
    self.assertEqual(self.post('radiographs/upload',files={'file':('x.jpg',b'bad')}).status_code,422)
    self.assertEqual(self.post('clinical/extract',json={'text':'#99'}).status_code,422)
    self.assertIn('U-Net',self.get('models').json()['vision'])
    from PIL import Image
    import io,numpy as np
    mask=Image.open(io.BytesIO(self.get('masks/demo').content))
    self.assertEqual(mask.size,(640,320))
    self.assertTrue(np.array_equal(np.asarray(mask)[:,:,3],np.asarray(Image.open('models/prediction.png'))))
 def test_retrieve(self):
    self.assertIn('Section 4',self.post('retrieval/search',json={'id':1,'query':'restoration'}) .json()[0])
    self.assertEqual(self.post('assistant/chat',json={'id':1,'query':'unrelated'}).json(),['Insufficient evidence'])
 def test_workflow(self):
    self.assertEqual(self.get('cases/1').json()['refs'],dict(Annotation=[14],Notes=[15],Claim=[16],Plan=[]))
    p=self.post('patients',json={'name':'Test Alias'}).json()
    k=self.post('radiographs/upload',files={'file':('sample.png',Path(tmp.name,'demo.png').read_bytes())}).json()
    self.assertIsNone(self.post('radiographs/analyze?key='+k).json()['prediction'])
    c=self.post('cases',json=dict(patient=p['id'],date='2026-01-01',notes='Restoration #14',plan='Restoration',claim=16,procedure='Restoration',image=k,annotation=14)).json()
    self.assertEqual(c['issues'][0]['title'],'Tooth number mismatch')
    i=str(c['id'])
    c['claim']=14
    self.assertEqual(self.post('verification/run?id='+i,json=c).json()['issues'],[])
    self.post('reviews?id='+i,json={'status':'Reviewed','comment':'verified'})
    self.assertEqual(self.get('cases/'+i).json()['status'],'Reviewed')
    self.assertTrue(self.get('reports/'+i+'/pdf').content.startswith(b'%PDF'))
    for fmt in ['html','csv','json']:self.assertIn('verified',self.get('reports/'+i+'?fmt='+fmt).text)
if __name__=='__main__':unittest.main(verbosity=2)



