import numpy as np
from fusion_perception.metrics import binary_metrics
from fusion_perception.prediction import ConstantVelocityGridPredictor

def test_perfect_metrics():
 g=np.zeros((20,20)); g[3:7,3:7]=1
 m=binary_metrics(g,g)
 assert m['precision']==m['recall']==m['iou']==m['f1']==1
 assert m['tp']==16 and m['fp']==m['fn']==0

def test_shape_validation():
 try: binary_metrics(np.zeros((20,20)),np.zeros((10,10)))
 except ValueError: return
 assert False

def test_prediction_shape():
 a=np.zeros((20,20)); a[4:8,4:8]=1
 b=np.zeros((20,20)); b[4:8,5:9]=1
 assert ConstantVelocityGridPredictor().predict(a,b).shape==(20,20)
