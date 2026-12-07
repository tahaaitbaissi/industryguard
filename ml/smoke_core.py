import numpy as np, time
import ig_core as C

(Xtr, ytr), (Xva, yva), (Xte, yte) = C.get_splits()
print("splits", Xtr.shape, Xva.shape, Xte.shape)

t0 = time.perf_counter()
F1tr, F1va = C.extract_features_v1(Xtr), C.extract_features_v1(Xva)
print("v1", F1tr.shape, f"{time.perf_counter()-t0:.2f}s")
t0 = time.perf_counter()
F2tr, F2va = C.extract_features_v2(Xtr), C.extract_features_v2(Xva)
print("v2", F2tr.shape, f"{time.perf_counter()-t0:.2f}s", "NaN", int(np.isnan(F2tr).sum()))

# sanity: v1 LogReg must reproduce round-1 validation F1 0.7030
for fs, Ftr, Fva in (("v1", F1tr, F1va), ("v2", F2tr, F2va)):
    for params in (dict(C=100.0, penalty="l1"), dict(C=1000.0, penalty="l2"), dict(C=10000.0, penalty="l2")):
        t0 = time.perf_counter()
        pipe = C.make_sklearn("LogReg", params, C.SEED).fit(Ftr, ytr)
        m = C.classification_metrics(yva, pipe.predict_proba(Fva)[:, 1])
        print(f"  {fs} LogReg {params} -> val F1 {m['f1_macro']:.4f} AUC {m['roc_auc']:.4f} "
              f"({time.perf_counter()-t0:.2f}s)")

for params in (dict(n_estimators=300, max_depth=10, min_samples_leaf=1),
               dict(n_estimators=800, max_depth=None, min_samples_leaf=1)):
    t0 = time.perf_counter()
    pipe = C.make_sklearn("RandomForest", params, C.SEED).fit(F2tr, ytr)
    m = C.classification_metrics(yva, pipe.predict_proba(F2va)[:, 1])
    print(f"  v2 RF {params} -> val F1 {m['f1_macro']:.4f} AUC {m['roc_auc']:.4f} "
          f"({time.perf_counter()-t0:.2f}s)")
