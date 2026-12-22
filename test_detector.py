import unittest
from ml.detector import *
class DetectorTests(unittest.TestCase):
    def test_single_and_duplicate(self):
        gt=[[[4,.5,.5,.2,.1]]]
        boxes=[[[4,.99,.4,.45,.2,.1],[4,.85,.4,.45,.2,.1],[5,.9,.4,.45,.2,.1]]]
        v=evaluate(boxes,gt,settings={k:{'threshold':.2} for k in NAMES})
        self.assertEqual((v['Caries']['tp'],v['Caries']['fp'],v['Caries']['ap']),(1,1,1))
        self.assertIsNone(v['Bone resorption']['ap'])
        self.assertEqual(v['Bone resorption']['fp'],1)
    def test_miss(self):
        v=evaluate([[[4,.95,.1,.1,.1,.1]]],[[[4,.7,.7,.1,.1]]])
        self.assertEqual(v['Caries']['ap'],0)
        self.assertEqual(v['Caries']['fn'],1)
    def test_roundtrip(self):
        boxes=[[[3,.42,.51,.15,.09],[1,.42,.51,.15,.09],[4,.1,.9,.02,.04]]]
        ind,t=encode(boxes)
        out=torch.zeros(1,5,K,32,64)
        out[:,0]=-15
        for (n,c,y,x),v in zip(ind.T,t):
            out[n,0,c,y,x]=10
            out[n,1:,c,y,x]=v
        p=decode(out.flatten(1,2))
        self.assertEqual(len(p[0]),3)
        self.assertEqual(mean_ap(evaluate(p,boxes,.95)),1)
class InferenceTests(unittest.TestCase):
    def test_checkpoint(self):
        m,r=load_detector()
        self.assertEqual(r['runtime']['gradient_device'],'cuda:0')
        res=localize(cv2.imread(str(OUT/'panorama.png'),0))
        for box in res['boxes']:
            self.assertIn(box['label'],res['enabled'])
            self.assertTrue(0<=box['x']<box['x']+box['w']<=1)
            self.assertTrue(0<=box['y']<box['y']+box['h']<=1)
        self.assertRaises(ValueError,localize,np.zeros((48,48),np.uint8))
    def test_api(self):
        from test_flow import app,TestClient
        with TestClient(app,headers={'x-dental':'1'}) as client:
            endpoint='/api/v1/detections/demo'
            self.assertEqual(client.post(endpoint).status_code,401)
            client.post('/api/v1/auth/login',json={'password':'test-only'})
            r=client.post(endpoint)
            self.assertEqual(r.status_code,200)
            self.assertIn('boxes',r.json())
            self.assertEqual(client.post('/api/v1/detections/missing').status_code,404)
if __name__=='__main__':unittest.main()
