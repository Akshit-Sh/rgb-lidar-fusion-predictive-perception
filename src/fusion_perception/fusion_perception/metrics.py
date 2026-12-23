import numpy as np

def binary_metrics(pred,gt,threshold=.5):
    p=np.asarray(pred)>=threshold; g=np.asarray(gt)>=threshold
    if p.shape!=g.shape: raise ValueError(f"Shape mismatch: {p.shape} vs {g.shape}")
    tp=int(np.logical_and(p,g).sum()); fp=int(np.logical_and(p,~g).sum())
    fn=int(np.logical_and(~p,g).sum()); tn=int(np.logical_and(~p,~g).sum())
    precision=tp/(tp+fp) if tp+fp else 0.
    recall=tp/(tp+fn) if tp+fn else 0.
    iou=tp/(tp+fp+fn) if tp+fp+fn else 0.
    f1=2*precision*recall/(precision+recall) if precision+recall else 0.
    return dict(tp=tp,fp=fp,fn=fn,tn=tn,precision=precision,recall=recall,iou=iou,f1=f1)
