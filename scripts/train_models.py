#!/usr/bin/env python3
"""Train a reconstructed camera, LiDAR or joint fusion model on a paired NPZ."""
import argparse
import hashlib
import json
import pathlib
import random
import sys

import numpy as np
import torch
from torch.utils.data import DataLoader, Dataset, random_split

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "fusion_perception"))
from fusion_perception.data_io import load_dataset
from fusion_perception.models import CameraCNN, LidarCNN, FusionModel
from fusion_perception.preprocess import preprocess_camera, preprocess_lidar


class PairedDataset(Dataset):
    def __init__(self, camera, lidar, occupancy):
        self.camera, self.lidar, self.occupancy = camera, lidar, occupancy

    def __len__(self):
        return len(self.occupancy)

    def __getitem__(self, index):
        image = preprocess_camera(self.camera[index])[0]
        scan = preprocess_lidar(self.lidar[index])[0]
        label = torch.from_numpy(self.occupancy[index])
        return image, scan, label


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset", required=True)
    p.add_argument("--config", choices=["camera", "lidar", "fusion"], required=True)
    p.add_argument("--validation-dataset", default=None, help="Optional episode-disjoint validation NPZ")
    p.add_argument("--epochs", type=int, default=10)
    p.add_argument("--batch-size", type=int, default=16)
    p.add_argument("--lr", type=float, default=1e-3)
    p.add_argument("--validation-fraction", type=float, default=0.15)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--output", default=str(ROOT / "models"))
    a = p.parse_args()
    if a.epochs < 1 or a.batch_size < 1 or not 0 < a.validation_fraction < 1:
        p.error("epochs/batch-size must be positive and validation-fraction must be in (0,1)")

    random.seed(a.seed)
    np.random.seed(a.seed)
    torch.manual_seed(a.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(a.seed)

    camera, lidar, occupancy = load_dataset(a.dataset)
    ds = PairedDataset(camera, lidar, occupancy)
    if a.validation_dataset:
        vc, vl, vo = load_dataset(a.validation_dataset)
        train_ds, val_ds = ds, PairedDataset(vc, vl, vo)
        split_policy = "explicit_episode_disjoint_validation_dataset"
    else:
        n_val = max(1, int(round(len(ds) * a.validation_fraction)))
        if n_val >= len(ds):
            p.error("dataset must contain at least two samples")
        train_ds, val_ds = random_split(
            ds, [len(ds) - n_val, n_val],
            generator=torch.Generator().manual_seed(a.seed),
        )
        split_policy = "deterministic_random_sample_split_not_episode_level"
    train_loader = DataLoader(train_ds, batch_size=a.batch_size, shuffle=True)
    val_loader = DataLoader(val_ds, batch_size=a.batch_size, shuffle=False)

    camera_model, lidar_model, fusion_model = CameraCNN(), LidarCNN(), FusionModel()
    if a.config == "camera":
        models = [camera_model]
    elif a.config == "lidar":
        models = [lidar_model]
    else:
        models = [camera_model, lidar_model, fusion_model]
    params = [param for model in models for param in model.parameters()]
    optimizer = torch.optim.Adam(params, lr=a.lr)
    loss_fn = torch.nn.BCELoss()

    def forward(batch):
        images, scans, labels = batch
        if a.config == "camera":
            _, prediction = camera_model(images)
        elif a.config == "lidar":
            _, prediction = lidar_model(scans)
        else:
            camera_feature, _ = camera_model(images)
            lidar_feature, _ = lidar_model(scans)
            prediction = fusion_model(camera_feature, lidar_feature)
        return loss_fn(prediction, labels), prediction

    for epoch in range(a.epochs):
        for model in models:
            model.train()
        train_loss = 0.0
        for batch in train_loader:
            optimizer.zero_grad(set_to_none=True)
            loss, _ = forward(batch)
            loss.backward()
            optimizer.step()
            train_loss += loss.item() * len(batch[2])
        for model in models:
            model.eval()
        val_loss = 0.0
        with torch.no_grad():
            for batch in val_loader:
                loss, _ = forward(batch)
                val_loss += loss.item() * len(batch[2])
        print(f"epoch={epoch + 1} train_loss={train_loss / len(train_ds):.6f} "
              f"validation_loss={val_loss / len(val_ds):.6f}")

    output = pathlib.Path(a.output)
    output.mkdir(parents=True, exist_ok=True)
    checkpoints = {}
    if a.config in ("camera", "fusion"):
        checkpoints["camera"] = output / "camera_encoder_reconstructed.pt"
        torch.save(camera_model.state_dict(), checkpoints["camera"])
    if a.config in ("lidar", "fusion"):
        checkpoints["lidar"] = output / "lidar_encoder_reconstructed.pt"
        torch.save(lidar_model.state_dict(), checkpoints["lidar"])
    if a.config == "fusion":
        checkpoints["fusion"] = output / "fusion_head_reconstructed.pt"
        torch.save(fusion_model.state_dict(), checkpoints["fusion"])
    checkpoint = next(iter(checkpoints.values()))
    metadata = {
        "status": "reconstructed_training_run_not_manuscript_reproduction",
        "config": a.config, "epochs": a.epochs, "batch_size": a.batch_size,
        "learning_rate": a.lr, "validation_fraction": a.validation_fraction,
        "seed": a.seed, "samples": len(ds), "train_samples": len(train_ds),
        "validation_samples": len(val_ds), "dataset_sha256": sha256(a.dataset),
        "checkpoints": {name: {"file": path.name, "sha256": sha256(path)}
                        for name, path in checkpoints.items()},
        "split_policy": split_policy,
        "validation_dataset_sha256": sha256(a.validation_dataset) if a.validation_dataset else None,
    }
    metadata_path = output / f"{a.config}_training_metadata.json"
    metadata_path.write_text(json.dumps(metadata, indent=2) + "\n")
    for name, path in checkpoints.items():
        print(f"{name}_checkpoint={path}")
    print(f"metadata={metadata_path}")


if __name__ == "__main__":
    main()
