import time
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import f1_score
import ig_data as D
import ig_features as F

for name in ("FordA", "Wafer", "CWRU[0.007]", "CWRU[leaky]"):
    d = D.load_dataset(name)
    Xtr, ytr = d["Xtr"], d["ytr"]
    t0 = time.perf_counter()
    width = min(64, Xtr.shape[1] // 4)
    spec = F.design_spec(Xtr, ytr, width=width)
    Fg = F.generic_features(Xtr)
    Fd = F.build_features(Xtr, spec)
    dt = time.perf_counter() - t0
    print(f"{name:14s} generic {Fg.shape} designed {Fd.shape} "
          f"bins {spec['lo']}-{spec['hi']} share {spec['share']:.3f} ({dt:.1f}s)")

    Fv = F.build_features(d["Xva"], spec)
    p = Pipeline([("s", StandardScaler()),
                  ("c", LogisticRegression(max_iter=2000, class_weight="balanced"))]).fit(Fd, ytr)
    pred = p.predict(Fv)
    print(f"   val macro-F1 designed={f1_score(d['yva'], pred, average='macro'):.4f}")
