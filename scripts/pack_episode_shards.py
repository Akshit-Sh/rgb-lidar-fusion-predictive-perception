#!/usr/bin/env python3
"""Pack one manifest-defined episode split into the single-NPZ training format."""
import argparse, json
from pathlib import Path
import numpy as np

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dataset-dir',required=True)
    p.add_argument('--split',choices=['train','validation','test'],required=True)
    p.add_argument('--output',required=True)
    a=p.parse_args()
    root=Path(a.dataset_dir); manifest=json.loads((root/'manifest.json').read_text())
    records=[r for r in manifest['files'] if r['split']==a.split]
    if not records: raise SystemExit(f"No episode shards for split={a.split}")
    cams=[]; scans=[]; labels=[]
    for rec in records:
        with np.load(root/rec['file']) as d:
            cams.append(d['camera']); scans.append(d['lidar']); labels.append(d['occupancy'])
    out=Path(a.output); out.parent.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(out,camera=np.concatenate(cams),lidar=np.concatenate(scans),occupancy=np.concatenate(labels))
    print(f"packed_split={a.split} episodes={len(records)} frames={sum(x.shape[0] for x in cams)} output={out}")
if __name__=='__main__': main()
