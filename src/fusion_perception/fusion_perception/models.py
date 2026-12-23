import torch
from torch import nn

class CameraCNN(nn.Module):
    """RGB encoder: 256x256x3 input, 512-D feature and 20x20 occupancy."""
    def __init__(self):
        super().__init__()
        self.backbone=nn.Sequential(nn.Conv2d(3,32,3,padding=1),nn.ReLU(),
          nn.Conv2d(32,64,3,padding=1),nn.ReLU(),nn.MaxPool2d(2),
          nn.Conv2d(64,128,3,padding=1),nn.ReLU(),nn.MaxPool2d(2),
          nn.AdaptiveAvgPool2d((4,4)),nn.Flatten())
        self.feature=nn.Linear(128*4*4,512)
        self.occupancy=nn.Linear(512,400)
    def forward(self,x):
        f=self.feature(self.backbone(x))
        return f,torch.sigmoid(self.occupancy(f)).view(-1,20,20)

class LidarCNN(nn.Module):
    """1-D range encoder producing a 256-D feature and occupancy estimate."""
    def __init__(self):
        super().__init__()
        self.backbone=nn.Sequential(nn.Conv1d(1,32,3,padding=1),nn.ReLU(),
          nn.Conv1d(32,64,3,padding=1),nn.ReLU(),nn.MaxPool1d(2),
          nn.Conv1d(64,128,3,padding=1),nn.ReLU(),
          nn.AdaptiveAvgPool1d(4),nn.Flatten())
        self.feature=nn.Linear(128*4,256)
        self.occupancy=nn.Linear(256,400)
    def forward(self,x):
        f=self.feature(self.backbone(x))
        return f,torch.sigmoid(self.occupancy(f)).view(-1,20,20)

class FusionModel(nn.Module):
    """512-D + 256-D features -> 768-D -> FC256 -> FC128 -> 20x20."""
    def __init__(self):
        super().__init__()
        self.head=nn.Sequential(nn.Linear(768,256),nn.ReLU(),
          nn.Linear(256,128),nn.ReLU(),nn.Linear(128,400),nn.Sigmoid())
    def forward(self,camera_feature,lidar_feature):
        if camera_feature.shape[-1]!=512 or lidar_feature.shape[-1]!=256:
            raise ValueError("Expected 512-D camera and 256-D LiDAR features")
        return self.head(torch.cat((camera_feature,lidar_feature),dim=-1)).view(-1,20,20)
