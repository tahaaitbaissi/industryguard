import time
import numpy as np
import torch
import ig_data as D
import ig_core as C

torch.set_num_threads(C.NTHREADS)
d = D.load_dataset("CWRU[0.007]")
Xtr, ytr, Xva, yva = d["Xtr"], d["ytr"], d["Xva"], d["yva"]
print("train", Xtr.shape, "val", Xva.shape)

for label, name, params in (
    ("CNN 64f k11", "CNN1D", dict(n_filters=64, n_blocks=3, kernel_size=11, dropout=0.0, lr=1e-3)),
    ("CNN 32f k11", "CNN1D", dict(n_filters=32, n_blocks=3, kernel_size=11, dropout=0.0, lr=1e-3)),
    ("TCN 8lv 32ch", "TCN", dict(n_levels=8, n_channels=32, kernel_size=3, dropout=0.1, pooling="last", lr=1e-3)),
    ("TCN 8lv 16ch", "TCN", dict(n_levels=8, n_channels=16, kernel_size=3, dropout=0.1, pooling="last", lr=1e-3)),
):
    t0 = time.perf_counter()
    model, hist, info = C.train_nn(name, params, (Xtr, ytr, Xva, yva), seed=0,
                                   max_epochs=2, patience=2, n_classes=4)
    dt = (time.perf_counter() - t0) / 2
    prob = C.predict_proba_nn(model, Xva)
    acc = (prob.argmax(1) == yva).mean()
    print(f"{label:14s} {dt:6.1f} s/epoch  params {C.count_params(model):>7d}  val acc(2ep) {acc:.3f}")
