import json
import subprocess
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]

def test_generator_emits_paired_episode_shards(tmp_path):
    out = tmp_path / 'dataset'
    subprocess.run([
        sys.executable, str(ROOT / 'scripts' / 'generate_synthetic_dataset.py'),
        '--output', str(out), '--episodes', '10', '--frames-per-episode', '2', '--seed', '19'
    ], check=True, capture_output=True, text=True)
    manifest = json.loads((out / 'manifest.json').read_text())
    assert manifest['status'] == 'SYNTHETIC_NOT_GAZEBO_NOT_ORIGINAL'
    assert manifest['total_frames'] == 20
    assert len(manifest['files']) == 10
    assert [len(manifest['split_episode_ids'][k]) for k in ('train','validation','test')] == [7,1,2]
    for record in manifest['files']:
        d = np.load(out / record['file'])
        assert d['camera'].shape == (2,64,64,3)
        assert d['lidar'].shape == (2,360)
        assert d['occupancy'].shape == (2,20,20)
        assert set(np.unique(d['occupancy'])).issubset({0,1})
