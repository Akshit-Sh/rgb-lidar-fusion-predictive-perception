#!/usr/bin/env python3
"""Generate a deterministic, explicitly synthetic paired RGB/LiDAR occupancy dataset.

This is a procedural sensor surrogate, NOT a Gazebo capture and NOT the historical
72,000-frame dataset described in the thesis. Episodes are independent split units.
"""
from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path
import numpy as np

WORLD = 10.0
RANGE_MAX = 5.0
N_RAYS = 360
GRID = 20
CELL = 0.25
IMAGE = 64

def ray_circle(origin, angles, centers, radii):
    dirs = np.stack([np.cos(angles), np.sin(angles)], axis=1)
    best = np.full(len(angles), RANGE_MAX, np.float32)
    for (cx, cy), radius in zip(centers, radii):
        rel = np.array([cx, cy], np.float32) - origin
        proj = dirs @ rel
        disc = proj * proj - (rel @ rel - radius * radius)
        valid = (disc >= 0) & (proj > 0)
        t = proj - np.sqrt(np.maximum(disc, 0))
        best = np.where(valid & (t < best), t, best)
    # Axis-aligned world boundary intersection.
    for k, d in enumerate(dirs):
        tx = ((WORLD/2 if d[0] > 0 else -WORLD/2) - origin[0]) / d[0] if abs(d[0]) > 1e-8 else RANGE_MAX
        ty = ((WORLD/2 if d[1] > 0 else -WORLD/2) - origin[1]) / d[1] if abs(d[1]) > 1e-8 else RANGE_MAX
        best[k] = min(best[k], tx if tx > 0 else RANGE_MAX, ty if ty > 0 else RANGE_MAX)
    return np.clip(best, 0.05, RANGE_MAX).astype(np.float32)

def make_frame(rng, centers, radii, pose):
    x, y, yaw = pose
    # Robot-centred local occupancy target, grid spans [-2.5, 2.5] m.
    edges = (np.arange(GRID) - GRID/2 + .5) * CELL
    xx, yy = np.meshgrid(edges, edges)
    wx = x + xx*np.cos(yaw) - yy*np.sin(yaw)
    wy = y + xx*np.sin(yaw) + yy*np.cos(yaw)
    occ = np.zeros((GRID, GRID), np.uint8)
    for (cx, cy), r in zip(centers, radii):
        occ[((wx-cx)**2 + (wy-cy)**2) <= r*r] = 1
    angles = yaw + np.linspace(-np.pi, np.pi, N_RAYS, endpoint=False)
    scan = ray_circle(np.array([x,y],np.float32), angles, centers, radii)
    # Deterministic top-down RGB sensor surrogate: free/occupied/wall colours plus noise.
    # Camera and LiDAR derive from the same scene geometry; this is not photorealistic.
    rgb = np.zeros((IMAGE, IMAGE, 3), np.uint8)
    rgb[:] = np.array([185, 195, 205], np.uint8)
    scale = IMAGE / (GRID*CELL)
    for (cx, cy), r in zip(centers, radii):
        dx, dy = cx-x, cy-y
        lx = (dx*np.cos(yaw)+dy*np.sin(yaw))
        ly = (-dx*np.sin(yaw)+dy*np.cos(yaw))
        px = int((lx/CELL + GRID/2)*scale)
        py = int((ly/CELL + GRID/2)*scale)
        pr = max(1, int(r/CELL*scale))
        yy0, xx0 = np.ogrid[:IMAGE,:IMAGE]
        mask = (xx0-px)**2+(yy0-py)**2 <= pr*pr
        rgb[mask] = np.array([55, 65, 75], np.uint8)
    # Add low-amplitude independent sensor noise without changing labels.
    noise = rng.normal(0, 2.0, rgb.shape)
    rgb = np.clip(rgb.astype(np.float32)+noise,0,255).astype(np.uint8)
    return rgb, scan, occ

def sha256(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''): h.update(b)
    return h.hexdigest()

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--output',default='data/synthetic_72k')
    ap.add_argument('--episodes',type=int,default=120)
    ap.add_argument('--frames-per-episode',type=int,default=600)
    ap.add_argument('--seed',type=int,default=232)
    ap.add_argument('--overwrite',action='store_true')
    args=ap.parse_args()
    out=Path(args.output)
    if out.exists() and any(out.iterdir()) and not args.overwrite:
        raise SystemExit(f'{out} is not empty; choose another path or pass --overwrite')
    out.mkdir(parents=True,exist_ok=True)
    # Episode-disjoint split exactly matching the 70/15/15 proportions.
    ntr=int(args.episodes*.70); nva=int(args.episodes*.15)
    splits={'train':list(range(ntr)), 'validation':list(range(ntr,ntr+nva)), 'test':list(range(ntr+nva,args.episodes))}
    episode_split={e:s for s,ids in splits.items() for e in ids}
    angles=np.linspace(-np.pi,np.pi,N_RAYS,endpoint=False)
    del angles
    manifest={'dataset_name':'procedural_rgb_lidar_occupancy_surrogate','status':'SYNTHETIC_NOT_GAZEBO_NOT_ORIGINAL','seed':args.seed,'episodes':args.episodes,'frames_per_episode':args.frames_per_episode,'total_frames':args.episodes*args.frames_per_episode,'sensor_surrogate':{'camera':'64x64 top-down RGB raster derived from analytic obstacle geometry; not a physical camera model','lidar':f'{N_RAYS}-ray 2-D analytic circle ray-caster, metres, max {RANGE_MAX}','occupancy':f'{GRID}x{GRID} robot-centred binary grid, {CELL} m cells'},'split_unit':'episode','split_episode_ids':splits,'files':[]}
    for ep in range(args.episodes):
        rng=np.random.default_rng(args.seed+ep)
        count=int(rng.integers(5,11))
        centers=rng.uniform(-4.2,4.2,(count,2)).astype(np.float32)
        radii=rng.uniform(.18,.42,count).astype(np.float32)
        cams=np.empty((args.frames_per_episode,IMAGE,IMAGE,3),np.uint8)
        lidars=np.empty((args.frames_per_episode,N_RAYS),np.float32)
        occs=np.empty((args.frames_per_episode,GRID,GRID),np.uint8)
        # Smooth deterministic trajectory inside the bounded arena.
        phase=rng.uniform(-np.pi,np.pi); amp=rng.uniform(.7,1.8)
        for t in range(args.frames_per_episode):
            u=t/max(1,args.frames_per_episode-1)
            px=amp*np.cos(2*np.pi*u+phase); py=.65*amp*np.sin(4*np.pi*u+phase)
            yaw=np.arctan2(.65*amp*4*np.pi*np.cos(4*np.pi*u+phase),-amp*2*np.pi*np.sin(2*np.pi*u+phase))
            cams[t],lidars[t],occs[t]=make_frame(rng,centers,radii,(px,py,yaw))
        name=f'episode_{ep:03d}.npz'; path=out/name
        np.savez_compressed(path,camera=cams,lidar=lidars,occupancy=occs)
        manifest['files'].append({'file':name,'episode_id':ep,'split':episode_split[ep],'frames':args.frames_per_episode,'sha256':sha256(path),'bytes':path.stat().st_size})
        print(f'[{ep+1}/{args.episodes}] {name} ({path.stat().st_size/1e6:.1f} MB)')
    mpath=out/'manifest.json'; mpath.write_text(json.dumps(manifest,indent=2)+'\n')
    print(f"Generated {manifest['total_frames']} synthetic frames in {out}; manifest SHA256 {sha256(mpath)}")
if __name__=='__main__': main()
