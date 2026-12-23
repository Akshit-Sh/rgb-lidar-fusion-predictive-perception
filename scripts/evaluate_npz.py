#!/usr/bin/env python3
"""Evaluate real saved predictions in NPZ; no predictions are fabricated."""
import argparse,pathlib,sys,csv,numpy as np
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'/'fusion_perception'))
from fusion_perception.metrics import binary_metrics
def main():
 p=argparse.ArgumentParser(); p.add_argument('--input',required=True); p.add_argument('--output',default=str(ROOT/'results'/'evaluation_metrics.csv')); a=p.parse_args()
 with np.load(a.input,allow_pickle=False) as d: pred,gt=d['pred'],d['gt']
 if pred.shape!=gt.shape or pred.ndim!=3 or pred.shape[1:]!=(20,20): raise ValueError('pred/gt must match Nx20x20')
 m=binary_metrics(pred,gt); out=pathlib.Path(a.output); out.parent.mkdir(parents=True,exist_ok=True)
 with out.open('w',newline='') as f: w=csv.DictWriter(f,fieldnames=m.keys()); w.writeheader(); w.writerow(m)
 print(m)
if __name__=='__main__': main()
