import json,unittest
from pathlib import Path
import numpy as np
from ml.conditions import target,measures,LABELS,infer,OUT,network,W,H,torch

class LabelTests(unittest.TestCase):
    def test_mapping(self):
        t=target('4 0.4 0.5 0.2 0.2\n7 0.4 0.5 0.2 0.2\n11 0.1 0.1 0.1 0.1\n13 0.9 0.8 0.1 0.1')
        self.assertEqual([name for name,active in zip(LABELS.values(),t.max((1,2))) if active],
            ['Caries','Apical periodontitis','Surgical device'])
        self.assertEqual(t.shape,network()(torch.zeros(1,1,H,W))[0].shape)
    def test_invalid(self):
        with self.assertRaises(ValueError):target('5 0.4 0.3 0 0.1')
        self.assertFalse(infer(np.zeros((48,48),dtype=np.uint8))['review'])
    def test_metrics(self):
        y=np.array([1,0,1,0])
        s=np.array([.9,.8,.7,.6])
        m=measures(y,s)
        self.assertAlmostEqual(m['ap'],5/6)
        self.assertEqual(m['threshold'],.7)
        self.assertAlmostEqual(m['f1'],.8)
        self.assertEqual(measures(y,np.ones(4))['ap'],.5)
        self.assertIsNone(measures(np.zeros(4),s)['ap'])
        self.assertEqual(measures(y,s,.85)['fn'],1)

class TrainedTests(unittest.TestCase):
    def test_manifest(self):
        m=json.loads((OUT/'condition_splits.json').read_text())
        self.assertEqual(len(m['train']),1000)
        self.assertEqual(len(set(sum(m.values(),[]))),sum(map(len,m.values())))
        report=json.loads((OUT/'conditions.json').read_text())
        for k in ['test','external']:
            self.assertEqual(len(report[k]),12)
            for name,row in report[k].items():
                self.assertEqual(row['total'],len(m[k]))
                self.assertEqual(row['threshold'],report['validation'][name]['threshold'])
    def test_api(self):
        from test_flow import app,TestClient
        with TestClient(app,headers={'x-dental':'1'}) as client:
            endpoint='/api/v1/conditions/demo'
            self.assertEqual(client.post(endpoint).status_code,401)
            client.post('/api/v1/auth/login',json={'password':'test-only'})
            report=client.get('/api/v1/models').json()['conditions']
            result=client.post(endpoint).json()
            self.assertTrue(set(result['review']).isdisjoint(result['withheld']))
            self.assertEqual(set(result['withheld']),{k for k,v in report['validation'].items() if not v['enabled'] or k in report['hold']})
            self.assertEqual(result,client.post(endpoint).json())
            self.assertEqual(client.post('/api/v1/conditions/missing').status_code,404)
if __name__=='__main__':unittest.main(verbosity=2)

