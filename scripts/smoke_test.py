#!/usr/bin/env python3
"""Synthetic software smoke test only; never cite as experimental project evidence."""
import sys,pathlib,json
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'src'/'fusion_perception'))
import numpy as np,torch
from fusion_perception.models import CameraCNN,LidarCNN,FusionModel
from fusion_perception.metrics import binary_metrics
torch.manual_seed(7)
cm,lm,fm=CameraCNN().eval(),LidarCNN().eval(),FusionModel().eval()
with torch.no_grad():
 cf,co=cm(torch.rand(1,3,256,256)); lf,lo=lm(torch.rand(1,1,360)); out=fm(cf,lf)
assert cf.shape==(1,512) and lf.shape==(1,256) and out.shape==(1,20,20)
gt=np.zeros((20,20)); gt[5:10,5:10]=1
print(json.dumps({"status":"PASS","notice":"Synthetic smoke test only, not research evidence",
 "camera_feature":list(cf.shape),"lidar_feature":list(lf.shape),"fusion_grid":list(out.shape),
 "synthetic_metrics":binary_metrics((out[0].numpy()>.5),gt)},indent=2))
