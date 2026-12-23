import numpy as np

class ConstantVelocityGridPredictor:
    """Transparent grid-centroid motion baseline; not a learned temporal network."""
    def predict(self,previous,current,steps=1):
        a=np.asarray(previous,dtype=np.float32); b=np.asarray(current,dtype=np.float32)
        if a.shape!=b.shape or a.ndim!=2: raise ValueError("Expected equal 2-D grids")
        def centroid(x):
            y,xs=np.where(x>=.5)
            return np.array([xs.mean(),y.mean()]) if len(xs) else np.array([np.nan,np.nan])
        c0,c1=centroid(a),centroid(b)
        if np.isnan(c0).any() or np.isnan(c1).any(): return b.copy()
        dx,dy=(c1-c0)*int(steps)
        yy,xx=np.indices(b.shape); sx=np.rint(xx-dx).astype(int); sy=np.rint(yy-dy).astype(int)
        valid=(sx>=0)&(sx<b.shape[1])&(sy>=0)&(sy<b.shape[0])
        out=np.zeros_like(b); out[valid]=b[sy[valid],sx[valid]]
        return out
