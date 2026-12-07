"""Round-4 classical models: LogReg, RF, XGBoost, SVM, MLP, ROCKET (local)."""
from __future__ import annotations
import numpy as np
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier


class RocketFeatures:
    """ROCKET-style random convolutional kernels -> PPV and max pooling.

    Implemented locally because `aeon`/`sktime` have no Python 3.15 build.
    Kernels: random length in {7,9,11}, random weights (zero-mean), random bias,
    random dilation, padding = (k-1)*d//2, then PPV (mean of positive values) and max.
    """

    def __init__(self, n_kernels=500, seed=0):
        self.n_kernels = n_kernels
        self.seed = seed

    def fit(self, X, y=None):
        rng = np.random.RandomState(self.seed)
        L = X.shape[1]
        kernels = []
        for _ in range(self.n_kernels):
            k = rng.choice([7, 9, 11])
            w = rng.normal(0, 1, k)
            w = w - w.mean()
            b = rng.uniform(-1, 1)
            max_d = max(1, (L - 1) // (k - 1))
            d = 2 ** rng.randint(0, int(np.floor(np.log2(max_d))) + 1)
            pad = ((k - 1) * d) // 2
            kernels.append((w.astype(np.float32), float(b), int(d), int(pad), k))
        self.kernels = kernels
        return self

    def transform(self, X, batch=256):
        X = X.astype(np.float32)
        out = np.empty((len(X), 2 * len(self.kernels)), dtype=np.float32)
        with torch.no_grad():
            for i in range(0, len(X), batch):
                xb = torch.from_numpy(X[i:i + batch, None, :])
                feats = []
                for w, b, d, pad, k in self.kernels:
                    wt = torch.tensor(w).view(1, 1, k)
                    conv = torch.nn.functional.conv1d(xb, wt, bias=torch.tensor([b]),
                                                      padding=pad, dilation=d)
                    feats.append(torch.cat([torch.relu(conv).mean(dim=2),
                                            conv.max(dim=2).values], dim=1))
                out[i:i + batch] = torch.cat(feats, dim=1).numpy()
        return out

    def fit_transform(self, X, y=None):
        return self.fit(X).transform(X)


class RocketClassifier:
    def __init__(self, n_kernels=500, C=1.0, seed=0):
        self.rf = RocketFeatures(n_kernels=n_kernels, seed=seed)
        self.clf = LogisticRegression(max_iter=3000, C=C, class_weight="balanced",
                                      random_state=seed)

    def fit(self, X, y):
        self.clf.fit(self.rf.fit_transform(X), y)
        return self

    def predict_proba(self, X):
        return self.clf.predict_proba(self.rf.transform(X))

    def predict(self, X):
        return self.clf.predict(self.rf.transform(X))


def build_classical(name: str, params: dict, seed: int, n_classes: int):
    """Return an sklearn-compatible estimator with predict_proba."""
    if name == "LogReg":
        clf = LogisticRegression(max_iter=4000, class_weight="balanced",
                                 random_state=seed, **params)
        return Pipeline([("s", StandardScaler()), ("c", clf)])
    if name == "RF":
        clf = RandomForestClassifier(n_jobs=-1, random_state=seed,
                                     class_weight="balanced_subsample", **params)
        return Pipeline([("s", StandardScaler()), ("c", clf)])
    if name == "XGBoost":
        kw = dict(n_jobs=-1, random_state=seed, eval_metric="mlogloss" if n_classes > 2 else "logloss",
                  tree_method="hist", **params)
        if n_classes > 2:
            kw["objective"] = "multi:softprob"
            kw["num_class"] = n_classes
        return XGBClassifier(**kw)
    if name == "SVM":
        clf = SVC(probability=True, class_weight="balanced", random_state=seed, **params)
        return Pipeline([("s", StandardScaler()), ("c", clf)])
    if name == "MLP":
        clf = MLPClassifier(random_state=seed, max_iter=800, early_stopping=True,
                            **params)
        return Pipeline([("s", StandardScaler()), ("c", clf)])
    if name == "ROCKET":
        return RocketClassifier(seed=seed, **params)
    raise ValueError(name)


GRIDS = {
    "LogReg": dict(C=[0.01, 0.1, 1.0, 10.0, 100.0]),
    "RF": dict(n_estimators=[300, 500], max_depth=[None, 10, 20], min_samples_leaf=[1, 2]),
    "XGBoost": dict(n_estimators=[200, 400], max_depth=[3, 5, 7], learning_rate=[0.05, 0.1]),
    "SVM": dict(C=[0.1, 1.0, 10.0], gamma=["scale", 0.01]),
    "MLP": dict(hidden_layer_sizes=[(64,), (128,), (64, 32)], alpha=[1e-4, 1e-2]),
}
