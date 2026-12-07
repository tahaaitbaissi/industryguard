"""Round-4 deep models: LSTM, GRU, ResNet1D, InceptionTime (single network).

All follow the interface used by ig_core.train_nn: input [B, 1, L] -> logits
[B] for binary (n_classes=1) or [B, C] for multi-class.
"""
from __future__ import annotations
import torch
import torch.nn as nn


class LSTM1D(nn.Module):
    def __init__(self, hidden=64, layers=1, dropout=0.0, n_classes=1):
        super().__init__()
        self.rnn = nn.LSTM(1, hidden, num_layers=layers, batch_first=True,
                           dropout=dropout if layers > 1 else 0.0)
        self.drop = nn.Dropout(dropout)
        self.head = nn.Linear(hidden, n_classes)
        self.n_classes = n_classes

    def forward(self, x):
        h, _ = self.rnn(x.transpose(1, 2))      # [B, L, 1] -> [B, L, H]
        out = self.head(self.drop(h[:, -1]))
        return out.squeeze(-1) if self.n_classes == 1 else out


class GRU1D(nn.Module):
    def __init__(self, hidden=64, layers=1, dropout=0.0, n_classes=1):
        super().__init__()
        self.rnn = nn.GRU(1, hidden, num_layers=layers, batch_first=True,
                          dropout=dropout if layers > 1 else 0.0)
        self.drop = nn.Dropout(dropout)
        self.head = nn.Linear(hidden, n_classes)
        self.n_classes = n_classes

    def forward(self, x):
        h, _ = self.rnn(x.transpose(1, 2))
        out = self.head(self.drop(h[:, -1]))
        return out.squeeze(-1) if self.n_classes == 1 else out


class ResBlock1D(nn.Module):
    def __init__(self, ch, k=3, dropout=0.0):
        super().__init__()
        self.conv1 = nn.Conv1d(ch, ch, k, padding=k // 2)
        self.bn1 = nn.BatchNorm1d(ch)
        self.conv2 = nn.Conv1d(ch, ch, k, padding=k // 2)
        self.bn2 = nn.BatchNorm1d(ch)
        self.act = nn.ReLU()
        self.drop = nn.Dropout(dropout)

    def forward(self, x):
        h = self.act(self.bn1(self.conv1(x)))
        h = self.drop(h)
        h = self.bn2(self.conv2(h))
        return self.act(h + x)


class ResNet1D(nn.Module):
    """Wang et al. 2017 style ResNet: stem + three residual blocks + GAP."""
    def __init__(self, n_filters=64, n_blocks=3, kernel_size=8, dropout=0.0, n_classes=1):
        super().__init__()
        self.stem = nn.Sequential(nn.Conv1d(1, n_filters, kernel_size, padding=kernel_size // 2),
                                  nn.BatchNorm1d(n_filters), nn.ReLU())
        self.blocks = nn.Sequential(*[ResBlock1D(n_filters, 3, dropout)
                                      for _ in range(n_blocks)])
        self.head = nn.Linear(n_filters, n_classes)
        self.n_classes = n_classes

    def forward(self, x):
        h = self.blocks(self.stem(x)).mean(dim=-1)
        out = self.head(h)
        return out.squeeze(-1) if self.n_classes == 1 else out


class InceptionModule(nn.Module):
    def __init__(self, in_ch, out_ch=32, kernels=(9, 19, 39), bottleneck=32, dropout=0.0):
        super().__init__()
        self.bottleneck = nn.Conv1d(in_ch, bottleneck, 1) if in_ch > 1 else nn.Identity()
        b = bottleneck if in_ch > 1 else in_ch
        self.convs = nn.ModuleList([nn.Conv1d(b, out_ch, k, padding=k // 2)
                                    for k in kernels])
        self.pool = nn.Sequential(nn.MaxPool1d(3, stride=1, padding=1),
                                  nn.Conv1d(in_ch, out_ch, 1))
        self.bn = nn.BatchNorm1d(out_ch * (len(kernels) + 1))
        self.act = nn.ReLU()
        self.drop = nn.Dropout(dropout)

    def forward(self, x):
        z = self.bottleneck(x)
        outs = [self.act(c(z)) for c in self.convs]
        outs.append(self.act(self.pool(x)))
        return self.drop(self.act(self.bn(torch.cat(outs, dim=1))))


class Inception1D(nn.Module):
    """Single InceptionTime network (not the 5-model ensemble)."""
    def __init__(self, n_filters=32, n_modules=3, kernels=(9, 19, 39), dropout=0.0,
                 n_classes=1):
        super().__init__()
        mods, in_ch = [], 1
        for _ in range(n_modules):
            mods.append(InceptionModule(in_ch, n_filters, kernels, dropout=dropout))
            in_ch = n_filters * (len(kernels) + 1)
        self.mods = nn.Sequential(*mods)
        self.head = nn.Linear(in_ch, n_classes)
        self.n_classes = n_classes

    def forward(self, x):
        h = self.mods(x).mean(dim=-1)
        out = self.head(h)
        return out.squeeze(-1) if self.n_classes == 1 else out


def register(ig_core):
    """Add the Round-4 architectures to ig_core's registry."""
    ig_core.NN_REGISTRY.update({
        "LSTM": dict(cls=LSTM1D, arch_keys=["hidden", "layers", "dropout"]),
        "GRU": dict(cls=GRU1D, arch_keys=["hidden", "layers", "dropout"]),
        "ResNet1D": dict(cls=ResNet1D, arch_keys=["n_filters", "n_blocks", "kernel_size",
                                                  "dropout"]),
        "Inception1D": dict(cls=Inception1D, arch_keys=["n_filters", "n_modules",
                                                        "dropout"]),
    })
    return ig_core
